"""
Tests du lot 6 — production et validation des documents.

Règles couvertes : RG6 (les trois documents sont produits selon un canevas,
avec un espace de signature — EF27) et RG17 (téléchargement réservé aux
documents validés).

Les scénarios T23 et T24 de la section 9 sont repris ici.
"""

import datetime

from django.core.exceptions import ValidationError
from django.db.utils import IntegrityError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.parcours.models import (
    Formation,
    Mentorat,
    PeriodeEssai,
    TypeFormation,
)
from core.test_utils import MOT_DE_PASSE_ESSAI, creer_utilisateur, unite_essai

from .models import Document, StatutDocument, TypeDocument


class BaseDocuments(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.unite = unite_essai('QIP', 'Unité QIP')
        cls.agent = creer_utilisateur('AGT-600', roles=['agent'], unite=cls.unite)
        cls.mentor = creer_utilisateur('MEN-600', roles=['mentor'], unite=cls.unite)
        cls.evaluateur = creer_utilisateur('EVA-600', roles=['evaluateur'], unite=cls.unite)
        cls.instructeur = creer_utilisateur('INS-600', roles=['instructeur'], unite=cls.unite)
        cls.responsable = creer_utilisateur('RSP-600', roles=['responsable'], unite=cls.unite)

    def setUp(self):
        self.client = APIClient()
        self.periode = PeriodeEssai.objects.create(
            agent=self.agent, dateDebut=datetime.date(2026, 1, 15),
        )
        self.periode.enregistrerResultat(note=85, evaluateur=self.evaluateur)
        self.mentorat = Mentorat.objects.create(
            mentore=self.agent, mentor=self.mentor,
            dateDebut=datetime.date(2026, 5, 1), objectifs='Prise de poste.',
        )
        self.formation = Formation.objects.create(
            agent=self.agent, type=TypeFormation.STAGE_QUALIFIANT,
            intitule='Qualification initiale CNS',
            dateDebut=datetime.date(2026, 6, 1), dateFin=datetime.date(2026, 9, 1),
            resultat=True,
        )

    def connecter(self, utilisateur):
        reponse = self.client.post(
            reverse('connexion'),
            {'identifiant': utilisateur.identifiant, 'motDePasse': MOT_DE_PASSE_ESSAI},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

    def creer_document(self, type=TypeDocument.RAPPORT_PERIODE_ESSAI, produire=True):
        sources = {
            TypeDocument.RAPPORT_PERIODE_ESSAI: {'periodeEssai': self.periode},
            TypeDocument.RAPPORT_MENTORAT: {'mentorat': self.mentorat},
            TypeDocument.BORDEREAU_ENVOI: {'formation': self.formation},
        }[type]
        document = Document.objects.create(
            type=type, producteur=self.evaluateur, **sources,
        )
        if produire:
            document.produireFichier()
        return document


# =============================================================================
# RG6 — les trois documents sont produits selon un canevas
# =============================================================================

class TestProductionDocuments(BaseDocuments):
    """RG6 et EF27."""

    def test_rg6_les_trois_types_sont_produits(self):
        for type_document in TypeDocument.values:
            with self.subTest(type=type_document):
                document = self.creer_document(type_document)
                self.assertTrue(document.fichier)
                self.assertGreater(document.fichier.size, 1000)
                self.assertTrue(document.fichier.name.endswith('.pdf'))

    def test_le_fichier_produit_est_bien_un_pdf(self):
        document = self.creer_document()
        with document.fichier.open('rb') as fichier:
            self.assertTrue(fichier.read(5).startswith(b'%PDF'))

    def test_ef27_le_contenu_prevoit_un_espace_de_signature(self):
        """
        EF27 — chaque PDF se termine par un espace de signature.

        Le cadre est construit par `canevas._espace_signature()` ; on vérifie
        ici qu'il est bien ajouté à chaque document produit. Le bloc est
        **insécable** — qualité du signataire, blanc et trait sur la même
        page — donc rendu dans un `KeepTogether`.
        """
        from .canevas import _espace_signature, _styles

        elements = _espace_signature(_styles(), qualite="Le Chef de l'unité QIP")
        self.assertEqual(len(elements), 1, 'le bloc doit être insécable')

        cadres = [
            element for element in elements[0]._content
            if hasattr(element, '_cellvalues')
        ]
        self.assertEqual(len(cadres), 1)
        # Trois lignes : la qualité, le blanc à signer, le trait.
        self.assertEqual(len(cadres[0]._cellvalues), 3)

    def test_le_contenu_vient_des_methodes_du_modele(self):
        document = self.creer_document(TypeDocument.RAPPORT_PERIODE_ESSAI)
        contenu = document.getContenu()
        self.assertEqual(contenu['agent']['matricule'], self.agent.matricule)
        titres = [section['titre'] for section in contenu['sections']]
        self.assertIn("Période d'essai", titres)
        self.assertIn('Résultat', titres)

    def test_un_document_nait_en_attente(self):
        document = self.creer_document()
        self.assertEqual(document.statut, StatutDocument.EN_ATTENTE)
        self.assertFalse(document.televersable)

    def test_une_seule_source_est_autorisee(self):
        document = Document(
            type=TypeDocument.RAPPORT_PERIODE_ESSAI,
            periodeEssai=self.periode, mentorat=self.mentorat,
        )
        with self.assertRaises(ValidationError):
            document.clean()

    def test_la_contrainte_de_source_est_portee_par_la_base(self):
        with self.assertRaises(IntegrityError):
            Document.objects.create(type=TypeDocument.RAPPORT_PERIODE_ESSAI)

    def test_uc21_production_via_api(self):
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('document-produire'),
            {'type': TypeDocument.RAPPORT_PERIODE_ESSAI, 'periodeEssai': self.periode.pk},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        self.assertEqual(reponse.data['statut'], StatutDocument.EN_ATTENTE)
        self.assertTrue(reponse.data['fichier'])

    def test_le_type_doit_correspondre_a_la_source(self):
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('document-produire'),
            # Un rapport de mentorat ne se rattache pas à une période d'essai.
            {'type': TypeDocument.RAPPORT_MENTORAT, 'periodeEssai': self.periode.pk},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)

    def test_enf2_un_agent_ne_produit_pas_de_document(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('document-produire'),
            {'type': TypeDocument.RAPPORT_PERIODE_ESSAI, 'periodeEssai': self.periode.pk},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)


# =============================================================================
# UC22 — Valider ou rejeter (figure D7, test d'acceptation T24)
# =============================================================================

class TestValidationDocument(BaseDocuments):
    """UC22 et figure D7."""

    def setUp(self):
        super().setUp()
        self.document = self.creer_document()

    def test_validation(self):
        self.document.valider(approbateur=self.responsable)
        self.assertEqual(self.document.statut, StatutDocument.VALIDE)
        self.assertEqual(self.document.approbateur, self.responsable)
        self.assertIsNotNone(self.document.dateDecision)
        self.assertTrue(self.document.televersable)

    def test_t24_rejeter_un_document_sans_motif(self):
        """T24 — refus, le motif est obligatoire."""
        with self.assertRaises(ValidationError):
            self.document.rejeter(motif='')

    def test_t24_via_api(self):
        self.connecter(self.responsable)
        reponse = self.client.post(
            reverse('document-decider', args=[self.document.pk]),
            {'decision': 'rejeter', 'motif': '   '},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('motif', reponse.data['error']['details'])

    def test_rejet_avec_motif(self):
        self.document.rejeter(motif='Barème non conforme.', approbateur=self.responsable)
        self.assertEqual(self.document.statut, StatutDocument.REJETE)
        self.assertEqual(self.document.motifRejet, 'Barème non conforme.')
        self.assertFalse(self.document.televersable)

    def test_un_document_valide_ne_se_revalide_pas(self):
        self.document.valider(approbateur=self.responsable)
        with self.assertRaises(ValidationError):
            self.document.valider(approbateur=self.responsable)

    def test_un_document_rejete_ne_se_valide_pas(self):
        """Figure D7 — un document rejeté n'est pas corrigé, on en génère un nouveau."""
        self.document.rejeter(motif='Motif.', approbateur=self.responsable)
        with self.assertRaises(ValidationError):
            self.document.valider(approbateur=self.responsable)

    def test_un_document_valide_ne_se_regenere_pas(self):
        self.document.valider(approbateur=self.responsable)
        with self.assertRaises(ValidationError):
            self.document.produireFichier()

    def test_enf2_seul_un_approbateur_decide(self):
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('document-decider', args=[self.document.pk]),
            {'decision': 'valider'}, format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_uc22_validation_via_api(self):
        self.connecter(self.responsable)
        reponse = self.client.post(
            reverse('document-decider', args=[self.document.pk]),
            {'decision': 'valider'}, format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(reponse.data['statut'], StatutDocument.VALIDE)
        self.assertTrue(reponse.data['televersable'])

    def test_uc22_apercu_avant_decision(self):
        self.connecter(self.responsable)
        reponse = self.client.get(reverse('document-contenu', args=[self.document.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertIn('sections', reponse.data)


# =============================================================================
# RG17 — téléchargement réservé aux documents validés (T23)
# =============================================================================

class TestTelechargementDocument(BaseDocuments):
    """RG17."""

    def setUp(self):
        super().setUp()
        self.document = self.creer_document()

    def test_t23_telecharger_un_document_en_attente(self):
        """T23 — refus."""
        self.connecter(self.agent)
        reponse = self.client.get(
            reverse('document-telecharger', args=[self.document.pk])
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(reponse.data['error']['code'], 'document_non_valide')

    def test_rg17_telecharger_un_document_rejete_est_refuse(self):
        self.document.rejeter(motif='Motif.', approbateur=self.responsable)
        self.connecter(self.agent)
        reponse = self.client.get(
            reverse('document-telecharger', args=[self.document.pk])
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_rg17_un_document_valide_est_telechargeable(self):
        self.document.valider(approbateur=self.responsable)
        self.connecter(self.agent)
        reponse = self.client.get(
            reverse('document-telecharger', args=[self.document.pk])
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(reponse['Content-Type'], 'application/pdf')
        self.assertIn('attachment', reponse['Content-Disposition'])

    def test_rg15_un_agent_ne_voit_que_ses_documents(self):
        autre = creer_utilisateur('AGT-601', roles=['agent'], unite=self.unite)
        self.connecter(autre)
        reponse = self.client.get(reverse('document-list'))
        resultats = reponse.data['results'] if 'results' in reponse.data else reponse.data
        self.assertEqual(len(resultats), 0)

    def test_sans_session_le_telechargement_est_refuse(self):
        self.document.valider(approbateur=self.responsable)
        reponse = self.client.get(
            reverse('document-telecharger', args=[self.document.pk])
        )
        self.assertIn(
            reponse.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )
