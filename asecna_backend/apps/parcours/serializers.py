"""
Sérialiseurs du module « parcours ».

Les sérialiseurs sont l'un des trois endroits où une règle de gestion peut être
appliquée côté serveur. Ici : RG1 (la date de fin est calculée, jamais saisie),
RG8 (mentor affecté après un essai concluant), RG19 (un seul mentor à la fois)
et RG24 (taille du fichier déposé).
"""

from django.urls import reverse
from rest_framework import serializers

from .models import (
    EtatPeriodeEssai,
    Formation,
    Mentorat,
    PeriodeEssai,
    PieceDossier,
    Qualification,
    Specialite,
    TypeFormation,
    TypePieceDossier,
)


def agent_resume(agent) -> dict | None:
    """Identité minimale d'un agent, pour les listes."""
    if agent is None:
        return None
    return {
        'id': agent.id,
        'matricule': agent.matricule,
        'nomComplet': agent.nomComplet,
        'unite': agent.unite.code if agent.unite_id else None,
    }


# =============================================================================
# UC6 / UC7 — Période d'essai (DS02)
# =============================================================================

class PeriodeEssaiSerializer(serializers.ModelSerializer):
    """
    Fiche d'une période d'essai.

    RG1 — `dateFin` est en lecture seule : elle vaut toujours
    `dateDebut` + 3 mois, recalculée à chaque enregistrement.
    """

    agentDetail = serializers.SerializerMethodField()
    evaluateurDetail = serializers.SerializerMethodField()
    etat = serializers.CharField(read_only=True)
    libelleEtat = serializers.CharField(source='get_etat_display', read_only=True)
    renouvelable = serializers.BooleanField(read_only=True)
    dateEvaluationPrevue = serializers.DateField(read_only=True)
    evaluationAFaire = serializers.BooleanField(read_only=True)
    joursAvantEvaluation = serializers.IntegerField(read_only=True)

    class Meta:
        model = PeriodeEssai
        fields = [
            'id', 'agent', 'agentDetail', 'dateDebut', 'dateFin',
            'nombreRenouvellements', 'concluante', 'contratRompu',
            'note', 'dateFinReelle', 'avisChefUnite', 'avisMentor',
            'evaluePar', 'evaluateurDetail',
            'etat', 'libelleEtat', 'renouvelable',
            'dateEvaluationPrevue', 'evaluationAFaire', 'joursAvantEvaluation',
            'dateCreation', 'dateModification',
        ]
        read_only_fields = [
            'id', 'dateFin', 'nombreRenouvellements', 'concluante', 'contratRompu',
            'note', 'dateFinReelle', 'evaluePar', 'dateCreation', 'dateModification',
        ]

    def get_agentDetail(self, obj) -> dict | None:
        return agent_resume(obj.agent)

    def get_evaluateurDetail(self, obj) -> dict | None:
        return agent_resume(obj.evaluePar)


class CreationPeriodeEssaiSerializer(serializers.ModelSerializer):
    """DS02 — saisirPeriode(dateDebut) : seule la date de début est saisie."""

    class Meta:
        model = PeriodeEssai
        fields = ['agent', 'dateDebut']

    def validate(self, donnees):
        agent = donnees['agent']
        # Une seule période d'essai par agent : le renouvellement se fait
        # sur la même ligne (RG2), il ne crée pas de seconde période.
        requete = PeriodeEssai.objects.filter(agent=agent)
        if requete.exists():
            raise serializers.ValidationError(
                "Cet agent a déjà une période d'essai. Utilisez le renouvellement."
            )
        return donnees


class ResultatPeriodeEssaiSerializer(serializers.Serializer):
    """Clôture de la période d'essai : note et avis."""

    note = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100)
    avisChefUnite = serializers.CharField(required=False, allow_blank=True)
    avisMentor = serializers.CharField(required=False, allow_blank=True)


# =============================================================================
# UC8 / UC9 — Mentorat (DS03, DS04)
# =============================================================================

class MentoratSerializer(serializers.ModelSerializer):
    mentoreDetail = serializers.SerializerMethodField()
    mentorDetail = serializers.SerializerMethodField()
    enCours = serializers.BooleanField(read_only=True)

    class Meta:
        model = Mentorat
        fields = [
            'id', 'mentore', 'mentoreDetail', 'mentor', 'mentorDetail',
            'dateDebut', 'dateFin', 'objectifs', 'observations',
            'note', 'appreciation', 'reussi', 'enCours', 'chefUnite',
            'dateCreation', 'dateModification',
        ]
        # RG5 — `reussi` est calculé à partir de la note, jamais saisi.
        read_only_fields = ['id', 'reussi', 'dateCreation', 'dateModification']

    def get_mentoreDetail(self, obj) -> dict | None:
        return agent_resume(obj.mentore)

    def get_mentorDetail(self, obj) -> dict | None:
        return agent_resume(obj.mentor)

    def validate(self, donnees):
        """
        RG8 et RG19 sont portées par Mentorat.clean(), appelée par save().
        On les rejoue ici pour renvoyer une erreur 400 lisible plutôt qu'une
        exception de modèle.
        """
        from django.core.exceptions import ValidationError as ErreurModele

        instance = Mentorat(**{**self._valeurs_actuelles(), **donnees})
        instance.pk = self.instance.pk if self.instance else None
        try:
            instance.clean()
        except ErreurModele as erreur:
            raise serializers.ValidationError(list(erreur.messages))
        return donnees

    def _valeurs_actuelles(self) -> dict:
        if not self.instance:
            return {}
        return {
            'mentore': self.instance.mentore,
            'mentor': self.instance.mentor,
            'dateDebut': self.instance.dateDebut,
            'dateFin': self.instance.dateFin,
            'objectifs': self.instance.objectifs,
        }


class AffectationMentorSerializer(serializers.Serializer):
    """DS03 — choisirMentor(idMentor, dateDebut)."""

    mentor = serializers.IntegerField(help_text="Identifiant de l'utilisateur mentor.")
    dateDebut = serializers.DateField()
    objectifs = serializers.CharField()


class EvaluationMentoratSerializer(serializers.Serializer):
    """DS04 — saisirEvaluation(note, appréciation)."""

    note = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100)
    appreciation = serializers.CharField(required=False, allow_blank=True)


# =============================================================================
# UC10 — Formations et stages (DS05)
# =============================================================================

class FormationSerializer(serializers.ModelSerializer):
    agentDetail = serializers.SerializerMethodField()
    libelleType = serializers.CharField(source='get_type_display', read_only=True)
    estQualifiante = serializers.BooleanField(read_only=True)
    qualificationId = serializers.SerializerMethodField()

    class Meta:
        model = Formation
        fields = [
            'id', 'agent', 'agentDetail', 'type', 'libelleType', 'intitule',
            'dateDebut', 'dateFin', 'resultat', 'lieu', 'compteRendu',
            'specialite', 'estQualifiante', 'qualificationId',
            'dateCreation', 'dateModification',
        ]
        read_only_fields = ['id', 'dateCreation', 'dateModification']

    def get_agentDetail(self, obj) -> dict | None:
        return agent_resume(obj.agent)

    def get_qualificationId(self, obj) -> int | None:
        qualification = getattr(obj, 'qualification', None)
        return qualification.pk if qualification else None

    def validate(self, donnees):
        debut = donnees.get('dateDebut', getattr(self.instance, 'dateDebut', None))
        fin = donnees.get('dateFin', getattr(self.instance, 'dateFin', None))
        if debut and fin and fin < debut:
            raise serializers.ValidationError(
                "La date de fin ne peut pas précéder la date de début."
            )
        return donnees


class ResultatFormationSerializer(serializers.Serializer):
    """
    DS06 — saisirResultat(idFormation, résultat, dateObtention).

    Si la formation est qualifiante et le résultat « admis », la vue crée la
    Qualification et calcule l'échéance de maintien (RG20).
    """

    resultat = serializers.BooleanField(help_text='Admis (vrai) ou non admis (faux).')
    dateObtention = serializers.DateField(
        required=False,
        help_text="Date d'obtention de la qualification ; par défaut, la date de fin.",
    )


# =============================================================================
# UC11 / UC12 — Qualification et échéances de maintien (DS06, DS17)
# =============================================================================

class QualificationSerializer(serializers.ModelSerializer):
    agentDetail = serializers.SerializerMethodField()
    intituleFormation = serializers.CharField(source='formation.intitule', read_only=True)
    enAlerte = serializers.BooleanField(read_only=True)
    echue = serializers.BooleanField(read_only=True)
    joursAvantEcheance = serializers.IntegerField(read_only=True)
    dateDebutAlerte = serializers.DateField(read_only=True)

    class Meta:
        model = Qualification
        fields = [
            'id', 'formation', 'intituleFormation', 'agentDetail',
            'dateObtention', 'dateEcheanceMaintien', 'dateDebutAlerte',
            'enAlerte', 'echue', 'joursAvantEcheance',
            'dateCreation', 'dateModification',
        ]
        # RG20 — l'échéance est calculée, jamais saisie.
        read_only_fields = [
            'id', 'dateEcheanceMaintien', 'dateCreation', 'dateModification',
        ]

    def get_agentDetail(self, obj) -> dict | None:
        return agent_resume(obj.agent)


# =============================================================================
# UC26 — Pièces du dossier (DS14)
# =============================================================================

class PieceDossierSerializer(serializers.ModelSerializer):
    """
    DS14 — deposerPiece(typePiece, fichier) puis verifierFichier(fichier).

    RG24 — la taille du fichier est contrôlée par le validateur du modèle ;
    le message d'erreur remonte ici en 400.
    """

    agentDetail = serializers.SerializerMethodField()
    libelleType = serializers.CharField(source='get_typePiece_display', read_only=True)
    nomFichier = serializers.SerializerMethodField()
    tailleFichier = serializers.SerializerMethodField()
    urlTelechargement = serializers.SerializerMethodField()

    class Meta:
        model = PieceDossier
        fields = [
            'id', 'agent', 'agentDetail', 'typePiece', 'libelleType',
            'fichier', 'nomFichier', 'tailleFichier', 'urlTelechargement',
            'dateDepot',
        ]
        read_only_fields = ['id', 'agent', 'dateDepot']
        # Le champ reste nécessaire au dépôt, mais il ne ressort plus : publier
        # le chemin sous `/media/` revenait à donner un lien que rien ne garde.
        # Le téléchargement passe désormais par `urlTelechargement`, servi par
        # l'action `telecharger` de la vue, qui applique RG15.
        extra_kwargs = {'fichier': {'write_only': True}}

    def get_agentDetail(self, obj) -> dict | None:
        return agent_resume(obj.agent)

    def get_nomFichier(self, obj) -> str:
        import os

        return os.path.basename(obj.fichier.name) if obj.fichier else ''

    def get_tailleFichier(self, obj) -> int | None:
        try:
            return obj.fichier.size if obj.fichier else None
        except (OSError, ValueError):
            return None

    def get_urlTelechargement(self, obj) -> str | None:
        """
        Adresse de téléchargement contrôlé, ou None si la pièce n'a pas de
        fichier.

        `reverse()` plutôt qu'un chemin écrit à la main : la route peut être
        remontée ailleurs, et un lien périmé ne se verrait qu'à l'usage. Le
        lien reste relatif à la racine, ce qui suffit — React et l'API
        partagent la même origine — et n'exige donc aucune requête, alors que
        la vue sérialise aussi hors requête (voir `create()`).
        """
        if not obj.fichier:
            return None
        return reverse('piece-dossier-telecharger', args=[obj.pk])


# =============================================================================
# Modèles transitoires, hors spécification
# =============================================================================

class SpecialiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Specialite
        fields = ['id', 'code', 'libelle', 'description', 'active']


# =============================================================================
# Énumérations exposées à l'interface
# =============================================================================

def enumerations() -> dict:
    """Valeurs des listes déroulantes, pour éviter de les coder dans React."""
    return {
        'typesFormation': [
            {'valeur': v, 'libelle': str(l)} for v, l in TypeFormation.choices
        ],
        'typesPiece': [
            {'valeur': v, 'libelle': str(l)} for v, l in TypePieceDossier.choices
        ],
        'etatsPeriodeEssai': [
            {'valeur': v, 'libelle': str(l)} for v, l in EtatPeriodeEssai.choices
        ],
    }
