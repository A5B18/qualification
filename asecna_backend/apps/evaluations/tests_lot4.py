"""
Tests du lot 4 — composition, correction automatique et validation.

Règles couvertes : RG5 (seuil de 70/100), RG15 (cloisonnement), RG16 (la note
finale n'est visible qu'après validation), RG18 (une seule composition par
agent), RG23 (créneau d'ouverture et soumission automatique) et ENF4 (une
copie validée n'est plus modifiable).

Les scénarios T16 à T22 de la section 9 sont repris ici. Ce module remplace
`tests_scoring.py`, dont les scénarios de barème sont repris par
`TestCorrectionAutomatique`.
"""

import datetime
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.utils import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from core.test_utils import MOT_DE_PASSE_ESSAI, creer_utilisateur, unite_essai

from .models import (
    AvisCorrection,
    Copie,
    Evaluation,
    Question,
    Reponse,
    StatutCopie,
    TypeEvaluation,
    TypeQuestion,
)


class BaseCopies(TestCase):
    """Une évaluation ouverte de quatre questions, et les rôles concernés."""

    @classmethod
    def setUpTestData(cls):
        cls.unite = unite_essai('QIP', 'Unité QIP')
        cls.agent = creer_utilisateur('AGT-400', roles=['agent'], unite=cls.unite)
        cls.autreAgent = creer_utilisateur('AGT-401', roles=['agent'], unite=cls.unite)
        cls.evaluateur = creer_utilisateur('EVA-400', roles=['evaluateur'], unite=cls.unite)
        cls.responsable = creer_utilisateur('RSP-400', roles=['responsable'], unite=cls.unite)
        cls.chefUnite = creer_utilisateur('CHF-400', roles=['chefUnite'], unite=cls.unite)

    def setUp(self):
        self.client = APIClient()
        self.evaluation = self.creer_evaluation()
        self.questions = self.creer_questions(4)
        self.evaluation.ajouterQuestions(self.questions)

    def connecter(self, utilisateur):
        reponse = self.client.post(
            reverse('connexion'),
            {'identifiant': utilisateur.identifiant, 'motDePasse': MOT_DE_PASSE_ESSAI},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

    def creer_evaluation(self, debut_dans_heures=-1, fin_dans_heures=2):
        maintenant = timezone.now()
        return Evaluation.objects.create(
            type=TypeEvaluation.QUALIFICATION,
            intitule='Évaluation de contrôle',
            dateHeureDebut=maintenant + datetime.timedelta(hours=debut_dans_heures),
            dateHeureFin=maintenant + datetime.timedelta(hours=fin_dans_heures),
            concepteur=self.evaluateur,
        )

    def creer_questions(self, nombre, points=10):
        """Chaque question a une bonne et une mauvaise proposition."""
        questions = []
        for numero in range(nombre):
            question = Question.objects.create(
                enonce=f'Question numéro {numero}', type=TypeQuestion.TECHNIQUE,
                difficulte=1, points=points, concepteur=self.evaluateur,
            )
            question.ajouterProposition(f'Bonne {numero}', True)
            question.ajouterProposition(f'Mauvaise {numero}', False)
            questions.append(question)
        return questions

    @staticmethod
    def bonne(question):
        """Première proposition correcte (une question peut en avoir plusieurs)."""
        return question.propositions.filter(estCorrecte=True).first()

    @staticmethod
    def mauvaise(question):
        return question.propositions.filter(estCorrecte=False).first()

    def composer(self, agent, bonnes=0):
        """Crée une copie et répond juste aux `bonnes` premières questions."""
        copie = Copie.objects.create(evaluation=self.evaluation, agent=agent)
        reponses = {}
        for indice, question in enumerate(self.questions):
            choix = self.bonne(question) if indice < bonnes else self.mauvaise(question)
            reponses[question.pk] = [choix.pk]
        copie.enregistrerReponses(reponses)
        return copie


# =============================================================================
# RG23 — créneau d'ouverture (tests d'acceptation T16, T17)
# =============================================================================

class TestCreneauComposition(BaseCopies):
    """RG23."""

    def test_t16_ouvrir_une_evaluation_avant_lheure_de_debut(self):
        """T16 — accès refusé."""
        aVenir = self.creer_evaluation(debut_dans_heures=1, fin_dans_heures=3)
        aVenir.ajouterQuestions(self.questions)

        self.connecter(self.agent)
        reponse = self.client.get(reverse('composition', args=[aVenir.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(reponse.data['error']['code'], 'hors_horaire')

    def test_rg23_apres_lheure_de_fin_lacces_est_refuse(self):
        close = self.creer_evaluation(debut_dans_heures=-5, fin_dans_heures=-1)
        close.ajouterQuestions(self.questions)

        self.connecter(self.agent)
        reponse = self.client.get(reverse('composition', args=[close.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_rg23_pendant_le_creneau_le_sujet_souvre(self):
        self.connecter(self.agent)
        reponse = self.client.get(reverse('composition', args=[self.evaluation.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(len(reponse.data['questions']), 4)
        self.assertGreater(reponse.data['secondesRestantes'], 0)

    def test_rg23_le_sujet_ne_divulgue_pas_les_bonnes_reponses(self):
        self.connecter(self.agent)
        reponse = self.client.get(reverse('composition', args=[self.evaluation.pk]))
        for question in reponse.data['questions']:
            for proposition in question['propositions']:
                self.assertNotIn('estCorrecte', proposition)

    def test_rg23_sauvegarde_periodique_des_reponses(self):
        self.connecter(self.agent)
        self.client.get(reverse('composition', args=[self.evaluation.pk]))

        reponse = self.client.post(
            reverse('composition', args=[self.evaluation.pk]),
            {'reponses': {str(self.questions[0].pk): [self.bonne(self.questions[0]).pk]}},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(reponse.data['reponsesEnregistrees'], 1)

        # La reprise restitue les réponses déjà enregistrées.
        reprise = self.client.get(reverse('composition', args=[self.evaluation.pk]))
        self.assertEqual(len(reprise.data['reponses']), 1)

    def test_t17_heure_de_fin_atteinte_pendant_la_composition(self):
        """
        T17 — les réponses sont enregistrées et la copie est soumise.

        La soumission automatique a lieu dès qu'on accède au module après
        l'heure de fin, et par la commande `soumettre_copies_expirees`.
        """
        copie = self.composer(self.agent, bonnes=3)
        self.assertEqual(copie.statut, StatutCopie.EN_COURS)

        # L'heure de fin est franchie.
        self.evaluation.dateHeureFin = timezone.now() - datetime.timedelta(minutes=1)
        self.evaluation.save(update_fields=['dateHeureFin'])

        from .views import soumettre_copies_expirees
        self.assertEqual(soumettre_copies_expirees(), 1)

        copie.refresh_from_db()
        self.assertEqual(copie.statut, StatutCopie.CORRIGEE)
        self.assertIsNotNone(copie.dateSoumission)
        # Les réponses déjà saisies sont bien prises en compte : 3 sur 4.
        self.assertEqual(copie.noteProvisoire, Decimal('75.00'))
        self.assertEqual(copie.reponses.count(), 4)

    def test_la_commande_de_soumission_automatique(self):
        from io import StringIO

        from django.core.management import call_command

        self.composer(self.agent, bonnes=4)
        self.evaluation.dateHeureFin = timezone.now() - datetime.timedelta(minutes=1)
        self.evaluation.save(update_fields=['dateHeureFin'])

        sortie = StringIO()
        call_command('soumettre_copies_expirees', stdout=sortie)
        self.assertIn('1 copie', sortie.getvalue())


# =============================================================================
# RG18 — une seule composition par agent (test d'acceptation T18)
# =============================================================================

class TestCompositionUnique(BaseCopies):
    """RG18."""

    def test_t18_recomposer_une_evaluation_deja_soumise(self):
        """T18 — refus."""
        copie = self.composer(self.agent, bonnes=2)
        copie.soumettre()

        self.connecter(self.agent)
        reponse = self.client.get(reverse('composition', args=[self.evaluation.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(reponse.data['error']['code'], 'deja_composee')

    def test_rg18_la_contrainte_dunicite_est_inconditionnelle(self):
        """
        C'était le défaut relevé par l'audit : l'unicité ne portait que sur
        les copies en cours, ce qui autorisait une seconde composition.
        """
        Copie.objects.create(evaluation=self.evaluation, agent=self.agent)
        with self.assertRaises(IntegrityError):
            Copie.objects.create(evaluation=self.evaluation, agent=self.agent)

    def test_rg18_aDejaCompose(self):
        self.assertFalse(self.evaluation.aDejaCompose(self.agent))
        self.composer(self.agent)
        self.assertTrue(self.evaluation.aDejaCompose(self.agent))

    def test_rg18_un_autre_agent_peut_composer(self):
        self.composer(self.agent).soumettre()
        self.connecter(self.autreAgent)
        reponse = self.client.get(reverse('composition', args=[self.evaluation.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)


# =============================================================================
# Correction automatique et barème
# =============================================================================

class TestCorrectionAutomatique(BaseCopies):
    """
    `corrigerAutomatiquement()` produit la note provisoire.

    Le barème est celui de l'évaluation entière : une question laissée sans
    réponse compte pour zéro. Ces scénarios reprennent ceux de l'ancien
    module `tests_scoring.py`.
    """

    def test_toutes_les_reponses_justes_donnent_100(self):
        copie = self.composer(self.agent, bonnes=4)
        self.assertEqual(copie.corrigerAutomatiquement(), Decimal('100.00'))

    def test_une_bonne_reponse_sur_quatre_donne_25(self):
        copie = self.composer(self.agent, bonnes=1)
        self.assertEqual(copie.corrigerAutomatiquement(), Decimal('25.00'))

    def test_aucune_reponse_donne_zero(self):
        copie = Copie.objects.create(evaluation=self.evaluation, agent=self.agent)
        self.assertEqual(copie.corrigerAutomatiquement(), Decimal('0.00'))

    def test_les_questions_non_repondues_comptent_pour_zero(self):
        """
        L'agent ne répond qu'à une question sur quatre, et la réussit :
        le barème reste celui de l'évaluation, soit 25/100 et non 100/100.
        """
        copie = Copie.objects.create(evaluation=self.evaluation, agent=self.agent)
        copie.enregistrerReponses(
            {self.questions[0].pk: [self.bonne(self.questions[0]).pk]},
        )
        self.assertEqual(copie.reponses.count(), 1)
        self.assertEqual(copie.corrigerAutomatiquement(), Decimal('25.00'))

    def test_une_reponse_partielle_est_fausse(self):
        """
        La réponse est juste seulement si les propositions cochées sont
        exactement les propositions correctes.
        """
        question = self.questions[0]
        question.ajouterProposition('Deuxième bonne', True)

        copie = Copie.objects.create(evaluation=self.evaluation, agent=self.agent)
        copie.enregistrerReponses({question.pk: [self.bonne(question).pk]})
        reponse = copie.reponses.get(question=question)
        self.assertFalse(reponse.estCorrecte)

    def test_la_soumission_declenche_la_correction(self):
        copie = self.composer(self.agent, bonnes=4)
        copie.soumettre()
        self.assertEqual(copie.statut, StatutCopie.CORRIGEE)
        self.assertEqual(copie.noteProvisoire, Decimal('100.00'))


# =============================================================================
# RG16 — la note finale n'est visible qu'après validation (T19)
# =============================================================================

class TestVisibiliteDeLaNote(BaseCopies):
    """RG16."""

    def setUp(self):
        super().setUp()
        self.copie = self.composer(self.agent, bonnes=3)
        self.copie.soumettre()      # → corrigée, note provisoire 75

    def test_t19_consulter_sa_note_avant_la_validation(self):
        """T19 — la note finale n'est pas visible."""
        self.connecter(self.agent)
        reponse = self.client.get(reverse('copie-detail', args=[self.copie.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertIsNone(reponse.data['note'])
        self.assertIsNone(reponse.data['reussi'])
        # La note provisoire n'est jamais exposée à l'agent.
        self.assertNotIn('noteProvisoire', reponse.data)

    def test_rg16_apres_validation_la_note_est_visible(self):
        self.copie.valider(note=Decimal('75'), evaluateur=self.evaluateur)

        self.connecter(self.agent)
        reponse = self.client.get(reverse('copie-detail', args=[self.copie.pk]))
        self.assertEqual(Decimal(reponse.data['note']), Decimal('75.00'))
        self.assertTrue(reponse.data['reussi'])

    def test_rg16_levaluateur_voit_la_note_provisoire(self):
        self.connecter(self.evaluateur)
        reponse = self.client.get(reverse('copie-detail', args=[self.copie.pk]))
        self.assertEqual(Decimal(reponse.data['noteProvisoire']), Decimal('75.00'))

    def test_rg16_le_detail_dune_copie_est_refuse_a_lagent(self):
        self.connecter(self.agent)
        reponse = self.client.get(reverse('copie-details', args=[self.copie.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_uc18_mes_notes_ne_liste_que_les_copies_validees(self):
        self.connecter(self.agent)
        avant = self.client.get(reverse('copie-mes-notes'))
        self.assertEqual(avant.data['count'], 0)

        self.copie.valider(evaluateur=self.evaluateur)
        apres = self.client.get(reverse('copie-mes-notes'))
        self.assertEqual(apres.data['count'], 1)


# =============================================================================
# RG5 — réussite à 70/100 (test d'acceptation T20)
# =============================================================================

class TestSeuilDeReussite(BaseCopies):
    """RG5."""

    def valider_avec(self, note):
        copie = self.composer(self.agent, bonnes=2)
        copie.soumettre()
        copie.valider(note=Decimal(note), evaluateur=self.evaluateur)
        return copie

    def test_t20_une_note_de_70_est_reussie(self):
        self.assertTrue(self.valider_avec('70').reussi)

    def test_t20_une_note_de_69_5_nest_pas_reussie(self):
        self.assertFalse(self.valider_avec('69.5').reussi)

    def test_rg5_le_seuil_vient_de_la_constante_unique(self):
        from core.constantes import SEUIL_REUSSITE

        self.assertEqual(SEUIL_REUSSITE, Decimal('70'))

    def test_la_validation_sans_note_confirme_la_note_provisoire(self):
        copie = self.composer(self.agent, bonnes=3)
        copie.soumettre()
        self.assertEqual(copie.noteProvisoire, Decimal('75.00'))

        copie.valider(evaluateur=self.evaluateur)
        self.assertEqual(copie.noteFinale, Decimal('75.00'))
        self.assertTrue(copie.reussi)

    def test_uc16_validation_via_api(self):
        copie = self.composer(self.agent, bonnes=3)
        copie.soumettre()

        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('copie-valider', args=[copie.pk]), {'note': '80'}, format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(reponse.data['statut'], StatutCopie.VALIDEE)
        self.assertTrue(reponse.data['reussi'])


# =============================================================================
# ENF4 — une copie validée n'est plus modifiable (test d'acceptation T21)
# =============================================================================

class TestIntegriteCopie(BaseCopies):
    """ENF4."""

    def setUp(self):
        super().setUp()
        self.copie = self.composer(self.agent, bonnes=4)
        self.copie.soumettre()
        self.copie.valider(evaluateur=self.evaluateur)

    def test_t21_modifier_une_copie_validee(self):
        """T21 — refus."""
        with self.assertRaises(ValidationError):
            self.copie.enregistrerReponses({self.questions[0].pk: []})

    def test_enf4_une_copie_validee_ne_se_recorrige_pas(self):
        with self.assertRaises(ValidationError):
            self.copie.corrigerAutomatiquement()

    def test_enf4_une_copie_validee_ne_se_revalide_pas(self):
        with self.assertRaises(ValidationError):
            self.copie.valider(note=Decimal('100'), evaluateur=self.evaluateur)

    def test_enf4_via_api(self):
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('copie-corriger', args=[self.copie.pk]),
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)

    def test_enf4_une_copie_soumise_ne_se_modifie_plus(self):
        autre = self.composer(self.autreAgent, bonnes=1)
        autre.soumettre()
        with self.assertRaises(ValidationError):
            autre.enregistrerReponses({self.questions[0].pk: []})

    def test_seule_une_copie_corrigee_peut_etre_validee(self):
        enCours = Copie.objects.create(
            evaluation=self.creer_evaluation(), agent=self.agent,
        )
        with self.assertRaises(ValidationError):
            enCours.valider(evaluateur=self.evaluateur)


# =============================================================================
# RG15 — cloisonnement des copies (test d'acceptation T22)
# =============================================================================

class TestCloisonnementCopies(BaseCopies):
    """RG15."""

    def setUp(self):
        super().setUp()
        self.copieAgent = self.composer(self.agent, bonnes=2)
        self.copieAutre = self.composer(self.autreAgent, bonnes=4)

    def test_t22_un_agent_tente_douvrir_la_copie_dun_autre(self):
        """T22 — refus."""
        self.connecter(self.agent)
        reponse = self.client.get(reverse('copie-detail', args=[self.copieAutre.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_404_NOT_FOUND)

    def test_rg15_la_liste_ne_montre_que_ses_propres_copies(self):
        self.connecter(self.agent)
        reponse = self.client.get(reverse('copie-list'))
        resultats = reponse.data['results'] if 'results' in reponse.data else reponse.data
        self.assertEqual(len(resultats), 1)
        self.assertEqual(resultats[0]['agent'], self.agent.pk)

    def test_levaluateur_voit_toutes_les_copies(self):
        self.connecter(self.evaluateur)
        reponse = self.client.get(reverse('copie-list'))
        total = reponse.data['count'] if 'count' in reponse.data else len(reponse.data)
        self.assertEqual(total, 2)

    def test_un_agent_ne_peut_pas_valider_une_correction(self):
        self.copieAgent.soumettre()
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('copie-valider', args=[self.copieAgent.pk]), {}, format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)


# =============================================================================
# UC17 — Avis sur une correction (DS11)
# =============================================================================

class TestAvisCorrection(BaseCopies):
    """UC17."""

    def setUp(self):
        super().setUp()
        self.copie = self.composer(self.agent, bonnes=3)
        self.copie.soumettre()
        self.copie.valider(evaluateur=self.evaluateur)

    def test_un_approbateur_peut_donner_un_avis(self):
        self.connecter(self.responsable)
        reponse = self.client.post(
            reverse('copie-avis', args=[self.copie.pk]),
            {'commentaire': 'Correction conforme au barème.'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        self.assertEqual(AvisCorrection.objects.filter(copie=self.copie).count(), 1)

    def test_le_chef_dunite_est_aussi_approbateur(self):
        """Section 3 — chef d'unité et responsable héritent d'« Approbateur »."""
        self.connecter(self.chefUnite)
        reponse = self.client.post(
            reverse('copie-avis', args=[self.copie.pk]),
            {'commentaire': "Avis du chef d'unité."},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)

    def test_un_agent_ne_peut_pas_donner_davis(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('copie-avis', args=[self.copie.pk]),
            {'commentaire': 'Je conteste.'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_lavis_ne_change_ni_la_note_ni_le_statut(self):
        """Figure D6 — aucune transition ne part de l'état « Validée »."""
        AvisCorrection.objects.create(
            copie=self.copie, approbateur=self.responsable, commentaire='Remarque.',
        )
        self.copie.refresh_from_db()
        self.assertEqual(self.copie.statut, StatutCopie.VALIDEE)
        self.assertEqual(self.copie.noteFinale, Decimal('75.00'))

    def test_lagent_peut_lire_les_avis_sur_sa_copie(self):
        AvisCorrection.objects.create(
            copie=self.copie, approbateur=self.responsable, commentaire='Remarque.',
        )
        self.connecter(self.agent)
        reponse = self.client.get(reverse('copie-avis', args=[self.copie.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(len(reponse.data), 1)


# =============================================================================
# Composition — parcours complet (DS09)
# =============================================================================

class TestParcoursComplet(BaseCopies):
    """Déroulement de bout en bout : ouvrir, répondre, soumettre, valider."""

    def test_de_louverture_a_la_note(self):
        # 1. L'agent ouvre le sujet.
        self.connecter(self.agent)
        sujet = self.client.get(reverse('composition', args=[self.evaluation.pk]))
        self.assertEqual(sujet.status_code, status.HTTP_200_OK)

        # 2. Il répond, avec sauvegarde périodique.
        reponses = {
            str(question.pk): [self.bonne(question).pk]
            for question in self.questions
        }
        self.client.post(
            reverse('composition', args=[self.evaluation.pk]),
            {'reponses': reponses}, format='json',
        )

        # 3. Il soumet : la correction automatique suit.
        soumission = self.client.put(
            reverse('composition', args=[self.evaluation.pk]),
            {'reponses': reponses}, format='json',
        )
        self.assertEqual(soumission.status_code, status.HTTP_200_OK)
        copie = Copie.objects.get(evaluation=self.evaluation, agent=self.agent)
        self.assertEqual(copie.statut, StatutCopie.CORRIGEE)
        self.assertEqual(copie.noteProvisoire, Decimal('100.00'))

        # 4. L'agent ne voit pas encore de note (RG16).
        liste = self.client.get(reverse('copie-mes-notes'))
        self.assertEqual(liste.data['count'], 0)

        # 5. L'évaluateur vérifie puis valide (DS10).
        self.client.post(reverse('deconnexion'))
        self.connecter(self.evaluateur)
        details = self.client.get(reverse('copie-details', args=[copie.pk]))
        self.assertEqual(len(details.data['reponses']), 4)
        self.client.post(reverse('copie-valider', args=[copie.pk]), {}, format='json')

        # 6. L'agent voit enfin sa note.
        self.client.post(reverse('deconnexion'))
        self.connecter(self.agent)
        notes = self.client.get(reverse('copie-mes-notes'))
        self.assertEqual(notes.data['count'], 1)
        self.assertEqual(Decimal(notes.data['results'][0]['note']), Decimal('100.00'))
        self.assertTrue(notes.data['results'][0]['reussi'])


# =============================================================================
# UC18 — téléchargement de la copie corrigée
# =============================================================================

class TestTelechargementCopieCorrigee(BaseCopies):
    """
    UC18 — la copie corrigée est éditée en PDF, pour impression et signature
    (EF27).

    Même règle que RG17 pour les documents : seule une copie dont la
    correction est **validée** est téléchargeable. Avant cela la note n'est
    pas définitive (RG16), elle ne doit donc pas quitter l'application.
    """

    def composer_et_soumettre(self, agent, bonnes=4):
        copie = self.composer(agent, bonnes=bonnes)
        copie.soumettre()
        copie.refresh_from_db()
        return copie

    def test_une_copie_corrigee_non_validee_nest_pas_telechargeable(self):
        """RG16 — la note n'est pas encore définitive."""
        copie = self.composer_et_soumettre(self.agent)
        self.assertEqual(copie.statut, StatutCopie.CORRIGEE)

        self.connecter(self.agent)
        reponse = self.client.get(reverse('copie-telecharger', args=[copie.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(reponse.data['error']['code'], 'copie_non_validee')

    def test_une_copie_en_cours_de_composition_nest_pas_telechargeable(self):
        copie = self.composer(self.agent, bonnes=2)
        self.assertEqual(copie.statut, StatutCopie.EN_COURS)

        self.connecter(self.agent)
        reponse = self.client.get(reverse('copie-telecharger', args=[copie.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_uc18_une_copie_validee_est_telechargeable_par_son_agent(self):
        copie = self.composer_et_soumettre(self.agent)
        copie.valider(evaluateur=self.evaluateur)

        self.connecter(self.agent)
        reponse = self.client.get(reverse('copie-telecharger', args=[copie.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(reponse['Content-Type'], 'application/pdf')
        self.assertIn('attachment', reponse['Content-Disposition'])
        self.assertIn('copieCorrigee', reponse['Content-Disposition'])
        # Un PDF réellement engendré, et non une coquille vide.
        contenu = b''.join(reponse.streaming_content)
        self.assertTrue(contenu.startswith(b'%PDF'))
        self.assertGreater(len(contenu), 1000)

    def test_levaluateur_telecharge_une_copie_validee(self):
        copie = self.composer_et_soumettre(self.agent)
        copie.valider(evaluateur=self.evaluateur)

        self.connecter(self.evaluateur)
        reponse = self.client.get(reverse('copie-telecharger', args=[copie.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

    def test_rg15_un_agent_ne_telecharge_pas_la_copie_dun_autre(self):
        copie = self.composer_et_soumettre(self.agent)
        copie.valider(evaluateur=self.evaluateur)

        self.connecter(self.autreAgent)
        reponse = self.client.get(reverse('copie-telecharger', args=[copie.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_404_NOT_FOUND)

    def test_sans_session_le_telechargement_est_refuse(self):
        copie = self.composer_et_soumettre(self.agent)
        copie.valider(evaluateur=self.evaluateur)

        reponse = self.client.get(reverse('copie-telecharger', args=[copie.pk]))
        self.assertIn(
            reponse.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

    def test_le_serialiseur_annonce_si_la_copie_est_telechargeable(self):
        corrigee = self.composer_et_soumettre(self.agent)
        validee = self.composer_et_soumettre(self.autreAgent)
        validee.valider(evaluateur=self.evaluateur)

        self.connecter(self.evaluateur)
        liste = self.client.get(reverse('copie-list'))
        resultats = liste.data['results'] if 'results' in liste.data else liste.data
        etat = {c['id']: c['telechargeable'] for c in resultats}
        self.assertFalse(etat[corrigee.pk])
        self.assertTrue(etat[validee.pk])

    def test_le_pdf_porte_la_note_definitive_et_le_detail_des_reponses(self):
        """
        Le PDF est engendré à partir de `getDetails()` : l'aperçu de l'écran
        de correction et le document imprimé montrent la même chose.
        """
        from .canevas import contenu_copie

        copie = self.composer_et_soumettre(self.agent, bonnes=3)
        copie.valider(note=Decimal('85'), evaluateur=self.evaluateur)

        contenu = contenu_copie(copie)
        self.assertEqual(contenu['noteFinale'], Decimal('85.00'))
        self.assertEqual(len(contenu['reponses']), 4)
        self.assertEqual(
            [r['correcte'] for r in contenu['reponses']],
            [True, True, True, False],
        )
        self.assertEqual(
            contenu['correcteur']['matricule'], self.evaluateur.matricule,
        )

    def test_les_avis_de_correction_figurent_sur_la_copie_editee(self):
        """UC17 — l'avis porté sur la correction suit la copie imprimée."""
        from .canevas import contenu_copie

        copie = self.composer_et_soumettre(self.agent)
        copie.valider(evaluateur=self.evaluateur)
        AvisCorrection.objects.create(
            copie=copie, approbateur=self.responsable,
            commentaire='Correction conforme au barème.',
        )

        contenu = contenu_copie(copie)
        self.assertEqual(len(contenu['avis']), 1)
        self.assertEqual(
            contenu['avis'][0]['commentaire'], 'Correction conforme au barème.',
        )
