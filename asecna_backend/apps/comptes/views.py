"""
Vues API de l'application « comptes ».

Couche « control » des diagrammes de séquence : la page React appelle ces vues
en HTTP, elles appliquent les règles et délèguent aux méthodes des modèles.

  UC1  S'authentifier .................. DS01  → VueAuthentification
  UC2  Gérer les comptes et dossiers ... DS19  → VueComptes
  UC3  Attribuer les rôles ..................  → action « roles » de VueComptes
  UC4  Gérer les unités .....................  → VueUnites
  UC5  Consulter le journal .................  → VueJournalConnexion

Authentification par session Django + jeton CSRF : aucun jeton JWT.
"""

from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core import parametres as parametrage

from .models import (
    JournalConnexion,
    LibelleRole,
    Role,
    Unite,
    Utilisateur,
)
from .permissions import (
    AdministrateurRequis,
    EstAuthentifieEtActif,
    role_requis,
)
from .securite import (
    delai_lisible,
    journaliser_tentative_bloquee,
    verrou_connexion,
)
from .serializers import (
    AttributionRolesSerializer,
    ChangementMotDePasseSerializer,
    ConnexionSerializer,
    JournalConnexionSerializer,
    MoiSerializer,
    ProfilModifiableSerializer,
    RoleSerializer,
    UniteSerializer,
    UtilisateurEcritureSerializer,
    UtilisateurSerializer,
)
from .signals import adresse_ip


def erreur(code: str, message: str, http=status.HTTP_400_BAD_REQUEST, details=None):
    """Réponse d'erreur au format normalisé du projet."""
    corps = {'error': {'code': code, 'message': message}}
    if details:
        corps['error']['details'] = details
    return Response(corps, status=http)


# =============================================================================
# UC1 — S'authentifier (DS01)
# =============================================================================

@method_decorator(ensure_csrf_cookie, name='get')
# Ces vues ne renvoient pas un objet du modele : leur reponse est un
# dictionnaire assemble a la main. On l'annonce au generateur du schema
# OpenAPI, qui sans cela signale une erreur de documentation.
@extend_schema(responses={200: OpenApiTypes.OBJECT})
class VueJetonCsrf(APIView):
    """
    Dépose le cookie `csrftoken` sur le navigateur.

    L'application React appelle cette vue au démarrage : sans jeton CSRF, la
    requête de connexion (POST) serait refusée.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({'detail': 'Jeton CSRF déposé.'})


@method_decorator(csrf_protect, name='post')
class VueAuthentification(APIView):
    """
    DS01 — S'authentifier.

    saisirIdentifiants(identifiant, motDePasse)
      → verifierIdentifiants() → create JournalConnexion (RG12, par signal)
      → getRoles() → tableauDeBord(rôles)

    UC1, réponse P2 : un compte désactivé est refusé.

    Les tentatives répétées sont freinées (voir `securite.py`) : au-delà
    de cinq échecs sur un même compte depuis une même machine, la vue
    répond 429 pendant un quart d'heure sans vérifier le mot de passe.
    """

    permission_classes = [AllowAny]
    serializer_class = ConnexionSerializer

    def post(self, request):
        formulaire = ConnexionSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur(
                'donnees_invalides',
                "Identifiant et mot de passe sont obligatoires.",
                details=formulaire.errors,
            )

        identifiant = formulaire.validated_data['identifiant']
        motDePasse = formulaire.validated_data['motDePasse']

        # Les essais répétés sont freinés avant toute vérification du mot de
        # passe : RG12 journalise les échecs, elle ne les ralentit pas. Voir
        # `securite.py` pour le détail des deux plafonds.
        attente = verrou_connexion(identifiant, adresse_ip(request))
        if attente:
            journaliser_tentative_bloquee(request, identifiant)
            reponse = erreur(
                'trop_de_tentatives',
                'Trop de tentatives de connexion. Réessayez dans '
                f'{delai_lisible(attente)}.',
                http=status.HTTP_429_TOO_MANY_REQUESTS,
            )
            reponse['Retry-After'] = str(attente)
            return reponse

        # `authenticate()` émet user_login_failed en cas d'échec (RG12).
        utilisateur = authenticate(
            request, identifiant=identifiant, password=motDePasse,
        )

        if utilisateur is None:
            # UC1, réponse P2 : on distingue le compte désactivé pour le message,
            # sans jamais révéler si le mot de passe était correct.
            existant = Utilisateur.objects.filter(identifiant=identifiant).first()
            if existant is not None and not existant.actif:
                return erreur(
                    'compte_desactive',
                    "Ce compte est désactivé. Contactez l'administrateur.",
                    http=status.HTTP_403_FORBIDDEN,
                )
            return erreur(
                'identifiants_invalides',
                "Identifiants invalides.",
                http=status.HTTP_401_UNAUTHORIZED,
            )

        # Ouvre la session Django : émet user_logged_in → JournalConnexion (RG12).
        login(request, utilisateur)
        return Response(MoiSerializer(utilisateur).data)


# Ces vues ne renvoient pas un objet du modele : leur reponse est un
# dictionnaire assemble a la main. On l'annonce au generateur du schema
# OpenAPI, qui sans cela signale une erreur de documentation.
@extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
class VueDeconnexion(APIView):
    """Ferme la session Django."""

    permission_classes = [EstAuthentifieEtActif]

    def post(self, request):
        logout(request)
        return Response({'detail': 'Déconnexion effectuée.'})


class VueMoi(APIView):
    """Profil de l'utilisateur connecté, et modification de ses propres champs."""

    permission_classes = [EstAuthentifieEtActif]
    serializer_class = MoiSerializer

    def get(self, request):
        return Response(MoiSerializer(request.user).data)

    def patch(self, request):
        formulaire = ProfilModifiableSerializer(
            request.user, data=request.data, partial=True,
        )
        if not formulaire.is_valid():
            return erreur('donnees_invalides', "Données invalides.", details=formulaire.errors)
        formulaire.save()
        return Response(MoiSerializer(request.user).data)


class VueChangementMotDePasse(APIView):
    """Changement de son propre mot de passe."""

    permission_classes = [EstAuthentifieEtActif]
    serializer_class = ChangementMotDePasseSerializer

    def post(self, request):
        formulaire = ChangementMotDePasseSerializer(
            data=request.data, context={'request': request},
        )
        if not formulaire.is_valid():
            return erreur('donnees_invalides', "Données invalides.", details=formulaire.errors)

        utilisateur = request.user
        if not utilisateur.check_password(formulaire.validated_data['ancienMotDePasse']):
            return erreur('mot_de_passe_incorrect', "L'ancien mot de passe est incorrect.")

        utilisateur.set_password(formulaire.validated_data['nouveauMotDePasse'])
        utilisateur.save(update_fields=['password'])
        # Conserver la session ouverte après changement de mot de passe.
        from django.contrib.auth import update_session_auth_hash
        update_session_auth_hash(request, utilisateur)
        return Response({'detail': 'Mot de passe modifié.'})


# =============================================================================
# Tableau de bord par rôle (UC1)
# =============================================================================

# Ces vues ne renvoient pas un objet du modele : leur reponse est un
# dictionnaire assemble a la main. On l'annonce au generateur du schema
# OpenAPI, qui sans cela signale une erreur de documentation.
@extend_schema(responses={200: OpenApiTypes.OBJECT})
class VueTableauDeBord(APIView):
    """
    Renvoie un bloc par rôle détenu (section 3).

    Le champ `chemin` est la route **de l'application React** vers laquelle
    mène le bloc : elle doit exister dans `App.tsx`, sinon le bloc conduit à
    la page « introuvable ».
    """

    permission_classes = [EstAuthentifieEtActif]

    #: Intitulé et chemin React de chaque bloc de rôle.
    BLOCS = {
        LibelleRole.ADMINISTRATEUR: {
            'titre': 'Administration',
            'description': "Comptes, rôles, unités et journal des connexions.",
            'chemin': '/comptes/utilisateurs',
        },
        LibelleRole.AGENT: {
            'titre': 'Mon parcours',
            'description': "Mes évaluations, mes notes, mes pièces et mon carnet ARCEP.",
            'chemin': '/parcours/mon-parcours',
        },
        LibelleRole.MENTOR: {
            'titre': 'Mentorat',
            'description': "Évaluer le mentorat de mes mentorés.",
            'chemin': '/parcours/mes-mentorats',
        },
        LibelleRole.EVALUATEUR: {
            'titre': 'Évaluations',
            'description': "Banque de questions, génération et validation des corrections.",
            'chemin': '/evaluations/questions',
        },
        LibelleRole.INSTRUCTEUR: {
            'titre': 'Formations et cours',
            'description': "Déposer les cours, enregistrer formations et stages.",
            'chemin': '/cours',
        },
        LibelleRole.CHEF_UNITE: {
            'titre': "Chef d'unité",
            'description': "Périodes d'essai, affectation des mentors, carnets ARCEP.",
            'chemin': '/parcours/periodes-essai',
        },
        LibelleRole.RESPONSABLE: {
            'titre': 'Responsable',
            'description': "Avis sur les corrections, validation des documents, échéances.",
            'chemin': '/documents',
        },
    }

    def get(self, request):
        utilisateur = request.user
        roles = utilisateur.getRoles()

        blocs = []
        for libelle in roles:
            modele = self.BLOCS.get(libelle)
            if modele is None:
                continue
            bloc = dict(modele, role=libelle)
            bloc['indicateurs'] = self._indicateurs(libelle, utilisateur)
            blocs.append(bloc)

        return Response({
            'utilisateur': MoiSerializer(utilisateur).data,
            'blocs': blocs,
        })

    @staticmethod
    def _indicateurs(libelle: str, utilisateur) -> list:
        """Indicateurs disponibles au lot 1 (module comptes uniquement)."""
        if libelle == LibelleRole.ADMINISTRATEUR:
            return [
                {'libelle': 'Comptes actifs', 'valeur': Utilisateur.objects.filter(actif=True).count()},
                {'libelle': 'Unités', 'valeur': Unite.objects.filter(active=True).count()},
                {'libelle': 'Connexions journalisées', 'valeur': JournalConnexion.objects.count()},
            ]
        if libelle == LibelleRole.CHEF_UNITE:
            return [
                {
                    'libelle': "Agents de mon unité",
                    'valeur': Utilisateur.objects.filter(
                        unite=utilisateur.unite, actif=True,
                    ).count(),
                },
            ]
        return []


# =============================================================================
# UC2 / UC3 — Gérer les comptes et dossiers, attribuer les rôles (DS19)
# =============================================================================

class VueComptes(viewsets.ModelViewSet):
    """
    DS19 — Créer un compte : getUnite(idUnite) → create Utilisateur
    → attribuerRoles(rôles).

    ENF2 : réservé à l'administrateur. RG15 : un utilisateur non administrateur
    ne voit que sa propre fiche.
    """

    queryset = Utilisateur.objects.none()  # remplacé par get_queryset()

    def get_queryset(self):
        utilisateur = self.request.user
        base = Utilisateur.objects.select_related('unite').prefetch_related(
            'attributions__role',
        )

        if utilisateur.estAdministrateur:
            qs = base.all()
        elif any(
            utilisateur.aRole(role) for role in (
                LibelleRole.CHEF_UNITE, LibelleRole.RESPONSABLE,
                LibelleRole.EVALUATEUR, LibelleRole.INSTRUCTEUR, LibelleRole.MENTOR,
            )
        ):
            # Section 3 — le chef d'unité gère « les agents de son unité » ;
            # les autres rôles d'encadrement ont besoin de la même liste pour
            # choisir un agent (UC6, UC8, UC10, UC11). Ils restent cantonnés à
            # leur propre unité.
            qs = base.filter(unite=utilisateur.unite)
        else:
            # RG15 — un agent n'accède qu'à ses propres données.
            return base.filter(pk=utilisateur.pk)
        parametres = self.request.query_params
        recherche = parametres.get('recherche')
        if recherche:
            qs = qs.filter(
                Q(matricule__icontains=recherche)
                | Q(nom__icontains=recherche)
                | Q(prenom__icontains=recherche)
                | Q(email__icontains=recherche)
                | Q(identifiant__icontains=recherche)
            )
        if parametres.get('unite'):
            qs = qs.filter(unite_id=parametres['unite'])
        if parametres.get('role'):
            qs = qs.filter(
                attributions__role__libelle=parametres['role'],
                attributions__active=True,
            )
        if parametres.get('actif') in ('true', 'false'):
            qs = qs.filter(actif=parametres['actif'] == 'true')
        return qs.distinct().order_by('matricule')

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return UtilisateurEcritureSerializer
        return UtilisateurSerializer

    def get_permissions(self):
        # Tout utilisateur connecté peut lire sa propre fiche (filtrée ci-dessus) ;
        # seules les écritures sont réservées à l'administrateur (ENF2).
        if self.action in ('list', 'retrieve'):
            return [EstAuthentifieEtActif()]
        return [AdministrateurRequis()]

    def create(self, request, *args, **kwargs):
        formulaire = self.get_serializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', "Données invalides.", details=formulaire.errors)
        utilisateur = formulaire.save()
        corps = UtilisateurSerializer(utilisateur).data
        provisoire = getattr(utilisateur, '_motDePasseProvisoire', None)
        if provisoire:
            corps['motDePasseProvisoire'] = provisoire
        return Response(corps, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partiel = kwargs.pop('partial', False)
        instance = self.get_object()
        formulaire = self.get_serializer(instance, data=request.data, partial=partiel)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', "Données invalides.", details=formulaire.errors)
        formulaire.save()
        return Response(UtilisateurSerializer(instance).data)

    def destroy(self, request, *args, **kwargs):
        """
        La suppression d'un compte n'est pas prévue : on le désactive (UC2).
        Désactiver préserve l'historique (ENF3) et les clés étrangères.
        """
        return erreur(
            'suppression_interdite',
            "Un compte ne se supprime pas : utilisez la désactivation.",
            http=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    # ── UC3 — Attribuer les rôles ────────────────────────────────────────────

    @action(detail=True, methods=['put'], url_path='roles')
    def roles(self, request, pk=None):
        """UC3 — cases à cocher des rôles dans la fiche utilisateur."""
        utilisateur = self.get_object()
        formulaire = AttributionRolesSerializer(data=request.data)
        if not formulaire.is_valid():
            return erreur('donnees_invalides', "Rôles invalides.", details=formulaire.errors)
        try:
            utilisateur.attribuerRoles(
                formulaire.validated_data['roles'], attribuePar=request.user,
            )
        except Exception as exception:
            return erreur('roles_invalides', str(exception))
        return Response(UtilisateurSerializer(utilisateur).data)

    # ── UC2 — Désactivation / réactivation ───────────────────────────────────

    @action(detail=True, methods=['post'], url_path='desactiver')
    def desactiver(self, request, pk=None):
        utilisateur = self.get_object()
        if utilisateur == request.user:
            return erreur('action_interdite', "Vous ne pouvez pas désactiver votre propre compte.")
        utilisateur.actif = False
        utilisateur.save(update_fields=['actif'])
        return Response(UtilisateurSerializer(utilisateur).data)

    @action(detail=True, methods=['post'], url_path='reactiver')
    def reactiver(self, request, pk=None):
        utilisateur = self.get_object()
        utilisateur.actif = True
        utilisateur.save(update_fields=['actif'])
        return Response(UtilisateurSerializer(utilisateur).data)

    @action(detail=True, methods=['post'], url_path='reinitialiser-mot-de-passe')
    def reinitialiserMotDePasse(self, request, pk=None):
        """Engendre un mot de passe provisoire, communiqué une seule fois."""
        import secrets

        utilisateur = self.get_object()
        provisoire = secrets.token_urlsafe(10)
        utilisateur.set_password(provisoire)
        utilisateur.save(update_fields=['password'])
        return Response({'motDePasseProvisoire': provisoire})


# =============================================================================
# UC4 — Gérer les unités
# =============================================================================

class VueUnites(viewsets.ModelViewSet):
    """Liste et formulaire des unités (UC4)."""

    serializer_class = UniteSerializer
    queryset = Unite.objects.all().order_by('code')

    def get_permissions(self):
        # Toute vue a besoin de la liste des unités (formulaire de compte,
        # filtres) ; seule l'écriture est réservée à l'administrateur (ENF2).
        if self.action in ('list', 'retrieve'):
            return [EstAuthentifieEtActif()]
        return [AdministrateurRequis()]

    def destroy(self, request, *args, **kwargs):
        unite = self.get_object()
        # La FK Utilisateur.unite est PROTECT : on donne un message clair
        # plutôt que de laisser remonter une erreur d'intégrité.
        if unite.utilisateurs.exists():
            return erreur(
                'unite_utilisee',
                "Cette unité est affectée à des agents : désactivez-la plutôt.",
                http=status.HTTP_409_CONFLICT,
            )
        return super().destroy(request, *args, **kwargs)


class VueRoles(viewsets.ReadOnlyModelViewSet):
    """Liste des rôles disponibles, pour les cases à cocher de UC3."""

    serializer_class = RoleSerializer
    queryset = Role.objects.all().order_by('libelle')
    permission_classes = [EstAuthentifieEtActif]
    pagination_class = None


# =============================================================================
# UC5 — Consulter le journal des connexions
# =============================================================================

class VueJournalConnexion(viewsets.ReadOnlyModelViewSet):
    """
    Journal paginé, filtrable par utilisateur et par date (UC5, EF28).
    Réservé à l'administrateur (ENF2).
    """

    serializer_class = JournalConnexionSerializer
    permission_classes = [AdministrateurRequis]

    def get_queryset(self):
        qs = JournalConnexion.objects.select_related('utilisateur').all()
        parametres = self.request.query_params
        if parametres.get('utilisateur'):
            qs = qs.filter(utilisateur_id=parametres['utilisateur'])
        if parametres.get('resultat'):
            qs = qs.filter(resultat=parametres['resultat'])
        if parametres.get('depuis'):
            qs = qs.filter(dateHeure__date__gte=parametres['depuis'])
        if parametres.get('jusqua'):
            qs = qs.filter(dateHeure__date__lte=parametres['jusqua'])
        return qs.order_by('-dateHeure')


# =============================================================================
# Paramétrage de l'application (hors cas d'utilisation du dossier)
# =============================================================================

@extend_schema(responses={200: OpenApiTypes.OBJECT})
class VueParametres(APIView):
    """
    Lecture et réglage des valeurs métier paramétrables.

    Réservé à l'administrateur (ENF2) : un seuil de réussite ou une durée de
    période d'essai engagent le parcours de tous les agents.

    `GET` renvoie l'état complet — valeur en vigueur, valeur par défaut,
    bornes, et qui a réglé quoi. `PUT` applique un ou plusieurs réglages en
    une fois ; `DELETE` rend un paramètre à sa valeur par défaut.

    Le middleware de journalisation trace déjà l'appel et son corps (RG12) ;
    la ligne enregistrée porte en plus l'auteur du dernier réglage, qui
    survit à la purge du journal.
    """

    permission_classes = [AdministrateurRequis]

    def get(self, request):
        return Response({'resultats': parametrage.tous()})

    def put(self, request):
        reglages = request.data.get('parametres')
        if not isinstance(reglages, dict) or not reglages:
            return erreur(
                'donnees_invalides',
                "Indiquez au moins un paramètre à régler, sous la forme "
                "{ « parametres »: { « cle »: valeur } }.",
            )

        # Tout est contrôlé avant d'écrire quoi que ce soit : un lot
        # partiellement appliqué laisserait un paramétrage incohérent.
        details = {}
        for cle, brute in reglages.items():
            try:
                description = parametrage.CATALOGUE[cle]
            except KeyError:
                details[cle] = "Ce paramètre n'existe pas."
                continue
            try:
                description.convertir(brute)
            except DjangoValidationError as exception:
                details[cle] = ' '.join(exception.messages)

        if details:
            return erreur(
                'donnees_invalides', 'Paramétrage invalide.', details=details,
            )

        for cle, brute in reglages.items():
            parametrage.definir(cle, brute, utilisateur=request.user)

        return Response({'resultats': parametrage.tous()})

    def delete(self, request):
        cle = request.query_params.get('cle')
        try:
            parametrage.reinitialiser(cle)
        except DjangoValidationError as exception:
            return erreur('donnees_invalides', ' '.join(exception.messages))
        return Response({'resultats': parametrage.tous()})
