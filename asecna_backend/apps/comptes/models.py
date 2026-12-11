"""
Application « comptes » — utilisateurs, rôles, unités et journal des connexions.

Traduction du diagramme de classes (section 4 du dossier de développement) :
  Unite            → code, libelle ; getUnite()
  Role             → libelle (7 valeurs concrètes de la section 3)
  Utilisateur      → matricule, nom, prenom, email, dateRecrutement,
                     identifiant, motDePasse (haché), actif ; unite (FK PROTECT),
                     roles (M2M Role, au moins 1)
  JournalConnexion → dateHeure ; utilisateur (FK)

Règles appliquées ici : RG12 (journalisation, voir signals.py), RG13 (une seule
unité par agent), RG14 (l'étape de parcours ne se déduit jamais d'un rôle),
RG22 (cumul de rôles).
"""

from __future__ import annotations

from typing import List, Optional

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .managers import UtilisateurManager


# =============================================================================
# Unite
# =============================================================================

class Unite(models.Model):
    """
    Unité d'affectation (diagramme de classes : Unite).

    ENF9 : aucune unité n'est écrite en dur dans le code ; l'application est
    donc extensible à d'autres unités que la QIP.
    """

    code = models.CharField(
        max_length=20, unique=True, verbose_name=_('Code'),
    )
    libelle = models.CharField(
        max_length=100, verbose_name=_('Libellé'),
    )

    # ── Attributs hors spécification, conservés de l'existant ────────────────
    # Signalés dans AUDIT.md (§5) : aucune règle de gestion ne s'y appuie.
    # Rendus facultatifs pour ne rien imposer à l'unité QIP.
    localisation = models.CharField(max_length=100, blank=True, verbose_name=_('Localisation'))
    pays = models.CharField(max_length=100, blank=True, verbose_name=_('Pays'))
    description = models.TextField(blank=True, verbose_name=_('Description'))
    active = models.BooleanField(default=True, verbose_name=_('Active'))

    class Meta:
        db_table = 'comptes_unite'
        verbose_name = _('Unité')
        verbose_name_plural = _('Unités')
        ordering = ['code']

    def __str__(self) -> str:
        return f"{self.code} — {self.libelle}"

    # ── Opérations du diagramme de classes ───────────────────────────────────

    @classmethod
    def getUnite(cls, idUnite) -> Optional['Unite']:
        """
        Retourne l'unité d'identifiant donné, ou None.

        Opération appelée par la vue de création de compte (DS19 : getUnite(idUnite)).
        """
        return cls.objects.filter(pk=idUnite).first()


# =============================================================================
# Role
# =============================================================================

class LibelleRole(models.TextChoices):
    """
    Les 7 rôles concrets de la section 3 du dossier.

    « Approbateur » n'y figure pas : c'est un rôle *abstrait* dont le chef
    d'unité et le responsable héritent les droits. Il est implémenté par la
    constante ROLES_APPROBATEUR et par la permission role_requis(), jamais
    stocké en base.
    """

    ADMINISTRATEUR = 'administrateur', _('Administrateur')
    AGENT = 'agent', _('Agent')
    MENTOR = 'mentor', _('Mentor')
    EVALUATEUR = 'evaluateur', _('Évaluateur')
    INSTRUCTEUR = 'instructeur', _('Instructeur')
    CHEF_UNITE = 'chefUnite', _("Chef d'unité")
    RESPONSABLE = 'responsable', _('Responsable')


#: Rôle abstrait « Approbateur » : chef d'unité et responsable en héritent
#: tous les droits (section 3 du dossier).
ROLES_APPROBATEUR = (LibelleRole.CHEF_UNITE, LibelleRole.RESPONSABLE)


class Role(models.Model):
    """Rôle fonctionnel (diagramme de classes : Role)."""

    libelle = models.CharField(
        max_length=20,
        unique=True,
        choices=LibelleRole.choices,
        verbose_name=_('Libellé'),
    )

    class Meta:
        db_table = 'comptes_role'
        verbose_name = _('Rôle')
        verbose_name_plural = _('Rôles')
        ordering = ['libelle']

    def __str__(self) -> str:
        return self.get_libelle_display()


# =============================================================================
# Utilisateur
# =============================================================================

class Utilisateur(AbstractBaseUser, PermissionsMixin):
    """
    Utilisateur de l'application (diagramme de classes : Utilisateur).

    Modèle utilisateur personnalisé unique du projet (AUTH_USER_MODEL).

    Note de conception : le diagramme indique « hérite d'AbstractUser ».
    AbstractUser impose les champs `username`, `first_name`, `last_name` et
    `is_active`, dont les noms contredisent ceux du diagramme (identifiant,
    prenom, nom, actif). On hérite donc d'AbstractBaseUser + PermissionsMixin,
    la classe mère d'AbstractUser, ce qui permet de porter exactement les noms
    du diagramme. Écart signalé dans AUDIT.md.
    """

    # ── Identité ─────────────────────────────────────────────────────────────
    matricule = models.CharField(
        max_length=20,
        unique=True,
        verbose_name=_('Matricule'),
        help_text=_("Matricule professionnel de l'agent."),
    )
    identifiant = models.CharField(
        max_length=50,
        unique=True,
        blank=True,
        verbose_name=_('Identifiant de connexion'),
        help_text=_(
            "Identifiant saisi sur la page de connexion (DS01). "
            "Construit automatiquement sous la forme « prenom.nom » s'il est laissé vide."
        ),
    )
    nom = models.CharField(max_length=100, verbose_name=_('Nom'))
    prenom = models.CharField(max_length=100, verbose_name=_('Prénom'))
    email = models.EmailField(unique=True, verbose_name=_('Adresse électronique'))
    dateRecrutement = models.DateField(
        null=True, blank=True, verbose_name=_('Date de recrutement'),
    )

    # ── État du compte ───────────────────────────────────────────────────────
    actif = models.BooleanField(
        default=True,
        verbose_name=_('Actif'),
        help_text=_("Un compte désactivé ne peut plus se connecter (UC1, réponse P2)."),
    )

    # ── Rattachement ─────────────────────────────────────────────────────────
    # RG13 : un agent appartient à une seule unité — clé étrangère non nulle.
    unite = models.ForeignKey(
        Unite,
        on_delete=models.PROTECT,
        related_name='utilisateurs',
        verbose_name=_('Unité'),
    )
    # RG22 : un utilisateur peut cumuler plusieurs rôles.
    roles = models.ManyToManyField(
        Role,
        through='AttributionRole',
        # AttributionRole porte deux clés vers Utilisateur (le titulaire et
        # l'auteur de l'attribution) : on désigne celle qui porte la relation.
        through_fields=('utilisateur', 'role'),
        related_name='utilisateurs',
        verbose_name=_('Rôles'),
    )

    # ── Champs hors spécification conservés de l'existant ────────────────────
    telephone = models.CharField(max_length=20, blank=True, verbose_name=_('Téléphone'))
    photo = models.ImageField(
        upload_to='utilisateurs/photos/', null=True, blank=True, verbose_name=_('Photo'),
    )

    # ── Champs techniques Django ─────────────────────────────────────────────
    is_staff = models.BooleanField(
        default=False, verbose_name=_("Accès à l'administration Django"),
    )
    dateCreation = models.DateTimeField(default=timezone.now, verbose_name=_('Date de création'))

    objects = UtilisateurManager()

    USERNAME_FIELD = 'identifiant'
    REQUIRED_FIELDS = ['matricule', 'email', 'nom', 'prenom']

    class Meta:
        db_table = 'comptes_utilisateur'
        verbose_name = _('Utilisateur')
        verbose_name_plural = _('Utilisateurs')
        ordering = ['matricule']
        indexes = [
            models.Index(fields=['matricule'], name='idx_utilisateur_matricule'),
            models.Index(fields=['actif'], name='idx_utilisateur_actif'),
        ]

    def __str__(self) -> str:
        return f"{self.matricule} — {self.nomComplet}"

    def save(self, *args, **kwargs):
        """
        Construit l'identifiant de connexion s'il n'a pas été fourni.

        Convention retenue : « prenom.nom », en minuscules et sans accents,
        avec un numéro en cas d'homonymie (voir utils.construire_identifiant).
        """
        if not self.identifiant:
            from .utils import construire_identifiant

            self.identifiant = construire_identifiant(
                self.prenom, self.nom, exclure_pk=self.pk,
            )
        super().save(*args, **kwargs)

    # ── Compatibilité avec django.contrib.auth ───────────────────────────────
    # Le cadriciel interroge `is_active` (backend d'authentification, session,
    # interface d'administration). Le diagramme nomme cet attribut `actif` :
    # on expose donc `is_active` comme alias de `actif`.

    @property
    def is_active(self) -> bool:
        return self.actif

    @is_active.setter
    def is_active(self, valeur: bool) -> None:
        self.actif = valeur

    def get_full_name(self) -> str:
        return self.nomComplet

    def get_short_name(self) -> str:
        return self.prenom or self.identifiant

    # ── Propriétés utilitaires ───────────────────────────────────────────────

    @property
    def nomComplet(self) -> str:
        """Prénom et nom, pour l'affichage."""
        return f"{self.prenom} {self.nom}".strip()

    @property
    def estAdministrateur(self) -> bool:
        """Vrai si l'utilisateur détient le rôle Administrateur (ou est superutilisateur)."""
        return self.is_superuser or self.aRole(LibelleRole.ADMINISTRATEUR)

    @property
    def estApprobateur(self) -> bool:
        """
        Vrai si l'utilisateur détient l'un des rôles qui héritent d'« Approbateur » :
        chef d'unité ou responsable (section 3).
        """
        return any(self.aRole(r) for r in ROLES_APPROBATEUR)

    # ── Opérations du diagramme de classes ───────────────────────────────────

    def verifierIdentifiants(self, identifiant: str, motDePasse: str) -> bool:
        """
        Vérifie un couple identifiant / mot de passe (DS01).

        Un compte désactivé est toujours refusé (UC1, réponse P2).
        """
        if self.identifiant != identifiant:
            return False
        if not self.actif:
            return False
        return self.check_password(motDePasse)

    def getRoles(self) -> List[str]:
        """Libellés des rôles actifs de l'utilisateur (DS01 : getRoles())."""
        return list(
            self.attributions.filter(active=True)
            .values_list('role__libelle', flat=True)
        )

    def aRole(self, libelle: str) -> bool:
        """Vrai si l'utilisateur détient ce rôle, actif."""
        return self.attributions.filter(role__libelle=libelle, active=True).exists()

    def attribuerRoles(self, libelles, attribuePar: 'Utilisateur' = None) -> List[str]:
        """
        Attribue un ensemble de rôles à l'utilisateur (DS19 : attribuerRoles(rôles)).

        Les rôles absents de la liste sont révoqués (sans suppression physique :
        l'attribution est désactivée et datée, pour la traçabilité ENF3).
        Retourne la liste des rôles actifs après opération.
        """
        libelles = set(libelles or [])
        inconnus = libelles - set(LibelleRole.values)
        if inconnus:
            raise ValidationError(
                _("Rôle inconnu : %(roles)s") % {'roles': ', '.join(sorted(inconnus))}
            )
        # RG22 : le cumul est permis, mais au moins un rôle est obligatoire.
        if not libelles:
            raise ValidationError(_("Un utilisateur doit détenir au moins un rôle."))

        # Révocation des rôles retirés
        self.attributions.filter(active=True).exclude(role__libelle__in=libelles).update(
            active=False, dateRevocation=timezone.now(),
        )
        # Attribution des rôles ajoutés
        for libelle in libelles:
            role, _cree = Role.objects.get_or_create(libelle=libelle)
            attribution, cree = AttributionRole.objects.get_or_create(
                utilisateur=self, role=role,
                defaults={'attribuePar': attribuePar},
            )
            if not cree and not attribution.active:
                attribution.active = True
                attribution.dateRevocation = None
                attribution.attribuePar = attribuePar
                attribution.save(update_fields=['active', 'dateRevocation', 'attribuePar'])
        return self.getRoles()

    def getInformations(self) -> dict:
        """
        Informations d'identité de l'agent (DS02, DS05 : getInformations()).
        """
        return {
            'id': self.pk,
            'matricule': self.matricule,
            'nom': self.nom,
            'prenom': self.prenom,
            'nomComplet': self.nomComplet,
            'email': self.email,
            'dateRecrutement': self.dateRecrutement,
            'unite': str(self.unite) if self.unite_id else None,
            'actif': self.actif,
            'roles': self.getRoles(),
        }

    @classmethod
    def listerParRole(cls, libelle: str, unite=None):
        """
        Liste les utilisateurs détenant un rôle donné (DS03 : listerParRole("Mentor")).

        :param libelle: valeur de LibelleRole
        :param unite: restreint à une unité (le chef d'unité ne voit que la sienne)
        """
        qs = cls.objects.filter(
            attributions__role__libelle=libelle,
            attributions__active=True,
            actif=True,
        ).select_related('unite').distinct()
        if unite is not None:
            qs = qs.filter(unite=unite)
        return qs


# =============================================================================
# AttributionRole — table intermédiaire du M2M Utilisateur ↔ Role
# =============================================================================

class AttributionRole(models.Model):
    """
    Attribution d'un rôle à un utilisateur (UC3).

    Table intermédiaire du ManyToMany. Elle porte en plus l'auteur et les dates
    d'attribution et de révocation : ENF3 (traçabilité des validations).
    Une attribution n'est jamais supprimée, seulement désactivée.
    """

    utilisateur = models.ForeignKey(
        Utilisateur, on_delete=models.CASCADE,
        related_name='attributions', verbose_name=_('Utilisateur'),
    )
    role = models.ForeignKey(
        Role, on_delete=models.CASCADE,
        related_name='attributions', verbose_name=_('Rôle'),
    )
    attribuePar = models.ForeignKey(
        Utilisateur, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='rolesAttribues', verbose_name=_('Attribué par'),
    )
    dateAttribution = models.DateTimeField(auto_now_add=True, verbose_name=_('Attribué le'))
    dateRevocation = models.DateTimeField(null=True, blank=True, verbose_name=_('Révoqué le'))
    active = models.BooleanField(default=True, verbose_name=_('Active'))

    class Meta:
        db_table = 'comptes_attribution_role'
        verbose_name = _('Attribution de rôle')
        verbose_name_plural = _('Attributions de rôle')
        constraints = [
            models.UniqueConstraint(
                fields=['utilisateur', 'role'], name='unicite_attribution_role',
            ),
        ]
        indexes = [
            models.Index(fields=['utilisateur', 'active'], name='idx_attribution_lookup'),
        ]

    def __str__(self) -> str:
        etat = 'active' if self.active else 'révoquée'
        return f"{self.utilisateur.matricule} — {self.role} ({etat})"


# =============================================================================
# JournalConnexion
# =============================================================================

class ResultatConnexion(models.TextChoices):
    SUCCES = 'succes', _('Succès')
    ECHEC = 'echec', _('Échec')


class JournalConnexion(models.Model):
    """
    Journal des connexions (diagramme de classes : JournalConnexion).

    RG12 : toute connexion est journalisée. Alimenté par le signal
    `user_logged_in` et, pour les échecs, par `user_login_failed`
    (voir signals.py). Consulté par l'administrateur (UC5).
    """

    utilisateur = models.ForeignKey(
        Utilisateur, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='connexions', verbose_name=_('Utilisateur'),
    )
    dateHeure = models.DateTimeField(auto_now_add=True, verbose_name=_('Date et heure'))

    # ── Attributs hors spécification, conservés : ils servent ENF3 et l'écran UC5
    identifiantSaisi = models.CharField(
        max_length=50, blank=True, verbose_name=_('Identifiant saisi'),
    )
    resultat = models.CharField(
        max_length=10, choices=ResultatConnexion.choices,
        default=ResultatConnexion.SUCCES, verbose_name=_('Résultat'),
    )
    adresseIP = models.GenericIPAddressField(null=True, blank=True, verbose_name=_('Adresse IP'))
    navigateur = models.CharField(max_length=500, blank=True, verbose_name=_('Navigateur'))

    class Meta:
        db_table = 'comptes_journal_connexion'
        verbose_name = _('Connexion')
        verbose_name_plural = _('Journal des connexions')
        ordering = ['-dateHeure']
        indexes = [
            models.Index(fields=['utilisateur', 'dateHeure'], name='idx_journal_utilisateur'),
            models.Index(fields=['dateHeure'], name='idx_journal_date'),
        ]

    def __str__(self) -> str:
        qui = self.utilisateur.matricule if self.utilisateur_id else self.identifiantSaisi
        return f"{self.get_resultat_display()} — {qui} @ {self.dateHeure:%d/%m/%Y %H:%M}"


# =============================================================================
# JournalAction — hors spécification, conservé (ENF3)
# =============================================================================

class JournalAction(models.Model):
    """
    Trace des actions sensibles (anciennement audit.AuditLog).

    Hors spécification : conservé sur décision, il sert ENF3 (traçabilité) sans
    contredire la conception. Alimenté par le middleware `JournalActionMiddleware`.
    """

    utilisateur = models.ForeignKey(
        Utilisateur, on_delete=models.SET_NULL, null=True,
        related_name='actions', verbose_name=_('Utilisateur'),
    )
    methode = models.CharField(max_length=20, verbose_name=_('Méthode HTTP'))
    chemin = models.CharField(max_length=300, verbose_name=_('Chemin appelé'))
    codeReponse = models.PositiveSmallIntegerField(verbose_name=_('Code de réponse'))
    adresseIP = models.GenericIPAddressField(null=True, blank=True, verbose_name=_('Adresse IP'))
    navigateur = models.CharField(max_length=500, blank=True, verbose_name=_('Navigateur'))
    donnees = models.JSONField(null=True, blank=True, verbose_name=_('Données de la requête'))
    dateHeure = models.DateTimeField(auto_now_add=True, verbose_name=_('Date et heure'))

    class Meta:
        db_table = 'comptes_journal_action'
        verbose_name = _('Action journalisée')
        verbose_name_plural = _('Actions journalisées')
        ordering = ['-dateHeure']
        indexes = [
            models.Index(fields=['utilisateur', 'dateHeure'], name='idx_action_utilisateur'),
        ]

    def __str__(self) -> str:
        return f"[{self.methode}] {self.chemin} — {self.utilisateur} ({self.codeReponse})"


# =============================================================================
# Parametre — le paramétrage de l'application (UC5)
# =============================================================================

class Parametre(models.Model):
    """
    Valeur métier réglée par l'administrateur, qui prime sur la constante.

    Hors diagramme de classes : la conception fixait ces nombres dans le code.
    Les régler en base évite de redéployer à chaque révision du règlement de
    l'unité, sans toucher aux règles elles-mêmes — seul leur paramètre change.

    **Une ligne n'existe que si le paramètre a été réglé.** Tant que la table
    est vide, l'application se comporte exactement comme avant : `core.parametres`
    retombe sur `core.constantes`. Réinitialiser un paramètre, c'est effacer sa
    ligne. Le catalogue des clés admises, leurs bornes et leurs libellés vivent
    dans `core/parametres.py` : la base ne porte que la valeur.
    """

    cle = models.CharField(
        max_length=60, unique=True, verbose_name=_('Clé'),
        help_text=_('Clé du catalogue des paramètres réglables.'),
    )
    valeur = models.CharField(max_length=40, verbose_name=_('Valeur'))
    modifiePar = models.ForeignKey(
        'comptes.Utilisateur', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='parametresRegles', verbose_name=_('Réglé par'),
    )
    dateModification = models.DateTimeField(
        auto_now=True, verbose_name=_('Dernière modification'),
    )

    class Meta:
        db_table = 'comptes_parametre'
        verbose_name = _('Paramètre')
        verbose_name_plural = _('Paramètres')
        ordering = ['cle']

    def __str__(self) -> str:
        return f'{self.cle} = {self.valeur}'
