"""
Tests du lot 5 — supports de cours.

Règles couvertes : RG24 (fichier de 5 Mo au plus) et ENF2 (seul un
instructeur dépose un cours).
"""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from core.test_utils import MOT_DE_PASSE_ESSAI, creer_utilisateur, unite_essai

from .models import Cours


class BaseCours(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.unite = unite_essai('QIP', 'Unité QIP')
        cls.instructeur = creer_utilisateur(
            'INS-500', roles=['instructeur'], unite=cls.unite,
        )
        cls.autreInstructeur = creer_utilisateur(
            'INS-501', roles=['instructeur'], unite=cls.unite,
        )
        cls.agent = creer_utilisateur('AGT-500', roles=['agent'], unite=cls.unite)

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
    def fichier(nom, taille_mo):
        return SimpleUploadedFile(
            nom, b'x' * int(taille_mo * 1024 * 1024), content_type='application/pdf',
        )

    def creer_cours(self, titre='Cours', theme='Sécurité', publie=True, instructeur=None):
        return Cours.objects.create(
            titre=titre, theme=theme, publie=publie,
            instructeur=instructeur or self.instructeur,
        )


# =============================================================================
# RG24 — fichier de 5 Mo au plus
# =============================================================================

class TestTailleFichierCours(BaseCours):
    """RG24."""

    def test_rg24_un_fichier_de_6_mo_est_refuse(self):
        self.connecter(self.instructeur)
        reponse = self.client.post(
            reverse('cours-list'),
            {
                'titre': 'Cours volumineux', 'theme': 'Sécurité',
                'fichier': self.fichier('gros.pdf', 6),
            },
            format='multipart',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(reponse.data['error']['code'], 'depot_refuse')
        self.assertEqual(Cours.objects.count(), 0)

    def test_rg24_un_fichier_de_2_mo_est_accepte(self):
        self.connecter(self.instructeur)
        reponse = self.client.post(
            reverse('cours-list'),
            {
                'titre': 'Cours normal', 'theme': 'Sécurité',
                'fichier': self.fichier('ok.pdf', 2),
            },
            format='multipart',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Cours.objects.count(), 1)

    def test_rg24_un_cours_sans_fichier_est_accepte(self):
        """Le fichier est facultatif : un cours peut n'être que du texte."""
        self.connecter(self.instructeur)
        reponse = self.client.post(
            reverse('cours-list'),
            {'titre': 'Cours en ligne', 'theme': 'Sécurité', 'contenu': 'Texte'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)


# =============================================================================
# ENF2 — contrôle d'accès
# =============================================================================

class TestAccesCours(BaseCours):
    """ENF2."""

    def test_enf2_un_agent_ne_peut_pas_deposer_de_cours(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('cours-list'),
            {'titre': 'Tentative', 'theme': 'Sécurité'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_enf2_un_instructeur_depose_un_cours(self):
        self.connecter(self.instructeur)
        reponse = self.client.post(
            reverse('cours-list'),
            {'titre': 'Module 1', 'theme': 'Sécurité'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        self.assertEqual(reponse.data['instructeurDetail']['matricule'], 'INS-500')

    def test_un_instructeur_ne_modifie_pas_le_cours_dun_autre(self):
        cours = self.creer_cours(instructeur=self.autreInstructeur)
        self.connecter(self.instructeur)
        reponse = self.client.patch(
            reverse('cours-detail', args=[cours.pk]),
            {'titre': 'Détourné'}, format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_sans_session_laccès_est_refuse(self):
        self.assertIn(
            self.client.get(reverse('cours-list')).status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )


# =============================================================================
# UC20 — consultation par thème
# =============================================================================

class TestConsultationCours(BaseCours):
    """UC20."""

    def setUp(self):
        super().setUp()
        self.creer_cours('Module 1', 'Sécurité')
        self.creer_cours('Module 2', 'Sécurité')
        self.creer_cours('Météo 1', 'Météorologie')
        self.brouillon = self.creer_cours('Brouillon', 'Sécurité', publie=False)

    def test_un_agent_ne_voit_que_les_cours_publies(self):
        self.connecter(self.agent)
        reponse = self.client.get(reverse('cours-list'))
        total = reponse.data['count'] if 'count' in reponse.data else len(reponse.data)
        self.assertEqual(total, 3)

    def test_linstructeur_voit_ses_brouillons(self):
        self.connecter(self.instructeur)
        reponse = self.client.get(reverse('cours-list'))
        total = reponse.data['count'] if 'count' in reponse.data else len(reponse.data)
        self.assertEqual(total, 4)

    def test_uc20_liste_des_themes(self):
        self.connecter(self.agent)
        reponse = self.client.get(reverse('cours-themes'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertCountEqual(reponse.data, ['Sécurité', 'Météorologie'])

    def test_uc20_regroupement_par_theme(self):
        self.connecter(self.agent)
        reponse = self.client.get(reverse('cours-par-theme'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        groupes = {g['theme']: len(g['cours']) for g in reponse.data}
        self.assertEqual(groupes, {'Météorologie': 1, 'Sécurité': 2})

    def test_filtre_par_theme(self):
        self.connecter(self.agent)
        reponse = self.client.get(reverse('cours-list'), {'theme': 'Météorologie'})
        resultats = reponse.data['results'] if 'results' in reponse.data else reponse.data
        self.assertEqual(len(resultats), 1)

    def test_le_theme_est_obligatoire(self):
        self.connecter(self.instructeur)
        reponse = self.client.post(
            reverse('cours-list'), {'titre': 'Sans thème', 'theme': '  '}, format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)
