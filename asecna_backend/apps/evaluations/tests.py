"""
Tests du lot 3 — banque de questions et génération des évaluations.

Règles couvertes : RG4 (trois parties de l'évaluation d'essai), RG11
(difficulté 1 à 5, versions des questions), RG21 (tirage sans remise, banque
insuffisante), plus RG18 et RG23 pour les opérations du diagramme de classes.

Les scénarios T13, T14 et T15 de la section 9 sont repris ici.
"""

import datetime

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from core.test_utils import MOT_DE_PASSE_ESSAI, creer_utilisateur, unite_essai

from .models import (
    BanqueInsuffisante,
    Evaluation,
    Copie,
    Proposition,
    Question,
    TypeEvaluation,
    TypeQuestion,
)


class BaseEvaluations(TestCase):
    """Jeu d'essai : un évaluateur, un agent, et une banque de questions."""

    @classmethod
    def setUpTestData(cls):
        cls.unite = unite_essai('QIP', 'Unité QIP')
        cls.evaluateur = creer_utilisateur('EVA-300', roles=['evaluateur'], unite=cls.unite)
        cls.agent = creer_utilisateur('AGT-300', roles=['agent'], unite=cls.unite)
        cls.autreAgent = creer_utilisateur('AGT-301', roles=['agent'], unite=cls.unite)

    def setUp(self):
        self.client = APIClient()

    def connecter(self, utilisateur):
        reponse = self.client.post(
            reverse('connexion'),
            {'identifiant': utilisateur.identifiant, 'motDePasse': MOT_DE_PASSE_ESSAI},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

    def creer_question(self, type=TypeQuestion.GENERALITES, difficulte=1,
                       enonce=None, avec_propositions=True, active=True):
        question = Question.objects.create(
            enonce=enonce or f'Question {type} niveau {difficulte}',
            type=type, difficulte=difficulte, active=active,
            concepteur=self.evaluateur,
        )
        if avec_propositions:
            question.ajouterProposition('Bonne réponse', True)
            question.ajouterProposition('Mauvaise réponse', False)
        return question

    def remplir_banque(self, par_type=4, difficulte=1):
        """Crée `par_type` questions actives pour chacune des trois parties."""
        questions = []
        for typeQuestion in TypeQuestion.values:
            for numero in range(par_type):
                questions.append(self.creer_question(
                    type=typeQuestion, difficulte=difficulte,
                    enonce=f'{typeQuestion} #{numero}',
                ))
        return questions

    @staticmethod
    def creneau(dans_heures=0, duree_heures=2):
        debut = timezone.now() + datetime.timedelta(hours=dans_heures)
        return debut, debut + datetime.timedelta(hours=duree_heures)


# =============================================================================
# RG11 — difficulté de 1 à 5 (test d'acceptation T13)
# =============================================================================

class TestDifficulteQuestion(BaseEvaluations):
    """RG11."""

    def test_t13_une_question_de_difficulte_6_est_refusee(self):
        question = Question(
            enonce='Trop difficile', type=TypeQuestion.TECHNIQUE,
            difficulte=6, concepteur=self.evaluateur,
        )
        with self.assertRaises(ValidationError):
            question.full_clean()

    def test_t13_via_api(self):
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('question-list'),
            {
                'enonce': 'Trop difficile', 'type': TypeQuestion.TECHNIQUE,
                'difficulte': 6,
                'propositions': [
                    {'texte': 'A', 'estCorrecte': True},
                    {'texte': 'B', 'estCorrecte': False},
                ],
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rg11_difficulte_0_refusee(self):
        question = Question(
            enonce='Niveau nul', type=TypeQuestion.TECHNIQUE,
            difficulte=0, concepteur=self.evaluateur,
        )
        with self.assertRaises(ValidationError):
            question.full_clean()

    def test_rg11_difficultes_1_a_5_acceptees(self):
        for niveau in range(1, 6):
            with self.subTest(difficulte=niveau):
                question = Question(
                    enonce=f'Niveau {niveau}', type=TypeQuestion.TECHNIQUE,
                    difficulte=niveau, concepteur=self.evaluateur,
                )
                question.full_clean()   # ne doit pas lever


# =============================================================================
# RG11 — versions des questions (test d'acceptation T14)
# =============================================================================

class TestVersionsQuestion(BaseEvaluations):
    """RG11."""

    def setUp(self):
        super().setUp()
        self.question = self.creer_question(enonce='Énoncé initial')

    def test_une_question_jamais_utilisee_est_modifiee_sur_place(self):
        self.connecter(self.evaluateur)
        reponse = self.client.put(
            reverse('question-detail', args=[self.question.pk]),
            {
                'enonce': 'Énoncé corrigé', 'type': TypeQuestion.GENERALITES,
                'difficulte': 2,
                'propositions': [
                    {'texte': 'A', 'estCorrecte': True},
                    {'texte': 'B', 'estCorrecte': False},
                ],
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertFalse(reponse.data['nouvelleVersionCreee'])
        self.assertEqual(reponse.data['version'], 1)
        self.assertEqual(Question.objects.count(), 1)

    def test_t14_modifier_une_question_deja_utilisee_cree_une_version(self):
        """
        T14 — nouvelle version créée, ancienne copie inchangée.
        """
        debut, fin = self.creneau(dans_heures=-1)
        evaluation = Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION, dateHeureDebut=debut, dateHeureFin=fin,
            concepteur=self.evaluateur,
        )
        evaluation.ajouterQuestions([self.question])
        self.assertTrue(self.question.estUtilisee)

        nouvelle = self.question.creerNouvelleVersion(
            enonce='Énoncé corrigé', difficulte=3,
        )

        # La nouvelle version est active et porte le numéro suivant.
        self.assertEqual(nouvelle.version, 2)
        self.assertTrue(nouvelle.active)
        self.assertEqual(nouvelle.enonce, 'Énoncé corrigé')
        self.assertEqual(nouvelle.propositions.count(), 2)

        # L'ancienne sort de la banque mais reste intacte.
        self.question.refresh_from_db()
        self.assertFalse(self.question.active)
        self.assertEqual(self.question.enonce, 'Énoncé initial')
        self.assertEqual(self.question.version, 1)

        # L'évaluation déjà constituée continue de pointer sur l'ancienne.
        self.assertIn(self.question, evaluation.questions.all())
        self.assertNotIn(nouvelle, evaluation.questions.all())

    def test_t14_via_api(self):
        debut, fin = self.creneau(dans_heures=-1)
        evaluation = Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION, dateHeureDebut=debut, dateHeureFin=fin,
            concepteur=self.evaluateur,
        )
        evaluation.ajouterQuestions([self.question])

        self.connecter(self.evaluateur)
        reponse = self.client.put(
            reverse('question-detail', args=[self.question.pk]),
            {
                'enonce': 'Énoncé corrigé', 'type': TypeQuestion.GENERALITES,
                'difficulte': 3,
                'propositions': [
                    {'texte': 'A', 'estCorrecte': True},
                    {'texte': 'B', 'estCorrecte': False},
                ],
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertTrue(reponse.data['nouvelleVersionCreee'])
        self.assertEqual(reponse.data['version'], 2)
        self.assertEqual(reponse.data['versionPrecedente'], self.question.pk)

        self.question.refresh_from_db()
        self.assertFalse(self.question.active)

    def test_rg11_seules_les_questions_actives_sont_tirees(self):
        self.remplir_banque(par_type=2)
        anciennes = list(Question.objects.filter(active=True))
        # On désactive tout sauf trois questions, une par partie.
        gardees = []
        for typeQuestion in TypeQuestion.values:
            gardees.append(
                Question.objects.filter(active=True, type=typeQuestion).first()
            )
        Question.objects.exclude(pk__in=[q.pk for q in gardees]).update(active=False)

        tirage = Question.selectionner(TypeEvaluation.ESSAI, 3)
        self.assertEqual({q.pk for q in tirage}, {q.pk for q in gardees})
        self.assertTrue(all(q.active for q in tirage))
        self.assertLessEqual(len(tirage), len(anciennes))

    def test_une_question_utilisee_ne_se_supprime_pas_elle_se_desactive(self):
        debut, fin = self.creneau(dans_heures=-1)
        evaluation = Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION, dateHeureDebut=debut, dateHeureFin=fin,
            concepteur=self.evaluateur,
        )
        evaluation.ajouterQuestions([self.question])

        self.connecter(self.evaluateur)
        reponse = self.client.delete(
            reverse('question-detail', args=[self.question.pk])
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.question.refresh_from_db()
        self.assertFalse(self.question.active)
        self.assertTrue(Question.objects.filter(pk=self.question.pk).exists())


# =============================================================================
# RG21 — tirage sans remise (test d'acceptation T15)
# =============================================================================

class TestTirageQuestions(BaseEvaluations):
    """RG21."""

    def test_t15_generer_20_questions_quand_la_banque_en_a_15(self):
        """T15 — message d'erreur, pas de doublon."""
        self.remplir_banque(par_type=5)   # 15 questions actives
        self.assertEqual(Question.objects.filter(active=True).count(), 15)

        with self.assertRaises(BanqueInsuffisante):
            Question.selectionner(TypeEvaluation.QUALIFICATION, 20)

    def test_t15_via_api_aucune_evaluation_nest_creee(self):
        self.remplir_banque(par_type=5)
        avant = Evaluation.objects.count()

        debut, fin = self.creneau(dans_heures=1)
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('evaluation-generer'),
            {
                'type': TypeEvaluation.QUALIFICATION, 'nombreQuestions': 20,
                'dateHeureDebut': debut.isoformat(), 'dateHeureFin': fin.isoformat(),
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(reponse.data['error']['code'], 'banque_insuffisante')
        # Aucune évaluation vide ne doit rester en base.
        self.assertEqual(Evaluation.objects.count(), avant)

    def test_rg21_le_tirage_ne_contient_aucun_doublon(self):
        self.remplir_banque(par_type=5)
        for _ in range(20):
            tirage = Question.selectionner(TypeEvaluation.QUALIFICATION, 10)
            identifiants = [question.pk for question in tirage]
            self.assertEqual(len(identifiants), len(set(identifiants)))

    def test_rg21_le_tirage_rend_exactement_le_nombre_demande(self):
        self.remplir_banque(par_type=5)
        tirage = Question.selectionner(TypeEvaluation.QUALIFICATION, 7)
        self.assertEqual(len(tirage), 7)

    def test_rg21_filtre_par_difficulte(self):
        self.remplir_banque(par_type=3, difficulte=2)
        self.remplir_banque(par_type=3, difficulte=5)
        tirage = Question.selectionner(
            TypeEvaluation.QUALIFICATION, 5, difficulte=5,
        )
        self.assertTrue(all(question.difficulte == 5 for question in tirage))

    def test_rg21_une_evaluation_ne_peut_pas_contenir_deux_fois_la_meme_question(self):
        question = self.creer_question()
        debut, fin = self.creneau()
        evaluation = Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION, dateHeureDebut=debut, dateHeureFin=fin,
            concepteur=self.evaluateur,
        )
        evaluation.ajouterQuestions([question, question])
        self.assertEqual(evaluation.questions.count(), 1)
        self.assertEqual(evaluation.nombreQuestions, 1)


# =============================================================================
# RG4 — l'évaluation d'essai comporte trois parties
# =============================================================================

class TestTroisPartiesEssai(BaseEvaluations):
    """RG4."""

    def test_rg4_une_evaluation_dessai_couvre_les_trois_parties(self):
        self.remplir_banque(par_type=4)
        tirage = Question.selectionner(TypeEvaluation.ESSAI, 9)

        self.assertEqual(len(tirage), 9)
        types_tires = {question.type for question in tirage}
        self.assertSetEqual(types_tires, set(TypeQuestion.values))

    def test_rg4_repartition_equilibree(self):
        self.remplir_banque(par_type=4)
        tirage = Question.selectionner(TypeEvaluation.ESSAI, 6)
        comptes = {t: 0 for t in TypeQuestion.values}
        for question in tirage:
            comptes[question.type] += 1
        self.assertEqual(sorted(comptes.values()), [2, 2, 2])

    def test_rg4_moins_de_trois_questions_est_refuse(self):
        self.remplir_banque(par_type=4)
        with self.assertRaises(ValidationError):
            Question.selectionner(TypeEvaluation.ESSAI, 2)

    def test_rg4_une_partie_vide_empeche_le_tirage(self):
        # Deux parties seulement sont alimentées.
        for typeQuestion in (TypeQuestion.GENERALITES, TypeQuestion.TECHNIQUE):
            for numero in range(5):
                self.creer_question(type=typeQuestion, enonce=f'{typeQuestion}{numero}')

        with self.assertRaises(BanqueInsuffisante):
            Question.selectionner(TypeEvaluation.ESSAI, 6)

    def test_rg4_via_api(self):
        self.remplir_banque(par_type=4)
        debut, fin = self.creneau(dans_heures=1)
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('evaluation-generer'),
            {
                'type': TypeEvaluation.ESSAI, 'nombreQuestions': 6,
                'dateHeureDebut': debut.isoformat(), 'dateHeureFin': fin.isoformat(),
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        repartition = reponse.data['repartitionParType']
        self.assertEqual(sorted(repartition.values()), [2, 2, 2])

    def test_rg4_api_refuse_moins_de_trois_questions(self):
        self.remplir_banque(par_type=4)
        debut, fin = self.creneau(dans_heures=1)
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('evaluation-generer'),
            {
                'type': TypeEvaluation.ESSAI, 'nombreQuestions': 2,
                'dateHeureDebut': debut.isoformat(), 'dateHeureFin': fin.isoformat(),
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)


# =============================================================================
# UC13 — cohérence des propositions
# =============================================================================

class TestPropositions(BaseEvaluations):
    """UC13 — au moins deux propositions, dont au moins une correcte."""

    def setUp(self):
        super().setUp()
        self.connecter(self.evaluateur)

    def test_une_seule_proposition_est_refusee(self):
        reponse = self.client.post(
            reverse('question-list'),
            {
                'enonce': 'Incomplète', 'type': TypeQuestion.GENERALITES, 'difficulte': 1,
                'propositions': [{'texte': 'Seule', 'estCorrecte': True}],
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)

    def test_aucune_proposition_correcte_est_refusee(self):
        reponse = self.client.post(
            reverse('question-list'),
            {
                'enonce': 'Sans bonne réponse', 'type': TypeQuestion.GENERALITES,
                'difficulte': 1,
                'propositions': [
                    {'texte': 'A', 'estCorrecte': False},
                    {'texte': 'B', 'estCorrecte': False},
                ],
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)

    def test_creation_valide(self):
        reponse = self.client.post(
            reverse('question-list'),
            {
                'enonce': 'Que signifie ASECNA ?', 'type': TypeQuestion.GENERALITES,
                'difficulte': 1,
                'propositions': [
                    {'texte': 'Agence pour la sécurité de la navigation aérienne',
                     'estCorrecte': True},
                    {'texte': 'Autre réponse', 'estCorrecte': False},
                ],
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(reponse.data['propositions']), 2)
        self.assertEqual(reponse.data['version'], 1)
        self.assertTrue(reponse.data['estCorrigeable'])

    def test_deux_questions_actives_ne_peuvent_pas_avoir_le_meme_enonce(self):
        """
        Garde-fou au-delà de la spécification : sans lui, un tirage respectant
        RG21 ligne à ligne pourrait quand même présenter deux fois le même
        énoncé à l'agent.
        """
        self.creer_question(enonce='Que signifie le sigle ASECNA ?')
        reponse = self.client.post(
            reverse('question-list'),
            {
                'enonce': 'que signifie le sigle asecna ?',   # casse différente
                'type': TypeQuestion.GENERALITES, 'difficulte': 1,
                'propositions': [
                    {'texte': 'A', 'estCorrecte': True},
                    {'texte': 'B', 'estCorrecte': False},
                ],
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('enonce', reponse.data['error']['details'])

    def test_un_enonce_identique_a_une_version_desactivee_est_accepte(self):
        """RG11 — les versions remplacées ne bloquent pas la saisie."""
        ancienne = self.creer_question(enonce='Énoncé recyclé')
        ancienne.active = False
        ancienne.save(update_fields=['active'])

        reponse = self.client.post(
            reverse('question-list'),
            {
                'enonce': 'Énoncé recyclé', 'type': TypeQuestion.GENERALITES,
                'difficulte': 1,
                'propositions': [
                    {'texte': 'A', 'estCorrecte': True},
                    {'texte': 'B', 'estCorrecte': False},
                ],
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)

    def test_les_propositions_sont_supprimees_avec_la_question(self):
        """Composition : la proposition n'existe pas sans sa question."""
        question = self.creer_question()
        self.assertEqual(Proposition.objects.filter(question=question).count(), 2)
        question.delete()
        self.assertEqual(Proposition.objects.filter(question_id=question.pk).count(), 0)

    def test_verifierPropositions(self):
        question = Question.objects.create(
            enonce='Vide', type=TypeQuestion.GENERALITES, concepteur=self.evaluateur,
        )
        with self.assertRaises(ValidationError):
            question.verifierPropositions()

        question.ajouterProposition('A', False)
        question.ajouterProposition('B', False)
        with self.assertRaises(ValidationError):
            question.verifierPropositions()   # aucune correcte

        question.propositions.filter(texte='A').update(estCorrecte=True)
        question.verifierPropositions()       # ne doit plus lever


# =============================================================================
# UC14 — opérations de l'évaluation (RG18, RG23)
# =============================================================================

class TestOperationsEvaluation(BaseEvaluations):
    """RG18 et RG23, portées par le diagramme de classes."""

    def test_rg23_estOuverte_selon_le_creneau(self):
        maintenant = timezone.now()

        ouverte = Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION, concepteur=self.evaluateur,
            dateHeureDebut=maintenant - datetime.timedelta(hours=1),
            dateHeureFin=maintenant + datetime.timedelta(hours=1),
        )
        self.assertTrue(ouverte.estOuverte())

        aVenir = Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION, concepteur=self.evaluateur,
            dateHeureDebut=maintenant + datetime.timedelta(hours=1),
            dateHeureFin=maintenant + datetime.timedelta(hours=2),
        )
        self.assertFalse(aVenir.estOuverte())
        self.assertTrue(aVenir.estAVenir)

        close = Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION, concepteur=self.evaluateur,
            dateHeureDebut=maintenant - datetime.timedelta(hours=3),
            dateHeureFin=maintenant - datetime.timedelta(hours=1),
        )
        self.assertFalse(close.estOuverte())
        self.assertTrue(close.estClose)

    def test_une_fin_anterieure_au_debut_est_refusee(self):
        maintenant = timezone.now()
        evaluation = Evaluation(
            type=TypeEvaluation.QUALIFICATION, concepteur=self.evaluateur,
            dateHeureDebut=maintenant,
            dateHeureFin=maintenant - datetime.timedelta(hours=1),
        )
        with self.assertRaises(ValidationError):
            evaluation.full_clean()

    def test_rg18_aDejaCompose(self):
        debut, fin = self.creneau(dans_heures=-1)
        evaluation = Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION, concepteur=self.evaluateur,
            dateHeureDebut=debut, dateHeureFin=fin,
        )
        self.assertFalse(evaluation.aDejaCompose(self.agent))

        Copie.objects.create(evaluation=evaluation, agent=self.agent)
        self.assertTrue(evaluation.aDejaCompose(self.agent))
        self.assertFalse(evaluation.aDejaCompose(self.autreAgent))

    def test_ajouterQuestions_met_a_jour_le_nombre(self):
        questions = self.remplir_banque(par_type=2)
        debut, fin = self.creneau()
        evaluation = Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION, concepteur=self.evaluateur,
            dateHeureDebut=debut, dateHeureFin=fin,
        )
        evaluation.ajouterQuestions(questions[:4])
        self.assertEqual(evaluation.nombreQuestions, 4)
        self.assertEqual(evaluation.getQuestions().count(), 4)

    def test_endpoint_ouverte(self):
        debut, fin = self.creneau(dans_heures=-1)
        evaluation = Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION, concepteur=self.evaluateur,
            dateHeureDebut=debut, dateHeureFin=fin,
        )
        self.connecter(self.agent)
        reponse = self.client.get(reverse('evaluation-ouverte', args=[evaluation.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertTrue(reponse.data['ouverte'])
        self.assertFalse(reponse.data['dejaCompose'])


# =============================================================================
# ENF2 — contrôle d'accès
# =============================================================================

class TestAccesEvaluations(BaseEvaluations):
    """ENF2."""

    def test_un_agent_ne_peut_pas_consulter_la_banque_de_questions(self):
        self.connecter(self.agent)
        reponse = self.client.get(reverse('question-list'))
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_un_agent_ne_peut_pas_generer_devaluation(self):
        self.remplir_banque(par_type=4)
        debut, fin = self.creneau(dans_heures=1)
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('evaluation-generer'),
            {
                'type': TypeEvaluation.QUALIFICATION, 'nombreQuestions': 3,
                'dateHeureDebut': debut.isoformat(), 'dateHeureFin': fin.isoformat(),
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_un_agent_peut_lister_les_evaluations(self):
        self.connecter(self.agent)
        reponse = self.client.get(reverse('evaluation-list'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

    def test_sans_session_tout_est_refuse(self):
        for nom in ('question-list', 'evaluation-list', 'copie-list'):
            with self.subTest(route=nom):
                self.assertIn(
                    self.client.get(reverse(nom)).status_code,
                    (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
                )

    def test_statistiques_de_la_banque(self):
        self.remplir_banque(par_type=3)
        self.connecter(self.evaluateur)
        reponse = self.client.get(reverse('question-statistiques'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(reponse.data['totalActives'], 9)
        self.assertEqual(reponse.data['parType']['generalites']['total'], 3)


# =============================================================================
# RG23 — le créneau réglé par l'évaluateur est la durée de l'épreuve
# =============================================================================

class TestCreneauReglableParLEvaluateur(BaseEvaluations):
    """
    L'évaluateur fixe l'ouverture et la fermeture au moment du tirage.

    Ces deux heures ne décorent pas la fiche : l'écran de composition
    décompte jusqu'à la fermeture et le serveur soumet d'office les copies
    qui la dépassent. `dureeMinutes` ne fait que les résumer — il valait
    soixante quoi qu'il arrive, et personne ne le lisait.
    """

    def generer(self, duree_heures=2, **extra):
        self.remplir_banque(par_type=4)
        debut, fin = self.creneau(dans_heures=1, duree_heures=duree_heures)
        self.connecter(self.evaluateur)
        corps = {
            'type': TypeEvaluation.QUALIFICATION, 'nombreQuestions': 3,
            'dateHeureDebut': debut.isoformat(), 'dateHeureFin': fin.isoformat(),
        }
        corps.update(extra)
        reponse = self.client.post(
            reverse('evaluation-generer'), corps, format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        return debut, fin, Evaluation.objects.get(pk=reponse.data['id'])

    def test_les_deux_heures_sont_celles_demandees(self):
        debut, fin, evaluation = self.generer()
        self.assertEqual(evaluation.dateHeureDebut, debut)
        self.assertEqual(evaluation.dateHeureFin, fin)

    def test_la_duree_enregistree_est_celle_du_creneau(self):
        _, _, evaluation = self.generer(duree_heures=2)
        self.assertEqual(evaluation.dureeMinutes, 120)

    def test_un_creneau_plus_long_donne_une_duree_plus_longue(self):
        """Le verrou qui manquait : la valeur n'est plus figée à soixante."""
        _, _, evaluation = self.generer(duree_heures=7)
        self.assertEqual(evaluation.dureeMinutes, 420)

    def test_une_duree_envoyee_par_le_client_est_ignoree(self):
        """Le créneau fait foi ; le client ne peut pas annoncer autre chose."""
        _, _, evaluation = self.generer(duree_heures=3, dureeMinutes=60)
        self.assertEqual(evaluation.dureeMinutes, 180)

    def test_un_creneau_de_quelques_secondes_vaut_une_minute(self):
        """`PositiveIntegerField` n'admet pas zéro ; on plancher à la minute."""
        self.remplir_banque(par_type=4)
        debut = timezone.now() + datetime.timedelta(hours=1)
        fin = debut + datetime.timedelta(seconds=30)
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('evaluation-generer'),
            {
                'type': TypeEvaluation.QUALIFICATION, 'nombreQuestions': 3,
                'dateHeureDebut': debut.isoformat(), 'dateHeureFin': fin.isoformat(),
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            Evaluation.objects.get(pk=reponse.data['id']).dureeMinutes, 1,
        )

    def test_une_fermeture_avant_louverture_est_refusee(self):
        self.remplir_banque(par_type=4)
        debut = timezone.now() + datetime.timedelta(hours=2)
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('evaluation-generer'),
            {
                'type': TypeEvaluation.QUALIFICATION, 'nombreQuestions': 3,
                'dateHeureDebut': debut.isoformat(),
                'dateHeureFin': (debut - datetime.timedelta(hours=1)).isoformat(),
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Evaluation.objects.count(), 0)


# =============================================================================
# Cantonnement à l'unité (31 décembre 2026)
# =============================================================================

class TestCopiesCantonneesALUnite(BaseEvaluations):
    """
    L'évaluateur corrige les copies **de son unité**.

    L'écran « Corrections » montrait toutes les unités : l'évaluateur de QIP y
    voyait dix copies là où son unité en comptait quatre. Même cantonnement
    que « Comptes et dossiers », « Carnets ARCEP » et les écrans de parcours.
    ENF2 : l'administrateur voit tout. RG15 : l'agent ne voit que les siennes.
    """

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.autreUnite = unite_essai('RSI-TEST', 'Unité RSI')
        cls.agentAilleurs = creer_utilisateur(
            'AGT-390', roles=['agent'], unite=cls.autreUnite,
        )
        cls.evaluateurAilleurs = creer_utilisateur(
            'EVA-390', roles=['evaluateur'], unite=cls.autreUnite,
        )
        cls.administrateur = creer_utilisateur(
            'ADM-390', roles=['administrateur'], unite=cls.unite,
        )

    def setUp(self):
        super().setUp()
        debut, fin = self.creneau(dans_heures=-3, duree_heures=1)
        self.evaluation = Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION, concepteur=self.evaluateur,
            dateHeureDebut=debut, dateHeureFin=fin,
        )
        self.copieIci = Copie.objects.create(
            evaluation=self.evaluation, agent=self.agent,
        )
        self.copieAilleurs = Copie.objects.create(
            evaluation=self.evaluation, agent=self.agentAilleurs,
        )

    def lister(self):
        reponse = self.client.get(reverse('copie-list'), {'page_size': 100})
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        donnees = reponse.data
        lignes = donnees['results'] if 'results' in donnees else donnees
        return [ligne['id'] for ligne in lignes]

    def test_chaque_evaluateur_ne_voit_que_son_unite(self):
        self.connecter(self.evaluateur)
        self.assertEqual(self.lister(), [self.copieIci.pk])

        self.client = APIClient()
        self.connecter(self.evaluateurAilleurs)
        self.assertEqual(self.lister(), [self.copieAilleurs.pk])

    def test_enf2_ladministrateur_traverse_les_unites(self):
        self.connecter(self.administrateur)
        self.assertEqual(
            sorted(self.lister()),
            sorted([self.copieIci.pk, self.copieAilleurs.pk]),
        )

    def test_rg15_lagent_ne_voit_que_les_siennes(self):
        self.connecter(self.agent)
        self.assertEqual(self.lister(), [self.copieIci.pk])
