"""
Sérialiseurs du module « evaluations ».

LOT 3 — banque de questions (UC13) et génération d'une évaluation (UC14).
Règles appliquées ici : RG11 (difficulté 1 à 5, versions), et la cohérence
exigée par UC13 : au moins deux propositions, dont au moins une correcte.
"""

from rest_framework import serializers

from .models import (
    AvisCorrection,
    Copie,
    Evaluation,
    Proposition,
    Question,
    Reponse,
    StatutCopie,
    TypeEvaluation,
    TypeQuestion,
)


def agent_resume(agent) -> dict | None:
    if agent is None:
        return None
    return {
        'id': agent.id,
        'matricule': agent.matricule,
        'nomComplet': agent.nomComplet,
    }


# =============================================================================
# UC13 — Banque de questions (DS07)
# =============================================================================

class PropositionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Proposition
        fields = ['id', 'texte', 'estCorrecte']


class PropositionEcritureSerializer(serializers.Serializer):
    """Proposition saisie dans le formulaire de question."""

    texte = serializers.CharField()
    estCorrecte = serializers.BooleanField(default=False)


class QuestionSerializer(serializers.ModelSerializer):
    """Lecture : une question et ses propositions."""

    propositions = PropositionSerializer(many=True, read_only=True)
    libelleType = serializers.CharField(source='get_type_display', read_only=True)
    concepteurDetail = serializers.SerializerMethodField()
    estUtilisee = serializers.BooleanField(read_only=True)
    estCorrigeable = serializers.BooleanField(read_only=True)
    nombreEvaluations = serializers.SerializerMethodField()

    class Meta:
        model = Question
        fields = [
            'id', 'enonce', 'type', 'libelleType', 'difficulte',
            'version', 'active', 'points',
            'propositions', 'concepteur', 'concepteurDetail',
            'estUtilisee', 'estCorrigeable', 'nombreEvaluations',
            'archiveOrigine', 'dateCreation',
        ]
        read_only_fields = [
            'id', 'version', 'concepteur', 'archiveOrigine', 'dateCreation',
        ]

    def get_concepteurDetail(self, obj) -> dict | None:
        return agent_resume(obj.concepteur)

    def get_nombreEvaluations(self, obj) -> int:
        return obj.evaluations.count()


class QuestionEcritureSerializer(serializers.ModelSerializer):
    """
    Écriture : une question et ses propositions (DS07).

    UC13 — au moins deux propositions, dont au moins une correcte.
    RG11 — la difficulté est bornée à 1..5 par le validateur du modèle.
    """

    propositions = PropositionEcritureSerializer(many=True)

    class Meta:
        model = Question
        fields = ['id', 'enonce', 'type', 'difficulte', 'points', 'propositions']

    def validate_difficulte(self, valeur):
        # RG11 — le validateur du modèle fait foi ; on double le contrôle ici
        # pour renvoyer un message clair en 400 plutôt qu'une erreur de modèle.
        if not 1 <= valeur <= 5:
            raise serializers.ValidationError(
                "La difficulté doit être comprise entre 1 et 5."
            )
        return valeur

    def validate_propositions(self, propositions):
        if len(propositions) < 2:
            raise serializers.ValidationError(
                "Une question doit comporter au moins deux propositions."
            )
        if not any(p.get('estCorrecte') for p in propositions):
            raise serializers.ValidationError(
                "Une question doit comporter au moins une proposition correcte."
            )
        textes = [p['texte'].strip() for p in propositions]
        if len(set(textes)) != len(textes):
            raise serializers.ValidationError(
                "Deux propositions ne peuvent pas avoir le même texte."
            )
        return propositions

    def validate(self, donnees):
        """
        Garde-fou au-delà de la spécification : deux questions **actives** ne
        peuvent pas porter le même énoncé.

        RG21 interdit qu'une même question figure deux fois dans une
        évaluation ; le tirage respecte cette règle ligne à ligne. Mais si la
        banque contient deux lignes au libellé identique, l'agent verrait
        malgré tout deux fois la même question. Le doublon est donc refusé à
        la saisie.

        Les versions successives d'une question (RG11) ne sont pas
        concernées : l'ancienne passe à `active = faux`.
        """
        enonce = (donnees.get('enonce') or '').strip()
        if not enonce:
            return donnees

        doublons = Question.objects.filter(active=True, enonce__iexact=enonce)
        if self.instance is not None:
            doublons = doublons.exclude(pk=self.instance.pk)
        if doublons.exists():
            raise serializers.ValidationError({
                'enonce': "Une question active porte déjà cet énoncé. "
                          "Modifiez-la plutôt que d'en créer une seconde.",
            })
        return donnees

    def create(self, donnees):
        propositions = donnees.pop('propositions')
        question = Question.objects.create(
            concepteur=self.context['request'].user, **donnees,
        )
        for proposition in propositions:
            question.ajouterProposition(
                proposition['texte'], proposition.get('estCorrecte', False),
            )
        return question

    def update(self, instance, donnees):
        """
        RG11 — une question **déjà utilisée** n'est jamais modifiée sur place :
        une nouvelle version est créée et l'ancienne est désactivée.
        """
        propositions = donnees.pop('propositions', None)

        if instance.estUtilisee:
            return instance.creerNouvelleVersion(
                enonce=donnees.get('enonce'),
                type=donnees.get('type'),
                difficulte=donnees.get('difficulte'),
                propositions=propositions,
                concepteur=self.context['request'].user,
            )

        # Question jamais utilisée : modification sur place.
        for champ, valeur in donnees.items():
            setattr(instance, champ, valeur)
        instance.save()
        if propositions is not None:
            instance.propositions.all().delete()
            for proposition in propositions:
                instance.ajouterProposition(
                    proposition['texte'], proposition.get('estCorrecte', False),
                )
        return instance


# =============================================================================
# UC14 — Génération d'une évaluation (DS08)
# =============================================================================

class EvaluationSerializer(serializers.ModelSerializer):
    """Lecture : une évaluation et son état (RG23)."""

    libelleType = serializers.CharField(source='get_type_display', read_only=True)
    concepteurDetail = serializers.SerializerMethodField()
    libelleEtat = serializers.CharField(read_only=True)
    estAVenir = serializers.BooleanField(read_only=True)
    estClose = serializers.BooleanField(read_only=True)
    ouverte = serializers.SerializerMethodField()
    repartitionParType = serializers.DictField(read_only=True)
    nombreCopies = serializers.SerializerMethodField()

    class Meta:
        model = Evaluation
        fields = [
            'id', 'type', 'libelleType', 'intitule',
            'dateHeureDebut', 'dateHeureFin', 'dureeMinutes',
            'nombreQuestions', 'concepteur', 'concepteurDetail',
            'ouverte', 'libelleEtat', 'estAVenir', 'estClose',
            'repartitionParType', 'nombreCopies',
            'statutHerite', 'dateCreation',
        ]
        read_only_fields = [
            'id', 'nombreQuestions', 'concepteur', 'statutHerite', 'dateCreation',
        ]

    def get_concepteurDetail(self, obj) -> dict | None:
        return agent_resume(obj.concepteur)

    def get_ouverte(self, obj) -> bool:
        return obj.estOuverte()

    def get_nombreCopies(self, obj) -> int:
        return obj.copies.count()


class EvaluationDetailSerializer(EvaluationSerializer):
    """Aperçu de l'évaluation avec ses questions (DS08)."""

    questions = QuestionSerializer(many=True, read_only=True)

    class Meta(EvaluationSerializer.Meta):
        fields = EvaluationSerializer.Meta.fields + ['questions']


class GenerationEvaluationSerializer(serializers.Serializer):
    """
    DS08 — parametrer(type, difficulté, nombre, début, fin).

    La difficulté est facultative : laissée vide, le tirage puise dans tous
    les niveaux.
    """

    type = serializers.ChoiceField(choices=TypeEvaluation.choices)
    nombreQuestions = serializers.IntegerField(min_value=1)
    difficulte = serializers.IntegerField(
        min_value=1, max_value=5, required=False, allow_null=True,
    )
    dateHeureDebut = serializers.DateTimeField()
    dateHeureFin = serializers.DateTimeField()
    intitule = serializers.CharField(required=False, allow_blank=True)
    dureeMinutes = serializers.IntegerField(min_value=1, required=False)

    def validate(self, donnees):
        if donnees['dateHeureFin'] <= donnees['dateHeureDebut']:
            raise serializers.ValidationError(
                "L'heure de fin doit être postérieure à l'heure de début."
            )
        # RG4 — une évaluation d'essai couvre les trois parties.
        if (donnees['type'] == TypeEvaluation.ESSAI
                and donnees['nombreQuestions'] < len(TypeQuestion.values)):
            raise serializers.ValidationError(
                "Une évaluation d'essai comporte trois parties : "
                "demandez au moins 3 questions."
            )
        return donnees


# =============================================================================
# UC15 — Composer une évaluation (DS09)
# =============================================================================

class PropositionSujetSerializer(serializers.ModelSerializer):
    """
    Proposition telle qu'elle est présentée à l'agent.

    `estCorrecte` est **volontairement absent** : le sujet ne doit pas
    divulguer la bonne réponse.
    """

    class Meta:
        model = Proposition
        fields = ['id', 'texte']


class QuestionSujetSerializer(serializers.ModelSerializer):
    """Question telle qu'elle est présentée à l'agent (DS09)."""

    propositions = PropositionSujetSerializer(many=True, read_only=True)
    libelleType = serializers.CharField(source='get_type_display', read_only=True)

    class Meta:
        model = Question
        fields = ['id', 'enonce', 'type', 'libelleType', 'difficulte', 'points',
                  'propositions']


class ReponseSujetSerializer(serializers.ModelSerializer):
    """Réponses déjà enregistrées, pour reprendre une composition interrompue."""

    propositionsChoisies = serializers.SerializerMethodField()

    class Meta:
        model = Reponse
        fields = ['question', 'propositionsChoisies']

    def get_propositionsChoisies(self, obj) -> list:
        return [proposition.pk for proposition in obj.propositions.all()]


class EnregistrementReponsesSerializer(serializers.Serializer):
    """
    RG23 — sauvegarde périodique pendant la composition.

    Format : {"reponses": {"<idQuestion>": [<idProposition>, …]}}
    """

    reponses = serializers.DictField(
        child=serializers.ListField(child=serializers.IntegerField()),
    )


# =============================================================================
# UC16 / UC18 — Copies (DS10)
# =============================================================================

class CopieSerializer(serializers.ModelSerializer):
    """
    Copie vue par un **agent** (UC18).

    RG16 — la note finale n'est communiquée qu'une fois la copie validée ;
    la note provisoire n'est jamais montrée à l'agent.
    """

    agentDetail = serializers.SerializerMethodField()
    evaluationDetail = serializers.SerializerMethodField()
    libelleStatut = serializers.CharField(source='get_statut_display', read_only=True)
    note = serializers.SerializerMethodField()
    # UC18 — l'écran n'offre le bouton que si le serveur l'autorise (RG16).
    telechargeable = serializers.BooleanField(read_only=True)

    class Meta:
        model = Copie
        fields = [
            'id', 'evaluation', 'evaluationDetail', 'agent', 'agentDetail',
            'statut', 'libelleStatut', 'dateSoumission', 'note', 'reussi',
            'dateDebut', 'telechargeable',
        ]
        read_only_fields = fields

    def get_agentDetail(self, obj) -> dict | None:
        return agent_resume(obj.agent)

    def get_evaluationDetail(self, obj) -> dict:
        return {
            'id': obj.evaluation_id,
            'type': obj.evaluation.type,
            'libelleType': obj.evaluation.get_type_display(),
            'intitule': obj.evaluation.intitule,
        }

    def get_note(self, obj) -> str | None:
        """RG16 — rien avant la validation."""
        return obj.noteVisibleParAgent

    def to_representation(self, instance):
        """RG16 — `reussi` n'a de sens qu'une fois la copie validée."""
        donnees = super().to_representation(instance)
        if instance.statut != StatutCopie.VALIDEE:
            donnees['reussi'] = None
        return donnees


class CopieCorrectionSerializer(serializers.ModelSerializer):
    """
    Copie vue par l'**évaluateur** ou l'**approbateur** (UC16, UC17).

    Ici la note provisoire est visible : c'est elle que l'évaluateur vérifie
    et ajuste avant de valider.
    """

    agentDetail = serializers.SerializerMethodField()
    evaluationDetail = serializers.SerializerMethodField()
    libelleStatut = serializers.CharField(source='get_statut_display', read_only=True)
    correcteurDetail = serializers.SerializerMethodField()
    estModifiable = serializers.BooleanField(read_only=True)
    nombreAvis = serializers.SerializerMethodField()
    telechargeable = serializers.BooleanField(read_only=True)

    class Meta:
        model = Copie
        fields = [
            'id', 'evaluation', 'evaluationDetail', 'agent', 'agentDetail',
            'statut', 'libelleStatut', 'dateSoumission',
            'noteProvisoire', 'noteFinale', 'reussi',
            'correcteur', 'correcteurDetail', 'dateCorrection',
            'estModifiable', 'nombreAvis', 'dateDebut', 'telechargeable',
        ]
        # ENF4 — la note et le statut ne se modifient que par valider().
        read_only_fields = fields

    def get_agentDetail(self, obj) -> dict | None:
        return agent_resume(obj.agent)

    def get_correcteurDetail(self, obj) -> dict | None:
        return agent_resume(obj.correcteur)

    def get_evaluationDetail(self, obj) -> dict:
        return {
            'id': obj.evaluation_id,
            'type': obj.evaluation.type,
            'libelleType': obj.evaluation.get_type_display(),
            'intitule': obj.evaluation.intitule,
        }

    def get_nombreAvis(self, obj) -> int:
        return obj.avis.count()


class ValidationCorrectionSerializer(serializers.Serializer):
    """DS10 — validerCorrection(idCopie, note)."""

    note = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0, max_value=100,
        required=False, allow_null=True,
        help_text="Laissée vide, la note provisoire est confirmée telle quelle.",
    )


# =============================================================================
# UC17 — Avis sur une correction (DS11)
# =============================================================================

class AvisCorrectionSerializer(serializers.ModelSerializer):
    """
    Avis porté sur une correction (UC17).

    L'agent lit les avis portés sur sa propre copie, mais **pas le nom de qui
    les a portés** : l'avis éclaire la note, il ne désigne pas son auteur à
    celui qu'il note. Le correcteur, l'approbateur et l'administrateur voient
    la signature.
    """

    approbateurDetail = serializers.SerializerMethodField()

    class Meta:
        model = AvisCorrection
        fields = ['id', 'copie', 'approbateur', 'approbateurDetail', 'commentaire', 'date']
        # La copie est désignée par l'URL, et l'approbateur est l'appelant.
        read_only_fields = ['id', 'copie', 'approbateur', 'date']

    def get_approbateurDetail(self, obj) -> dict | None:
        return agent_resume(obj.approbateur)

    def to_representation(self, instance):
        donnees = super().to_representation(instance)
        if not self._signature_visible():
            donnees['approbateur'] = None
            donnees['approbateurDetail'] = None
        return donnees

    def _signature_visible(self) -> bool:
        utilisateur = getattr(self.context.get('request'), 'user', None)
        if not getattr(utilisateur, 'is_authenticated', False):
            # Hors requête (schéma OpenAPI) : on retient le cas le plus
            # restreint, comme ailleurs dans le module.
            return False
        return (
            utilisateur.estAdministrateur
            or utilisateur.estApprobateur
            or utilisateur.aRole('evaluateur')
        )


# =============================================================================
# Énumérations exposées à l'interface
# =============================================================================

def enumerations() -> dict:
    return {
        'typesQuestion': [
            {'valeur': v, 'libelle': str(l)} for v, l in TypeQuestion.choices
        ],
        'typesEvaluation': [
            {'valeur': v, 'libelle': str(l)} for v, l in TypeEvaluation.choices
        ],
        'statutsCopie': [
            {'valeur': v, 'libelle': str(l)} for v, l in StatutCopie.choices
        ],
        'difficultes': [{'valeur': n, 'libelle': str(n)} for n in range(1, 6)],
    }
