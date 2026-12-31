"""
Tests du lot 2 — module « parcours ».

Règles couvertes : RG1, RG2, RG3, RG5 (mentorat), RG7, RG8, RG14, RG15, RG19,
RG20 et RG24.

Les scénarios T6 à T12 de la section 9 (tests d'acceptation) sont repris ici
sous forme automatisée. Les règles sont vérifiées au niveau du modèle **et** au
niveau de l'API, comme le demande le dossier.
"""

import datetime
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from core.test_utils import MOT_DE_PASSE_ESSAI, creer_utilisateur, unite_essai
from core.validators import ajouter_annees, ajouter_mois

from .models import (
    EtatPeriodeEssai,
    Formation,
    Mentorat,
    PeriodeEssai,
    PieceDossier,
    Qualification,
    TypeFormation,
    TypePieceDossier,
)
from .services import EtapeParcours, etape_parcours


class BaseParcours(TestCase):
    """Jeu d'essai : une unité, un agent, un mentor, et les rôles d'encadrement."""

    @classmethod
    def setUpTestData(cls):
        cls.unite = unite_essai('QIP', 'Unité QIP')
        cls.agent = creer_utilisateur('AGT-200', roles=['agent'], unite=cls.unite)
        cls.autreAgent = creer_utilisateur('AGT-201', roles=['agent'], unite=cls.unite)
        cls.mentor = creer_utilisateur('MEN-200', roles=['mentor'], unite=cls.unite)
        cls.autreMentor = creer_utilisateur('MEN-201', roles=['mentor'], unite=cls.unite)
        cls.chefUnite = creer_utilisateur('CHF-200', roles=['chefUnite'], unite=cls.unite)
        cls.evaluateur = creer_utilisateur('EVA-200', roles=['evaluateur'], unite=cls.unite)
        cls.instructeur = creer_utilisateur('INS-200', roles=['instructeur'], unite=cls.unite)

    def setUp(self):
        self.client = APIClient()

    def connecter(self, utilisateur):
        reponse = self.client.post(
            reverse('connexion'),
            {'identifiant': utilisateur.identifiant, 'motDePasse': MOT_DE_PASSE_ESSAI},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

    @staticmethod
    def creer_periode(agent, dateDebut=None, **champs):
        return PeriodeEssai.objects.create(
            agent=agent,
            dateDebut=dateDebut or datetime.date(2026, 6, 1),
            **champs,
        )

    @classmethod
    def rendre_essai_concluant(cls, agent):
        """Pré-requis de RG8 : une période d'essai concluante."""
        periode = PeriodeEssai.objects.filter(agent=agent).first()
        if periode is None:
            periode = cls.creer_periode(agent)
        periode.enregistrerResultat(note=Decimal('85'))
        return periode


# =============================================================================
# RG1 — la période d'essai dure 3 mois (test d'acceptation T6)
# =============================================================================

class TestDureePeriodeEssai(BaseParcours):
    """RG1."""

    def test_t6_periode_creee_le_1er_juin_finit_le_1er_septembre(self):
        periode = self.creer_periode(self.agent, datetime.date(2026, 6, 1))
        self.assertEqual(periode.dateFin, datetime.date(2026, 9, 1))

    def test_rg1_la_date_de_fin_nest_jamais_saisie(self):
        """Une date de fin fournie est écrasée par le calcul."""
        periode = PeriodeEssai.objects.create(
            agent=self.agent,
            dateDebut=datetime.date(2026, 6, 1),
            dateFin=datetime.date(2030, 1, 1),
        )
        self.assertEqual(periode.dateFin, datetime.date(2026, 9, 1))

    def test_rg1_fin_de_mois(self):
        """Le 30 novembre + 3 mois tombe au 28 ou 29 février."""
        periode = self.creer_periode(self.agent, datetime.date(2026, 11, 30))
        self.assertEqual(periode.dateFin, datetime.date(2027, 2, 28))

    def test_rg1_via_api(self):
        self.connecter(self.chefUnite)
        reponse = self.client.post(
            reverse('periode-essai-list'),
            {'agent': self.agent.pk, 'dateDebut': '2026-06-01'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        self.assertEqual(reponse.data['dateFin'], '2026-09-01')


# =============================================================================
# RG2 — renouvelable une seule fois (tests d'acceptation T7, T8)
# =============================================================================

class TestRenouvellementPeriodeEssai(BaseParcours):
    """RG2."""

    def setUp(self):
        super().setUp()
        self.periode = self.creer_periode(self.agent, datetime.date(2026, 6, 1))

    def test_t7_renouveler_une_periode_non_concluante_repousse_de_3_mois(self):
        self.periode.enregistrerResultat(note=Decimal('55'))
        self.assertFalse(self.periode.concluante)

        self.periode.renouveler()
        self.assertEqual(self.periode.nombreRenouvellements, 1)
        self.assertEqual(self.periode.dateFin, datetime.date(2026, 12, 1))
        # Le renouvellement remet la période en cours.
        self.assertEqual(self.periode.etat, EtatPeriodeEssai.EN_COURS)

    def test_t8_un_deuxieme_renouvellement_est_refuse(self):
        self.periode.enregistrerResultat(note=Decimal('55'))
        self.periode.renouveler()
        self.periode.enregistrerResultat(note=Decimal('60'))

        with self.assertRaises(ValidationError):
            self.periode.renouveler()

    def test_rg2_une_periode_concluante_ne_se_renouvelle_pas(self):
        self.periode.enregistrerResultat(note=Decimal('85'))
        self.assertTrue(self.periode.concluante)
        with self.assertRaises(ValidationError):
            self.periode.renouveler()

    def test_rg2_propriete_renouvelable(self):
        self.assertTrue(self.periode.renouvelable)
        self.periode.renouveler()
        self.assertFalse(self.periode.renouvelable)

    def test_t7_t8_via_api(self):
        self.connecter(self.chefUnite)
        url = reverse('periode-essai-renouveler', args=[self.periode.pk])

        premier = self.client.post(url)
        self.assertEqual(premier.status_code, status.HTTP_200_OK)
        self.assertEqual(premier.data['dateFin'], '2026-12-01')

        second = self.client.post(url)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(second.data['error']['code'], 'renouvellement_refuse')


# =============================================================================
# RG3 — l'évaluation a lieu 2 semaines avant la fin
# =============================================================================

class TestAlerteEvaluationEssai(BaseParcours):
    """RG3."""

    def test_rg3_date_devaluation_a_j_moins_14(self):
        periode = self.creer_periode(self.agent, datetime.date(2026, 6, 1))
        self.assertEqual(periode.dateEvaluationPrevue, datetime.date(2026, 8, 18))

    def test_rg3_alerte_quand_la_fin_approche(self):
        aujourdhui = datetime.date.today()
        # Période qui se termine dans 10 jours : l'évaluation est due.
        periode = self.creer_periode(
            self.agent, ajouter_mois(aujourdhui + datetime.timedelta(days=10), -3),
        )
        self.assertTrue(periode.evaluationAFaire)

        # Période qui se termine dans 60 jours : elle ne l'est pas.
        lointaine = self.creer_periode(
            self.autreAgent, ajouter_mois(aujourdhui + datetime.timedelta(days=60), -3),
        )
        self.assertFalse(lointaine.evaluationAFaire)

    def test_rg3_endpoint_a_evaluer(self):
        aujourdhui = datetime.date.today()
        self.creer_periode(
            self.agent, ajouter_mois(aujourdhui + datetime.timedelta(days=5), -3),
        )
        self.connecter(self.chefUnite)
        reponse = self.client.get(reverse('periode-essai-a-evaluer'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(reponse.data['count'], 1)


# =============================================================================
# RG7 — rupture du contrat pendant l'essai
# =============================================================================

class TestRuptureContrat(BaseParcours):
    """RG7."""

    def test_rg7_une_periode_rompue_change_detat(self):
        periode = self.creer_periode(self.agent)
        periode.rompre()
        self.assertTrue(periode.contratRompu)
        self.assertEqual(periode.etat, EtatPeriodeEssai.CONTRAT_ROMPU)

    def test_rg7_une_periode_rompue_nest_plus_renouvelable(self):
        periode = self.creer_periode(self.agent)
        periode.rompre()
        self.assertFalse(periode.renouvelable)
        with self.assertRaises(ValidationError):
            periode.renouveler()

    def test_rg7_une_periode_rompue_ne_peut_plus_etre_evaluee(self):
        periode = self.creer_periode(self.agent)
        periode.rompre()
        with self.assertRaises(ValidationError):
            periode.enregistrerResultat(note=Decimal('90'))

    def test_rg7_via_api(self):
        periode = self.creer_periode(self.agent)
        self.connecter(self.chefUnite)
        reponse = self.client.post(reverse('periode-essai-rompre', args=[periode.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertTrue(reponse.data['contratRompu'])
        self.assertFalse(reponse.data['renouvelable'])


# =============================================================================
# RG8 — mentor affecté après un essai concluant (test d'acceptation T9)
# =============================================================================

class TestAffectationMentor(BaseParcours):
    """RG8."""

    def test_t9_affecter_un_mentor_sans_essai_concluant_est_refuse(self):
        mentorat = Mentorat(
            mentore=self.agent, mentor=self.mentor,
            dateDebut=datetime.date.today(), objectifs='Prise de poste',
        )
        with self.assertRaises(ValidationError):
            mentorat.save()

    def test_rg8_affectation_acceptee_apres_un_essai_concluant(self):
        self.rendre_essai_concluant(self.agent)
        mentorat = Mentorat.objects.create(
            mentore=self.agent, mentor=self.mentor,
            dateDebut=datetime.date.today(), objectifs='Prise de poste',
        )
        self.assertIsNotNone(mentorat.pk)

    def test_t9_via_api(self):
        self.connecter(self.chefUnite)
        reponse = self.client.post(
            reverse('mentorat-affecter'),
            {
                'agent': self.agent.pk, 'mentor': self.mentor.pk,
                'dateDebut': str(datetime.date.today()), 'objectifs': 'Prise de poste',
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(reponse.data['error']['code'], 'affectation_refusee')

    def test_rg8_via_api_apres_essai_concluant(self):
        self.rendre_essai_concluant(self.agent)
        self.connecter(self.chefUnite)
        reponse = self.client.post(
            reverse('mentorat-affecter'),
            {
                'agent': self.agent.pk, 'mentor': self.mentor.pk,
                'dateDebut': str(datetime.date.today()), 'objectifs': 'Prise de poste',
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)

    def test_un_agent_ne_peut_pas_etre_son_propre_mentor(self):
        self.rendre_essai_concluant(self.mentor)
        mentorat = Mentorat(
            mentore=self.mentor, mentor=self.mentor,
            dateDebut=datetime.date.today(), objectifs='x',
        )
        with self.assertRaises(ValidationError):
            mentorat.save()


# =============================================================================
# RG19 — un seul mentor à la fois (test d'acceptation T10)
# =============================================================================

class TestMentorUnique(BaseParcours):
    """RG19."""

    def setUp(self):
        super().setUp()
        self.rendre_essai_concluant(self.agent)
        self.mentorat = Mentorat.objects.create(
            mentore=self.agent, mentor=self.mentor,
            dateDebut=datetime.date.today(), objectifs='Prise de poste',
        )

    def test_t10_un_second_mentor_pendant_un_mentorat_en_cours_est_refuse(self):
        second = Mentorat(
            mentore=self.agent, mentor=self.autreMentor,
            dateDebut=datetime.date.today(), objectifs='Autre',
        )
        with self.assertRaises(ValidationError):
            second.save()

    def test_rg19_un_mentorat_a_date_de_fin_future_est_encore_en_cours(self):
        self.mentorat.dateFin = datetime.date.today() + datetime.timedelta(days=30)
        self.mentorat.save()
        self.assertTrue(self.mentorat.enCours)

        second = Mentorat(
            mentore=self.agent, mentor=self.autreMentor,
            dateDebut=datetime.date.today(), objectifs='Autre',
        )
        with self.assertRaises(ValidationError):
            second.save()

    def test_rg19_un_nouveau_mentor_est_possible_apres_la_fin(self):
        # Le mentorat doit avoir commencé avant de pouvoir se clore hier.
        self.mentorat.dateDebut = datetime.date.today() - datetime.timedelta(days=90)
        self.mentorat.dateFin = datetime.date.today() - datetime.timedelta(days=1)
        self.mentorat.save()
        self.assertFalse(self.mentorat.enCours)

        second = Mentorat.objects.create(
            mentore=self.agent, mentor=self.autreMentor,
            dateDebut=datetime.date.today(), objectifs='Autre',
        )
        self.assertIsNotNone(second.pk)

    def test_t10_via_api(self):
        self.connecter(self.chefUnite)
        reponse = self.client.post(
            reverse('mentorat-affecter'),
            {
                'agent': self.agent.pk, 'mentor': self.autreMentor.pk,
                'dateDebut': str(datetime.date.today()), 'objectifs': 'Autre',
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)


# =============================================================================
# RG5 — réussite du mentorat à 70/100
# =============================================================================

class TestEvaluationMentorat(BaseParcours):
    """RG5 appliquée au mentorat (UC9, DS04)."""

    def setUp(self):
        super().setUp()
        self.rendre_essai_concluant(self.agent)
        self.mentorat = Mentorat.objects.create(
            mentore=self.agent, mentor=self.mentor,
            dateDebut=datetime.date.today(), objectifs='Prise de poste',
        )

    def test_rg5_note_de_70_est_reussie(self):
        self.mentorat.enregistrerEvaluation(note=Decimal('70'), appreciation='Correct')
        self.assertTrue(self.mentorat.reussi)

    def test_rg5_note_de_69_5_nest_pas_reussie(self):
        self.mentorat.enregistrerEvaluation(note=Decimal('69.5'))
        self.assertFalse(self.mentorat.reussi)

    def test_levaluation_cloture_le_mentorat(self):
        self.mentorat.enregistrerEvaluation(note=Decimal('80'))
        self.assertIsNotNone(self.mentorat.dateFin)

    def test_uc9_via_api(self):
        self.connecter(self.mentor)
        reponse = self.client.post(
            reverse('mentorat-evaluer', args=[self.mentorat.pk]),
            {'note': '75', 'appreciation': 'Bonne progression'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertTrue(reponse.data['reussi'])

    def test_enf2_un_autre_mentor_ne_peut_pas_evaluer(self):
        """
        Un mentor étranger au mentorat ne peut pas l'évaluer.

        La réponse est 404 et non 403 : le mentorat ne figure pas dans son
        périmètre de lecture (RG15), et l'API ne révèle donc pas son existence.
        """
        self.connecter(self.autreMentor)
        reponse = self.client.post(
            reverse('mentorat-evaluer', args=[self.mentorat.pk]),
            {'note': '90'},
            format='json',
        )
        self.assertIn(
            reponse.status_code,
            (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND),
        )
        self.mentorat.refresh_from_db()
        self.assertIsNone(self.mentorat.note)


# =============================================================================
# RG20 — maintien 2 ans après, alerte 3 mois avant (test d'acceptation T11)
# =============================================================================

class TestEcheanceMaintien(BaseParcours):
    """RG20."""

    def creer_qualification(self, dateObtention):
        formation = Formation.objects.create(
            agent=self.agent, type=TypeFormation.STAGE_QUALIFIANT,
            intitule='Qualification EAMAC',
            dateDebut=dateObtention, dateFin=dateObtention, resultat=True,
        )
        return Qualification.objects.create(
            formation=formation, dateObtention=dateObtention,
        )

    def test_t11_qualification_du_15_mars_2025(self):
        """Échéance au 15 mars 2027, alerte à partir du 15 décembre 2026."""
        qualification = self.creer_qualification(datetime.date(2025, 3, 15))
        self.assertEqual(qualification.dateEcheanceMaintien, datetime.date(2027, 3, 15))
        self.assertEqual(qualification.dateDebutAlerte, datetime.date(2026, 12, 15))

    def test_rg20_lecheance_est_calculee_jamais_saisie(self):
        qualification = self.creer_qualification(datetime.date(2025, 3, 15))
        self.assertEqual(
            qualification.dateEcheanceMaintien,
            ajouter_annees(datetime.date(2025, 3, 15), 2),
        )

    def test_rg20_un_maintien_reussi_repousse_lecheance_de_2_ans(self):
        qualification = self.creer_qualification(datetime.date(2024, 1, 10))
        maintien = datetime.date(2026, 1, 10)
        qualification.enregistrerMaintien(maintien)
        self.assertEqual(qualification.dateEcheanceMaintien, datetime.date(2028, 1, 10))

    def test_rg20_alerte_a_moins_de_3_mois(self):
        aujourdhui = datetime.date.today()
        # Échéance dans 2 mois : en alerte.
        proche = self.creer_qualification(ajouter_annees(ajouter_mois(aujourdhui, 2), -2))
        self.assertTrue(proche.enAlerte)

        # Échéance dans 10 mois : pas encore en alerte.
        formation = Formation.objects.create(
            agent=self.autreAgent, type=TypeFormation.STAGE_QUALIFIANT,
            intitule='Qualification EAMAC', dateDebut=aujourdhui, resultat=True,
        )
        lointaine = Qualification.objects.create(
            formation=formation,
            dateObtention=ajouter_annees(ajouter_mois(aujourdhui, 10), -2),
        )
        self.assertFalse(lointaine.enAlerte)

    def test_rg20_liste_des_echeances_proches(self):
        aujourdhui = datetime.date.today()
        self.creer_qualification(ajouter_annees(ajouter_mois(aujourdhui, 1), -2))
        proches = Qualification.echeancesProches(self.unite)
        self.assertEqual(proches.count(), 1)

    def test_uc12_endpoint_echeances(self):
        aujourdhui = datetime.date.today()
        self.creer_qualification(ajouter_annees(ajouter_mois(aujourdhui, 1), -2))
        self.connecter(self.chefUnite)
        reponse = self.client.get(reverse('qualification-echeances'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(reponse.data['count'], 1)

    def test_rg15_un_agent_ne_voit_que_sa_propre_echeance(self):
        """
        RG15 — l'action `echeances` interroge le service de RG20, pas
        `get_queryset()`. Sans garde explicite, elle renvoyait à n'importe
        quel agent les échéances de son unité entière, y compris celles
        d'agents qui ne sont pas lui.
        """
        aujourdhui = datetime.date.today()
        proche = ajouter_annees(ajouter_mois(aujourdhui, 1), -2)
        self.creer_qualification(proche)  # celle de self.agent
        formation = Formation.objects.create(
            agent=self.autreAgent, type=TypeFormation.STAGE_QUALIFIANT,
            intitule='Qualification EAMAC', dateDebut=proche, dateFin=proche,
            resultat=True,
        )
        sienne = Qualification.objects.create(
            formation=formation, dateObtention=proche,
        )

        self.connecter(self.autreAgent)
        reponse = self.client.get(reverse('qualification-echeances'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [ligne['id'] for ligne in reponse.data['results']], [sienne.pk],
            "un agent ne doit voir que sa propre échéance",
        )

        # Le chef d'unité, lui, suit bien les deux agents de son unité.
        self.client = APIClient()
        self.connecter(self.chefUnite)
        reponse = self.client.get(reverse('qualification-echeances'))
        self.assertEqual(reponse.data['count'], 2)

    def test_listerParUnite_trie_par_echeance(self):
        self.creer_qualification(datetime.date(2025, 6, 1))
        formation = Formation.objects.create(
            agent=self.autreAgent, type=TypeFormation.STAGE_QUALIFIANT,
            intitule='EAMAC', dateDebut=datetime.date(2024, 1, 1), resultat=True,
        )
        Qualification.objects.create(formation=formation, dateObtention=datetime.date(2024, 1, 1))

        echeances = list(Qualification.listerParUnite(self.unite))
        self.assertEqual(
            [q.dateEcheanceMaintien for q in echeances],
            sorted(q.dateEcheanceMaintien for q in echeances),
        )


# =============================================================================
# UC11 — Résultat EAMAC (DS06)
# =============================================================================

class TestResultatEamac(BaseParcours):
    """UC11 : la qualification est créée si l'agent est admis."""

    def setUp(self):
        super().setUp()
        self.formation = Formation.objects.create(
            agent=self.agent, type=TypeFormation.STAGE_QUALIFIANT,
            intitule='Qualification initiale CNS',
            dateDebut=datetime.date(2026, 1, 10), dateFin=datetime.date(2026, 5, 10),
        )

    def test_admis_cree_la_qualification_et_lecheance(self):
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('formation-enregistrer-resultat', args=[self.formation.pk]),
            {'resultat': True, 'dateObtention': '2026-05-10'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(reponse.data['qualification'])
        self.assertEqual(
            reponse.data['qualification']['dateEcheanceMaintien'], '2028-05-10',
        )

    def test_non_admis_ne_cree_pas_de_qualification(self):
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('formation-enregistrer-resultat', args=[self.formation.pk]),
            {'resultat': False},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertIsNone(reponse.data['qualification'])
        self.assertFalse(Qualification.objects.filter(formation=self.formation).exists())

    def test_enf2_un_agent_ne_peut_pas_enregistrer_un_resultat(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('formation-enregistrer-resultat', args=[self.formation.pk]),
            {'resultat': True},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)


# =============================================================================
# RG24 — fichier déposé ≤ 5 Mo (test d'acceptation T12)
# =============================================================================

class TestDepotPieces(BaseParcours):
    """RG24 et UC26."""

    @staticmethod
    def fichier(nom, taille_mo):
        return SimpleUploadedFile(
            nom, b'x' * int(taille_mo * 1024 * 1024), content_type='application/pdf',
        )

    def test_t12_un_fichier_de_6_mo_est_refuse(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('piece-dossier-list'),
            {'typePiece': TypePieceDossier.DIPLOME, 'fichier': self.fichier('gros.pdf', 6)},
            format='multipart',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(reponse.data['error']['code'], 'fichier_refuse')

    def test_rg24_un_fichier_de_1_mo_est_accepte(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('piece-dossier-list'),
            {'typePiece': TypePieceDossier.DIPLOME, 'fichier': self.fichier('ok.pdf', 1)},
            format='multipart',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        self.assertEqual(PieceDossier.objects.filter(agent=self.agent).count(), 1)

    def test_rg15_un_agent_ne_voit_que_ses_propres_pieces(self):
        PieceDossier.objects.create(
            agent=self.autreAgent, typePiece=TypePieceDossier.CV,
            fichier=self.fichier('autre.pdf', 0.1),
        )
        self.connecter(self.agent)
        reponse = self.client.get(reverse('piece-dossier-list'))
        resultats = reponse.data['results'] if 'results' in reponse.data else reponse.data
        self.assertEqual(len(resultats), 0)

    def test_rg15_un_agent_ne_peut_pas_retirer_la_piece_dun_autre(self):
        piece = PieceDossier.objects.create(
            agent=self.autreAgent, typePiece=TypePieceDossier.CV,
            fichier=self.fichier('autre.pdf', 0.1),
        )
        self.connecter(self.agent)
        reponse = self.client.delete(reverse('piece-dossier-detail', args=[piece.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_404_NOT_FOUND)

    # ── Téléchargement contrôlé ────────────────────────────────────

    def test_le_chemin_du_fichier_ne_sort_plus_de_l_api(self):
        """
        Publier le chemin sous `/media/` revenait à donner un lien que rien ne
        garde : en développement Django le sert sans session, en exploitation
        Nginx ne le sert pas du tout.
        """
        self.connecter(self.agent)
        self.client.post(
            reverse('piece-dossier-list'),
            {'typePiece': TypePieceDossier.CV, 'fichier': self.fichier('cv.pdf', 0.1)},
            format='multipart',
        )
        reponse = self.client.get(reverse('piece-dossier-list'))
        resultats = reponse.data['results'] if 'results' in reponse.data else reponse.data
        self.assertEqual(len(resultats), 1)
        self.assertNotIn('fichier', resultats[0])
        self.assertIn('/telecharger/', resultats[0]['urlTelechargement'])

    def test_un_agent_telecharge_sa_propre_piece(self):
        piece = PieceDossier.objects.create(
            agent=self.agent, typePiece=TypePieceDossier.CV,
            fichier=self.fichier('a-moi.pdf', 0.1),
        )
        self.connecter(self.agent)
        reponse = self.client.get(
            reverse('piece-dossier-telecharger', args=[piece.pk]),
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertIn('attachment', reponse['Content-Disposition'])

    def test_rg15_un_agent_ne_telecharge_pas_la_piece_dun_autre(self):
        """Le verrou est celui de `get_queryset()` : la pièce n'existe pas."""
        piece = PieceDossier.objects.create(
            agent=self.autreAgent, typePiece=TypePieceDossier.CV,
            fichier=self.fichier('pas-a-moi.pdf', 0.1),
        )
        self.connecter(self.agent)
        reponse = self.client.get(
            reverse('piece-dossier-telecharger', args=[piece.pk]),
        )
        self.assertEqual(reponse.status_code, status.HTTP_404_NOT_FOUND)

    def test_le_telechargement_exige_une_session(self):
        piece = PieceDossier.objects.create(
            agent=self.agent, typePiece=TypePieceDossier.CV,
            fichier=self.fichier('a-moi.pdf', 0.1),
        )
        reponse = self.client.get(
            reverse('piece-dossier-telecharger', args=[piece.pk]),
        )
        self.assertIn(
            reponse.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )


# =============================================================================
# RG14 — l'étape du parcours se déduit des données
# =============================================================================

class TestEtapeParcours(BaseParcours):
    """RG14."""

    def test_rg14_agent_sans_donnees_est_recrute(self):
        self.assertEqual(etape_parcours(self.agent), EtapeParcours.RECRUTE)

    def test_rg14_agent_en_periode_dessai(self):
        self.creer_periode(self.agent)
        self.assertEqual(etape_parcours(self.agent), EtapeParcours.ESSAI)

    def test_rg14_contrat_rompu(self):
        periode = self.creer_periode(self.agent)
        periode.rompre()
        self.assertEqual(etape_parcours(self.agent), EtapeParcours.CONTRAT_ROMPU)

    def test_rg14_agent_qualifie(self):
        formation = Formation.objects.create(
            agent=self.agent, type=TypeFormation.STAGE_QUALIFIANT,
            intitule='EAMAC', dateDebut=datetime.date.today(), resultat=True,
        )
        Qualification.objects.create(formation=formation, dateObtention=datetime.date.today())
        self.assertEqual(etape_parcours(self.agent), EtapeParcours.QUALIFIE)

    def test_rg14_letape_ne_depend_daucun_role(self):
        """Donner un rôle ne change pas l'étape du parcours."""
        avant = etape_parcours(self.agent)
        self.agent.attribuerRoles(['agent', 'mentor', 'evaluateur'])
        self.assertEqual(etape_parcours(self.agent), avant)

    def test_resume_parcours_via_api(self):
        self.creer_periode(self.agent)
        self.connecter(self.agent)
        reponse = self.client.get(reverse('parcours-resume'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(reponse.data['etape'], EtapeParcours.ESSAI)


# =============================================================================
# RG15 et ENF2 — cloisonnement et contrôle d'accès
# =============================================================================

class TestAccesParcours(BaseParcours):
    """RG15, ENF2."""

    def setUp(self):
        super().setUp()
        self.periodeAgent = self.creer_periode(self.agent)
        self.periodeAutre = self.creer_periode(self.autreAgent)

    def test_rg15_un_agent_ne_voit_que_sa_periode(self):
        self.connecter(self.agent)
        reponse = self.client.get(reverse('periode-essai-list'))
        resultats = reponse.data['results'] if 'results' in reponse.data else reponse.data
        self.assertEqual(len(resultats), 1)
        self.assertEqual(resultats[0]['agent'], self.agent.pk)

    def test_le_chef_dunite_voit_toutes_les_periodes(self):
        self.connecter(self.chefUnite)
        reponse = self.client.get(reverse('periode-essai-list'))
        total = reponse.data['count'] if 'count' in reponse.data else len(reponse.data)
        self.assertEqual(total, 2)

    def test_enf2_un_agent_ne_peut_pas_creer_de_periode(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('periode-essai-list'),
            {'agent': self.agent.pk, 'dateDebut': '2026-06-01'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_enf2_un_agent_ne_peut_pas_creer_de_formation(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('formation-list'),
            {
                'agent': self.agent.pk, 'type': TypeFormation.PREQUALIFICATION,
                'intitule': 'Test', 'dateDebut': '2026-01-01',
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_linstructeur_peut_enregistrer_une_formation(self):
        self.connecter(self.instructeur)
        reponse = self.client.post(
            reverse('formation-list'),
            {
                'agent': self.agent.pk, 'type': TypeFormation.PREQUALIFICATION,
                'intitule': 'Pré-qualification CNS', 'dateDebut': '2026-01-01',
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)

    def test_sans_session_tout_est_refuse(self):
        for nom in ('periode-essai-list', 'mentorat-list', 'formation-list',
                    'qualification-list', 'piece-dossier-list'):
            with self.subTest(route=nom):
                self.assertIn(
                    self.client.get(reverse(nom)).status_code,
                    (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
                )


# =============================================================================
# Cantonnement à l'unité (31 décembre 2026)
# =============================================================================

class TestCantonnementUnite(BaseParcours):
    """
    Section 3 — « le chef d'unité suit les agents de son unité ».

    Les écrans de parcours montraient **toutes** les unités : le chef de
    l'unité QIP voyait douze périodes d'essai là où son unité en comptait
    sept, et pouvait agir sur des agents qui ne sont pas les siens. RG15 reste
    prioritaire pour l'agent, et ENF2 laisse passer l'administrateur.
    """

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.autreUnite = unite_essai('RSI-TEST', 'Unité RSI')
        cls.agentAilleurs = creer_utilisateur(
            'AGT-900', roles=['agent'], unite=cls.autreUnite,
        )
        cls.mentorAilleurs = creer_utilisateur(
            'MEN-900', roles=['mentor'], unite=cls.autreUnite,
        )
        cls.chefAilleurs = creer_utilisateur(
            'CHF-900', roles=['chefUnite'], unite=cls.autreUnite,
        )
        cls.administrateur = creer_utilisateur(
            'ADM-900', roles=['administrateur'], unite=cls.unite,
        )

    def lister(self, nom):
        reponse = self.client.get(reverse(nom), {'page_size': 100})
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        donnees = reponse.data
        return donnees['results'] if 'results' in donnees else donnees

    def connecter_a_neuf(self, utilisateur):
        """Chaque rôle part d'une session vierge."""
        self.client = APIClient()
        self.connecter(utilisateur)

    def test_les_periodes_dessai_suivent_lunite(self):
        self.creer_periode(self.agent)
        self.creer_periode(self.agentAilleurs)

        self.connecter(self.chefUnite)
        self.assertEqual(
            [ligne['agent'] for ligne in self.lister('periode-essai-list')],
            [self.agent.pk],
            "le chef voit une période qui n'est pas de son unité",
        )

        self.connecter_a_neuf(self.chefAilleurs)
        self.assertEqual(
            [ligne['agent'] for ligne in self.lister('periode-essai-list')],
            [self.agentAilleurs.pk],
        )

        # ENF2 — l'administrateur, lui, traverse les unités.
        self.connecter_a_neuf(self.administrateur)
        self.assertEqual(len(self.lister('periode-essai-list')), 2)

    def test_les_formations_suivent_lunite(self):
        for agent in (self.agent, self.agentAilleurs):
            Formation.objects.create(
                agent=agent, type=TypeFormation.PREQUALIFICATION,
                intitule='Pré-qualification CNS',
                dateDebut=datetime.date(2026, 1, 5),
            )

        self.connecter(self.chefUnite)
        self.assertEqual(
            [ligne['agent'] for ligne in self.lister('formation-list')],
            [self.agent.pk],
        )

        self.connecter_a_neuf(self.administrateur)
        self.assertEqual(len(self.lister('formation-list')), 2)

    def test_les_mentorats_suivent_lunite(self):
        self.rendre_essai_concluant(self.agent)
        self.rendre_essai_concluant(self.agentAilleurs)
        Mentorat.objects.create(
            mentore=self.agent, mentor=self.mentor, chefUnite=self.chefUnite,
            dateDebut=datetime.date(2026, 7, 1),
            objectifs="Prise en main des procédures de l'unité.",
        )
        Mentorat.objects.create(
            mentore=self.agentAilleurs, mentor=self.mentorAilleurs,
            chefUnite=self.chefAilleurs, dateDebut=datetime.date(2026, 7, 1),
            objectifs="Prise en main des procédures de l'autre unité.",
        )

        # L'évaluateur est un rôle d'encadrement sans privilège de mentor :
        # c'est lui qui montre le cantonnement sans la règle propre au mentor.
        self.connecter(self.evaluateur)
        self.assertEqual(
            [ligne['mentore'] for ligne in self.lister('mentorat-list')],
            [self.agent.pk],
        )

        self.connecter_a_neuf(self.administrateur)
        self.assertEqual(len(self.lister('mentorat-list')), 2)

    def test_les_pieces_du_dossier_suivent_lunite(self):
        for agent in (self.agent, self.agentAilleurs):
            PieceDossier.objects.create(
                agent=agent, typePiece=TypePieceDossier.CV,
                fichier=SimpleUploadedFile(
                    f'cv-{agent.pk}.pdf', b'%PDF-1.4 piece de test',
                    content_type='application/pdf',
                ),
            )

        self.connecter(self.chefUnite)
        self.assertEqual(
            [ligne['agent'] for ligne in self.lister('piece-dossier-list')],
            [self.agent.pk],
        )

    def test_rg15_reste_prioritaire_sur_lunite(self):
        """Un agent ne voit pas son unité : il ne voit que lui-même."""
        self.creer_periode(self.agent)
        self.creer_periode(self.autreAgent)  # même unité que self.agent

        self.connecter(self.agent)
        self.assertEqual(
            [ligne['agent'] for ligne in self.lister('periode-essai-list')],
            [self.agent.pk],
        )
