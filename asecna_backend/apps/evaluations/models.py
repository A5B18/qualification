"""
Application « evaluations » — banque de questions, évaluations et copies.

LOT 3 — traduction du diagramme de classes pour :
  Question    → enonce, type, difficulte (1 à 5), version, active ;
                ajouterProposition(), selectionner()
  Proposition → texte, estCorrecte ; question (CASCADE, composition), ≥ 2
  Evaluation  → type (TypeEvaluation), dateHeureDebut, dateHeureFin,
                nombreQuestions ; concepteur, questions (M2M, ≥ 1) ;
                ajouterQuestions(), getQuestions(), estOuverte(), aDejaCompose()
  Copie       → dateSoumission, noteProvisoire, noteFinale, statut, reussi ;
                corrigerAutomatiquement(), getDetails(), valider(),
                calculerResultat()
  Reponse     → copie (CASCADE), question, propositions (M2M)
  AvisCorrection → commentaire, date ; copie, approbateur

Règles appliquées ici : RG4 (trois parties pour l'essai), RG5 (seuil unique),
RG11 (difficulté 1 à 5, versions des questions), RG18 (une seule composition
par agent), RG21 (tirage sans remise), RG23 (évaluation ouverte entre deux
heures).

LOT 4 — Copie, Reponse et AvisCorrection, avec la correction automatique
(`corrigerAutomatiquement`), la validation par l'évaluateur et l'avis de
l'approbateur.
"""

from __future__ import annotations

import random

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db.models import Case, IntegerField, Value, When
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.constantes import est_reussi


# =============================================================================
# Énumérations (section 4)
# =============================================================================

class TypeQuestion(models.TextChoices):
    """
    Les trois parties de l'évaluation d'essai (RG4, réponse P3 du dossier).
    """

    GENERALITES = 'generalites', _('Généralités ASECNA')
    TECHNIQUE = 'technique', _('Connaissances techniques')
    UNITE = 'unite', _("Unité d'affectation")


class TypeEvaluation(models.TextChoices):
    """Les quatre types d'évaluation du diagramme de classes."""

    ESSAI = 'essai', _("Évaluation de fin de période d'essai")
    MENTORAT = 'mentorat', _('Évaluation de mentorat')
    QUALIFICATION = 'qualification', _('Évaluation de qualification')
    MAINTIEN = 'maintien', _('Évaluation de maintien')


class BanqueInsuffisante(ValidationError):
    """
    RG21 — la banque ne contient pas assez de questions actives pour le
    tirage demandé.
    """


# =============================================================================
# Question (UC13, DS07)
# =============================================================================

class Question(models.Model):
    """
    Question de la banque (diagramme de classes : Question).

    RG11 — la difficulté va de 1 à 5, et une question **déjà utilisée** n'est
    jamais modifiée sur place : une nouvelle ligne est créée avec
    `version + 1` et `active = vrai`, l'ancienne passant à `active = faux`.
    Les copies déjà composées conservent ainsi la version qu'elles ont vue.
    """

    enonce = models.TextField(verbose_name=_('Énoncé'))
    type = models.CharField(
        max_length=20, choices=TypeQuestion.choices, verbose_name=_('Type'),
    )
    difficulte = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(5)],   # RG11
        verbose_name=_('Difficulté'),
        help_text=_('De 1 (facile) à 5 (très difficile).'),
    )
    version = models.PositiveSmallIntegerField(
        default=1,
        verbose_name=_('Version'),
        help_text=_('Incrémentée à chaque modification d\'une question déjà utilisée (RG11).'),
    )
    active = models.BooleanField(
        default=True,
        verbose_name=_('Active'),
        help_text=_('Seules les questions actives sont tirées dans une évaluation.'),
    )

    # ── Champs hors spécification, conservés ────────────────────────────────
    concepteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name='questionsRedigees', verbose_name=_('Rédigée par'),
    )
    points = models.PositiveSmallIntegerField(
        default=1, verbose_name=_('Points'),
        help_text=_('Barème de la question. Hors diagramme de classes.'),
    )
    archiveOrigine = models.JSONField(
        null=True, blank=True,
        verbose_name=_("Données d'origine"),
        help_text=_('Options et réponse attendue d\'avant le lot 3, conservées '
                    'pour les questions non convertibles en propositions.'),
    )
    dateCreation = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'evaluations_question'
        verbose_name = _('Question')
        verbose_name_plural = _('Questions')
        ordering = ['-dateCreation']
        indexes = [
            models.Index(fields=['type', 'difficulte', 'active'], name='idx_question_tirage'),
        ]

    def __str__(self) -> str:
        return f"[{self.get_type_display()}] v{self.version} — {self.enonce[:60]}"

    # ── Opérations du diagramme de classes ──────────────────────────────────

    def ajouterProposition(self, texte: str, estCorrecte: bool = False) -> 'Proposition':
        """DS07 — ajouterProposition(texte, estCorrecte)."""
        return Proposition.objects.create(
            question=self, texte=texte, estCorrecte=bool(estCorrecte),
        )

    @classmethod
    def selectionner(cls, typeEvaluation: str, nombreQuestions: int, difficulte=None):
        """
        DS08 — selectionner(type, difficulté, nombreQuestions).

        RG21 — tirage **sans remise** : une même question ne peut pas figurer
        deux fois dans une évaluation. Une banque insuffisante lève
        `BanqueInsuffisante` plutôt que de renvoyer moins de questions.

        RG4 — pour une évaluation d'essai, le tirage couvre les **trois
        parties** : généralités ASECNA, connaissances techniques et unité
        d'affectation.

        Seules les questions actives sont tirées (RG11).
        """
        if nombreQuestions < 1:
            raise ValidationError(_("Le nombre de questions doit être au moins de 1."))

        disponibles = cls.objects.filter(active=True)
        if difficulte:
            disponibles = disponibles.filter(difficulte=difficulte)

        if typeEvaluation == TypeEvaluation.ESSAI:
            return cls._tirer_trois_parties(disponibles, nombreQuestions)
        return cls._tirer(list(disponibles), nombreQuestions)

    @classmethod
    def _tirer(cls, population: list, nombre: int) -> list:
        """Tirage sans remise, avec contrôle de la taille de la banque (RG21)."""
        if len(population) < nombre:
            raise BanqueInsuffisante(
                _("La banque de questions est insuffisante : %(dispo)d question(s) "
                  "active(s) disponible(s) pour %(demande)d demandée(s).")
                % {'dispo': len(population), 'demande': nombre}
            )
        return random.sample(population, nombre)

    @classmethod
    def _tirer_trois_parties(cls, disponibles, nombreQuestions: int) -> list:
        """
        RG4 — l'évaluation d'essai comporte trois parties.

        Le nombre demandé est réparti entre les trois types ; le reste de la
        division est distribué aux premiers types.
        """
        types = list(TypeQuestion.values)
        if nombreQuestions < len(types):
            raise ValidationError(
                _("Une évaluation d'essai comporte trois parties : "
                  "demandez au moins %(n)d questions.") % {'n': len(types)}
            )

        base, reste = divmod(nombreQuestions, len(types))
        tirage = []
        manquants = []
        for indice, typeQuestion in enumerate(types):
            attendu = base + (1 if indice < reste else 0)
            population = list(disponibles.filter(type=typeQuestion))
            if len(population) < attendu:
                manquants.append(
                    f"{TypeQuestion(typeQuestion).label} : "
                    f"{len(population)} disponible(s) pour {attendu} demandée(s)"
                )
                continue
            tirage.extend(random.sample(population, attendu))

        if manquants:
            raise BanqueInsuffisante(
                _("La banque de questions est insuffisante pour couvrir les trois "
                  "parties de l'évaluation d'essai — %(details)s.")
                % {'details': ' ; '.join(manquants)}
            )

        random.shuffle(tirage)
        return tirage

    # ── RG11 — versions ─────────────────────────────────────────────────────

    @property
    def estUtilisee(self) -> bool:
        """
        Vrai si la question figure dans une évaluation ou a déjà reçu une
        réponse : elle ne peut alors plus être modifiée sur place (RG11).
        """
        return self.evaluations.exists() or self.reponses.exists()

    def creerNouvelleVersion(self, enonce=None, type=None, difficulte=None,
                             propositions=None, concepteur=None) -> 'Question':
        """
        RG11 — remplace une question déjà utilisée par une nouvelle version.

        L'ancienne ligne est désactivée et conservée telle quelle : les copies
        déjà composées continuent de pointer dessus. La nouvelle porte
        `version + 1` et `active = vrai`.

        :param propositions: liste de dicts {texte, estCorrecte} ; si elle est
                             omise, les propositions actuelles sont recopiées.
        """
        nouvelle = Question.objects.create(
            enonce=enonce if enonce is not None else self.enonce,
            type=type if type is not None else self.type,
            difficulte=difficulte if difficulte is not None else self.difficulte,
            version=self.version + 1,
            active=True,
            concepteur=concepteur or self.concepteur,
            points=self.points,
        )

        if propositions is None:
            propositions = [
                {'texte': p.texte, 'estCorrecte': p.estCorrecte}
                for p in self.propositions.all()
            ]
        for proposition in propositions:
            nouvelle.ajouterProposition(
                proposition['texte'], proposition.get('estCorrecte', False),
            )

        # L'ancienne version sort de la banque active.
        self.active = False
        self.save(update_fields=['active'])
        return nouvelle

    # ── Cohérence des propositions ──────────────────────────────────────────

    def verifierPropositions(self):
        """
        UC13 — une question comporte au moins deux propositions, dont au moins
        une correcte.
        """
        propositions = list(self.propositions.all())
        if len(propositions) < 2:
            raise ValidationError(
                _("Une question doit comporter au moins deux propositions.")
            )
        if not any(proposition.estCorrecte for proposition in propositions):
            raise ValidationError(
                _("Une question doit comporter au moins une proposition correcte.")
            )

    @property
    def estCorrigeable(self) -> bool:
        """
        Vrai si la question peut être corrigée automatiquement : au moins deux
        propositions, dont une correcte (lot 4).
        """
        propositions = list(self.propositions.all())
        return len(propositions) >= 2 and any(p.estCorrecte for p in propositions)


# =============================================================================
# Proposition (UC13, DS07)
# =============================================================================

class Proposition(models.Model):
    """
    Proposition de réponse d'une question (diagramme de classes : Proposition).

    Composition : la proposition n'existe pas sans sa question (CASCADE).
    Une question en comporte au moins deux (contrôlé par
    `Question.verifierPropositions()`, une contrainte de base ne pouvant pas
    exprimer un minimum de lignes liées).
    """

    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,          # composition
        related_name='propositions',
        verbose_name=_('Question'),
    )
    texte = models.TextField(verbose_name=_('Texte'))
    estCorrecte = models.BooleanField(default=False, verbose_name=_('Correcte'))

    class Meta:
        db_table = 'evaluations_proposition'
        verbose_name = _('Proposition')
        verbose_name_plural = _('Propositions')
        ordering = ['id']
        indexes = [
            models.Index(fields=['question'], name='idx_proposition_question'),
        ]

    def __str__(self) -> str:
        marque = '✔' if self.estCorrecte else '✘'
        return f"{marque} {self.texte[:60]}"


# =============================================================================
# Evaluation (UC14, DS08)
# =============================================================================

class Evaluation(models.Model):
    """
    Évaluation composée d'un ensemble de questions
    (diagramme de classes : Evaluation).

    RG23 — l'évaluation n'est accessible qu'entre `dateHeureDebut` et
    `dateHeureFin`.
    RG18 — un agent ne la compose qu'une seule fois.
    """

    type = models.CharField(
        max_length=20, choices=TypeEvaluation.choices, verbose_name=_('Type'),
    )
    dateHeureDebut = models.DateTimeField(verbose_name=_('Ouverture'))
    dateHeureFin = models.DateTimeField(verbose_name=_('Fermeture'))
    nombreQuestions = models.PositiveSmallIntegerField(
        default=0, verbose_name=_('Nombre de questions'),
    )
    concepteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name='evaluationsConcues', verbose_name=_('Concepteur'),
    )
    questions = models.ManyToManyField(
        Question, related_name='evaluations', blank=True, verbose_name=_('Questions'),
    )

    # ── Champs hors spécification, conservés ────────────────────────────────
    intitule = models.CharField(max_length=200, blank=True, verbose_name=_('Intitulé'))
    dureeMinutes = models.PositiveIntegerField(
        default=60, verbose_name=_('Durée du créneau (minutes)'),
        help_text=_("Déduite de l'ouverture et de la fermeture à la "
                    "création. RG23 ne dépend que de ces deux heures : ce "
                    "champ les résume, il ne les commande pas."),
    )
    statutHerite = models.CharField(
        max_length=20, blank=True,
        verbose_name=_('Ancien statut (archive)'),
        help_text=_("Valeur héritée (brouillon, publié, clos). Purement "
                    "informative : RG23 ne dépend que des heures d'ouverture "
                    "et de fermeture."),
    )
    dateCreation = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'evaluations_evaluation'
        verbose_name = _('Évaluation')
        verbose_name_plural = _('Évaluations')
        ordering = ['-dateHeureDebut']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(dateHeureFin__gt=models.F('dateHeureDebut')),
                name='evaluation_fin_apres_debut',
            ),
        ]
        indexes = [
            models.Index(fields=['type'], name='idx_evaluation_type'),
            models.Index(fields=['dateHeureDebut', 'dateHeureFin'], name='idx_evaluation_creneau'),
        ]

    def __str__(self) -> str:
        return f"{self.get_type_display()} du {self.dateHeureDebut:%d/%m/%Y %H:%M}"

    def clean(self):
        super().clean()
        if self.dateHeureDebut and self.dateHeureFin:
            if self.dateHeureFin <= self.dateHeureDebut:
                raise ValidationError(
                    _("L'heure de fin doit être postérieure à l'heure de début.")
                )

    # ── Opérations du diagramme de classes ──────────────────────────────────

    def ajouterQuestions(self, questions) -> int:
        """
        DS08 — ajouterQuestions(liste).

        RG21 — le tirage étant sans remise, `set()` garantit en plus qu'aucun
        doublon ne peut entrer dans l'évaluation.
        """
        self.questions.set(questions)
        self.nombreQuestions = self.questions.count()
        self.save(update_fields=['nombreQuestions'])
        return self.nombreQuestions

    def getQuestions(self):
        """
        DS09 — questions et propositions présentées à l'agent.

        RG4 — l'évaluation d'essai comporte trois parties : les questions
        sortent donc **groupées par partie**, dans l'ordre de l'énumération.

        Sans cet ordre, la relation reprenait l'ordre par défaut du modèle
        (`-dateCreation`), c'est-à-dire l'ordre où la banque avait été
        alimentée. Sur une évaluation de cent questions, l'agent recevait
        trente-trois « unité d'affectation » à la suite, puis trente-trois
        « connaissances techniques », sans que rien ne l'annonce : le tirage
        semblait déséquilibré alors qu'il ne l'était pas.
        """
        rang_de_la_partie = Case(
            *[
                When(type=valeur, then=Value(indice))
                for indice, valeur in enumerate(TypeQuestion.values)
            ],
            output_field=IntegerField(),
        )
        return (
            self.questions
            .prefetch_related('propositions')
            .annotate(rangPartie=rang_de_la_partie)
            .order_by('rangPartie', 'pk')
        )

    def estOuverte(self) -> bool:
        """RG23 — l'évaluation n'est accessible qu'entre ses deux heures."""
        maintenant = timezone.now()
        return self.dateHeureDebut <= maintenant <= self.dateHeureFin

    def aDejaCompose(self, agent) -> bool:
        """RG18 — une évaluation n'est composée qu'une seule fois par agent."""
        return self.copies.filter(agent=agent).exists()

    # ── Confort d'affichage ─────────────────────────────────────────────────

    @property
    def estAVenir(self) -> bool:
        return timezone.now() < self.dateHeureDebut

    @property
    def estClose(self) -> bool:
        return timezone.now() > self.dateHeureFin

    @property
    def libelleEtat(self) -> str:
        if self.estAVenir:
            return str(_('À venir'))
        if self.estClose:
            # « Close » seul entre en collision avec le catalogue de traduction
            # de Django, qui le rend par « Fermer ».
            return str(_('Terminée'))
        return str(_('Ouverte'))

    @property
    def repartitionParType(self) -> dict:
        """RG4 — nombre de questions de chaque partie."""
        compte = {valeur: 0 for valeur in TypeQuestion.values}
        for typeQuestion in self.questions.values_list('type', flat=True):
            compte[typeQuestion] = compte.get(typeQuestion, 0) + 1
        return compte


# =============================================================================
# Copie (UC15, UC16, UC18 — DS09, DS10)
# =============================================================================

class StatutCopie(models.TextChoices):
    """
    États d'une copie (figure D6).

    `EN_COURS` matérialise l'état initial du diagramme : RG23 impose une
    « sauvegarde périodique des réponses » **avant** la soumission, les
    réponses doivent donc avoir un support. Les trois états nommés dans la
    spécification sont les trois suivants.
    """

    EN_COURS = 'enCours', _('En cours de composition')
    SOUMISE = 'soumise', _('Soumise')
    CORRIGEE = 'corrigee', _('Corrigée')
    VALIDEE = 'validee', _('Validée')


class Copie(models.Model):
    """
    Copie d'un agent sur une évaluation (diagramme de classes : Copie).

    RG16 — la note finale n'existe qu'après validation ; l'agent ne voit que
    `noteProvisoire` tant que le statut n'est pas « validée », et le
    sérialiseur masque `noteFinale`.
    RG18 — un agent ne compose une évaluation qu'une seule fois : la
    contrainte d'unicité (evaluation, agent) est **inconditionnelle**.
    ENF4 — une copie validée ne peut plus être modifiée.
    """

    evaluation = models.ForeignKey(
        Evaluation, on_delete=models.CASCADE,
        related_name='copies', verbose_name=_('Évaluation'),
    )
    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='copies', verbose_name=_('Agent'),
    )
    dateSoumission = models.DateTimeField(
        null=True, blank=True, verbose_name=_('Date de soumission'),
    )
    noteProvisoire = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        verbose_name=_('Note provisoire (/100)'),
        help_text=_('Calculée par la correction automatique.'),
    )
    noteFinale = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        verbose_name=_('Note finale (/100)'),
        help_text=_("Fixée par l'évaluateur à la validation (RG16)."),
    )
    statut = models.CharField(
        max_length=20, choices=StatutCopie.choices,
        default=StatutCopie.EN_COURS, verbose_name=_('Statut'),
    )
    reussi = models.BooleanField(
        null=True, blank=True, verbose_name=_('Réussi'),
        help_text=_('Calculé : la note finale atteint-elle 70/100 ? (RG5)'),
    )
    correcteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='copiesCorrigees', verbose_name=_('Correcteur'),
    )

    # ── Champs hors spécification, conservés ────────────────────────────────
    dateDebut = models.DateTimeField(auto_now_add=True, verbose_name=_('Ouverte le'))
    dateCorrection = models.DateTimeField(
        null=True, blank=True, verbose_name=_('Corrigée le'),
    )
    dateModification = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'evaluations_copie'
        verbose_name = _('Copie')
        verbose_name_plural = _('Copies')
        ordering = ['-dateDebut']
        constraints = [
            # RG18 — une évaluation n'est composée qu'une seule fois par agent.
            # La contrainte est inconditionnelle : c'était le défaut relevé
            # par l'audit, où elle ne portait que sur les copies en cours.
            models.UniqueConstraint(
                fields=['evaluation', 'agent'], name='unicite_copie_par_agent',
            ),
        ]
        indexes = [
            models.Index(fields=['agent', 'statut'], name='idx_copie_agent_statut'),
            models.Index(fields=['evaluation', 'statut'], name='idx_copie_eval_statut'),
        ]

    def __str__(self) -> str:
        return f"Copie de {self.agent.matricule} — {self.evaluation} [{self.statut}]"

    # ── ENF4 — intégrité ────────────────────────────────────────────────────

    @property
    def estModifiable(self) -> bool:
        """ENF4 — une copie validée ne peut plus être modifiée."""
        return self.statut != StatutCopie.VALIDEE

    def _interdire_si_validee(self):
        if self.statut == StatutCopie.VALIDEE:
            raise ValidationError(
                _("Cette copie est validée : elle ne peut plus être modifiée.")
            )

    # ── Composition (RG23) ──────────────────────────────────────────────────

    def enregistrerReponses(self, reponses: dict):
        """
        RG23 — sauvegarde périodique des réponses pendant la composition.

        :param reponses: {identifiant de question: [identifiants de proposition]}
        """
        self._interdire_si_validee()
        if self.statut not in (StatutCopie.EN_COURS,):
            raise ValidationError(
                _("Cette copie a déjà été soumise : les réponses ne peuvent plus changer.")
            )

        questions = {q.pk: q for q in self.evaluation.questions.all()}
        for idQuestion, idPropositions in reponses.items():
            question = questions.get(int(idQuestion))
            if question is None:
                continue
            reponse, _creee = Reponse.objects.get_or_create(
                copie=self, question=question,
            )
            # On ne retient que des propositions appartenant à la question.
            valides = Proposition.objects.filter(
                question=question, pk__in=idPropositions or [],
            )
            reponse.propositions.set(valides)
        return self.reponses.count()

    def soumettre(self, automatique: bool = False):
        """
        D6 — soumettre, ou soumission automatique à l'heure de fin (RG23).

        La correction automatique suit immédiatement.
        """
        self._interdire_si_validee()
        if self.statut != StatutCopie.EN_COURS:
            raise ValidationError(_("Cette copie a déjà été soumise."))

        self.dateSoumission = timezone.now()
        self.statut = StatutCopie.SOUMISE
        self.save(update_fields=['dateSoumission', 'statut', 'dateModification'])
        self.corrigerAutomatiquement()
        return self

    # ── Opérations du diagramme de classes ──────────────────────────────────

    def corrigerAutomatiquement(self):
        """
        D6 — corrigerAutomatiquement() : produit la **note provisoire**.

        Une réponse est juste lorsque les propositions cochées sont exactement
        les propositions correctes de la question. Le barème est celui de
        l'évaluation entière : une question laissée sans réponse compte zéro.
        """
        from decimal import Decimal

        self._interdire_si_validee()

        total = self.evaluation.questions.aggregate(
            total=models.Sum('points'),
        )['total'] or 0
        if not total:
            self.noteProvisoire = Decimal('0.00')
        else:
            obtenu = sum(
                reponse.question.points
                for reponse in self.reponses.select_related('question').prefetch_related(
                    'propositions', 'question__propositions',
                )
                if reponse.estCorrecte
            )
            self.noteProvisoire = round(
                (Decimal(obtenu) / Decimal(total)) * Decimal('100'), 2,
            )

        self.statut = StatutCopie.CORRIGEE
        self.dateCorrection = timezone.now()
        self.save(update_fields=[
            'noteProvisoire', 'statut', 'dateCorrection', 'dateModification',
        ])
        return self.noteProvisoire

    def valider(self, note=None, evaluateur=None):
        """
        D6 et DS10 — valider(note, évaluateur).

        L'évaluateur confirme ou ajuste la note provisoire ; la note devient
        **définitive** et le résultat est calculé (RG5, RG16).
        """
        self._interdire_si_validee()
        if self.statut != StatutCopie.CORRIGEE:
            raise ValidationError(
                _("Seule une copie corrigée peut être validée (figure D6).")
            )

        self.noteFinale = self.noteProvisoire if note is None else note
        self.correcteur = evaluateur
        self.statut = StatutCopie.VALIDEE
        self.calculerResultat()
        self.save(update_fields=[
            'noteFinale', 'correcteur', 'statut', 'reussi', 'dateModification',
        ])
        return self.reussi

    def calculerResultat(self):
        """RG5 — réussi si la note finale atteint 70/100."""
        self.reussi = None if self.noteFinale is None else est_reussi(self.noteFinale)
        return self.reussi

    def getDetails(self) -> dict:
        """DS10 — réponses et note provisoire présentées au correcteur."""
        return {
            'id': self.pk,
            'agent': self.agent.getInformations(),
            'evaluation': {
                'id': self.evaluation.pk,
                'type': self.evaluation.type,
                'intitule': self.evaluation.intitule,
            },
            'statut': self.statut,
            'dateSoumission': self.dateSoumission,
            'noteProvisoire': self.noteProvisoire,
            'noteFinale': self.noteFinale,
            'reussi': self.reussi,
            'reponses': [
                {
                    'question': reponse.question.enonce,
                    'propositionsChoisies': [p.texte for p in reponse.propositions.all()],
                    'propositionsAttendues': [
                        p.texte for p in reponse.question.propositions.filter(estCorrecte=True)
                    ],
                    'correcte': reponse.estCorrecte,
                }
                for reponse in self.reponses.select_related('question')
                                   .prefetch_related('propositions', 'question__propositions')
            ],
        }

    # ── RG16 — visibilité de la note ────────────────────────────────────────

    @property
    def noteVisibleParAgent(self):
        """
        RG16 — l'agent ne voit la note finale qu'une fois la copie validée.
        Avant cela, aucune note ne lui est communiquée.
        """
        return self.noteFinale if self.statut == StatutCopie.VALIDEE else None

    @property
    def telechargeable(self) -> bool:
        """
        UC18 — seule une copie **validée** peut être éditée et téléchargée.

        Même raison que RG16 : avant la validation la note n'est pas
        définitive, la copie corrigée ne doit donc pas quitter l'application.
        Le PDF n'est pas stocké : il est édité à la demande (`canevas.py`).
        """
        return self.statut == StatutCopie.VALIDEE


# =============================================================================
# Reponse (UC15, DS09)
# =============================================================================

class Reponse(models.Model):
    """
    Réponse d'un agent à une question (diagramme de classes : Reponse).

    Composition : la réponse n'existe pas sans sa copie (CASCADE).
    Le diagramme ne lui donne aucun attribut : la justesse se **déduit** des
    propositions cochées, elle n'est pas stockée.
    """

    copie = models.ForeignKey(
        Copie, on_delete=models.CASCADE,        # composition
        related_name='reponses', verbose_name=_('Copie'),
    )
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE,
        related_name='reponses', verbose_name=_('Question'),
    )
    propositions = models.ManyToManyField(
        Proposition, blank=True,
        related_name='reponses', verbose_name=_('Propositions choisies'),
    )

    # ── Hors spécification : archive de l'ancien texte libre (risque R3) ────
    reponseArchive = models.TextField(
        blank=True,
        verbose_name=_("Réponse d'origine (archive)"),
        help_text=_("Texte libre saisi avant le lot 4, conservé pour ne rien perdre."),
    )
    dateReponse = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'evaluations_reponse'
        verbose_name = _('Réponse')
        verbose_name_plural = _('Réponses')
        constraints = [
            models.UniqueConstraint(
                fields=['copie', 'question'], name='unicite_reponse_par_question',
            ),
        ]

    def __str__(self) -> str:
        marque = '✓' if self.estCorrecte else '✗'
        return f"Réponse [{marque}] de {self.copie.agent.matricule} à Q{self.question_id}"

    @property
    def estCorrecte(self) -> bool:
        """
        Juste lorsque les propositions cochées sont **exactement** les
        propositions correctes de la question.
        """
        attendues = {
            p.pk for p in self.question.propositions.all() if p.estCorrecte
        }
        if not attendues:
            return False
        choisies = {p.pk for p in self.propositions.all()}
        return choisies == attendues


# =============================================================================
# AvisCorrection (UC17, DS11)
# =============================================================================

class AvisCorrection(models.Model):
    """
    Avis d'un approbateur sur une correction
    (diagramme de classes : AvisCorrection).

    L'avis est consultatif : il ne modifie ni la note ni le statut de la
    copie, conformément à la figure D6 où aucune transition n'en part.
    """

    copie = models.ForeignKey(
        Copie, on_delete=models.CASCADE,
        related_name='avis', verbose_name=_('Copie'),
    )
    approbateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name='avisDonnes', verbose_name=_('Approbateur'),
    )
    commentaire = models.TextField(verbose_name=_('Commentaire'))
    date = models.DateTimeField(auto_now_add=True, verbose_name=_('Date'))

    class Meta:
        db_table = 'evaluations_avis_correction'
        verbose_name = _('Avis sur une correction')
        verbose_name_plural = _('Avis sur les corrections')
        ordering = ['-date']
        indexes = [
            models.Index(fields=['copie'], name='idx_avis_copie'),
        ]

    def __str__(self) -> str:
        return f"Avis de {self.approbateur.matricule} sur la copie {self.copie_id}"
