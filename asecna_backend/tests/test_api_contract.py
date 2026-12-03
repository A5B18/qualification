"""
Tests de contrat de l'API — un par rôle fonctionnel.

Ces tests complètent ceux des applications : ils traversent réellement les
vues, les permissions et les sérialiseurs. Ils existent parce que des tests
purement orientés modèles laissent passer les endpoints qui répondent 500
(sérialiseur référençant un champ inexistant) ou 403 (permission plus
restrictive que celle documentée).

Règle : tout endpoint exposé doit répondre sans erreur serveur, et chaque rôle
doit accéder aux écrans de son menu.

LOT 1 — ce module a été réécrit : l'ancienne version interrogeait l'API JWT et
les routes d'avant la restructuration (/api/v1/auth/, /api/v1/units/,
/api/v1/agents/…), qui n'existent plus. Les routes des lots 2 à 7 sont
couvertes ici par un simple contrôle d'absence d'erreur serveur ; leurs
scénarios métier seront écrits à leur lot respectif.
"""

from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from core.test_utils import MOT_DE_PASSE_ESSAI, creer_utilisateur, unite_essai

#: Routes exposées après le lot 1, et rôles censés y accéder en lecture.
ROUTES_LECTURE = [
    ('/api/v1/comptes/utilisateurs/', 'utilisateurs'),
    ('/api/v1/comptes/unites/', 'unités'),
    ('/api/v1/comptes/roles/', 'rôles'),
    ('/api/v1/parcours/periodes-essai/', "périodes d'essai"),
    ('/api/v1/parcours/mentorats/', 'mentorats'),
    ('/api/v1/parcours/specialites/', 'spécialités'),
    ('/api/v1/parcours/formations/', 'formations'),
    ('/api/v1/parcours/qualifications/', 'qualifications'),
    ('/api/v1/parcours/pieces-dossier/', 'pièces du dossier'),
    ('/api/v1/evaluations/questions/', 'questions'),
    ('/api/v1/evaluations/evaluations/', 'évaluations'),
    ('/api/v1/evaluations/copies/', 'copies'),
    ('/api/v1/cours/', 'cours'),
    ('/api/v1/documents/', 'documents'),
    ('/api/v1/carnet/carnets/', 'carnets ARCEP'),
    ('/api/v1/carnet/elements/', 'éléments de carnet'),
]


class ContratApiTestCase(TestCase):
    """Jeu d'essai : un utilisateur par rôle concret."""

    @classmethod
    def setUpTestData(cls):
        cls.unite = unite_essai('QIP', 'Unité QIP')
        cls.administrateur = creer_utilisateur(
            'ADM-9001', roles=['administrateur'], unite=cls.unite, admin=True,
        )
        cls.agent = creer_utilisateur('AGT-9001', roles=['agent'], unite=cls.unite)
        cls.mentor = creer_utilisateur('MEN-9001', roles=['mentor'], unite=cls.unite)
        cls.evaluateur = creer_utilisateur(
            'EVA-9001', roles=['evaluateur'], unite=cls.unite,
        )
        cls.instructeur = creer_utilisateur(
            'INS-9001', roles=['instructeur'], unite=cls.unite,
        )
        cls.chefUnite = creer_utilisateur(
            'CHF-9001', roles=['chefUnite'], unite=cls.unite,
        )
        cls.responsable = creer_utilisateur(
            'RSP-9001', roles=['responsable'], unite=cls.unite,
        )

    def setUp(self):
        self.client = APIClient()

    def connecter(self, utilisateur):
        reponse = self.client.post(
            reverse('connexion'),
            {'identifiant': utilisateur.identifiant, 'motDePasse': MOT_DE_PASSE_ESSAI},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)


class TestSurfaceDeLApi(ContratApiTestCase):
    """Aucun endpoint ne doit renvoyer d'erreur serveur."""

    def test_aucune_erreur_serveur_pour_ladministrateur(self):
        self.connecter(self.administrateur)
        for url, libelle in ROUTES_LECTURE:
            with self.subTest(endpoint=libelle):
                reponse = self.client.get(url)
                self.assertLess(
                    reponse.status_code, 500,
                    f"{url} renvoie {reponse.status_code}",
                )

    def test_aucune_erreur_serveur_pour_chaque_role(self):
        for utilisateur in (self.agent, self.mentor, self.evaluateur,
                            self.instructeur, self.chefUnite, self.responsable):
            self.client = APIClient()
            self.connecter(utilisateur)
            role = utilisateur.getRoles()[0]
            for url, libelle in ROUTES_LECTURE:
                with self.subTest(role=role, endpoint=libelle):
                    reponse = self.client.get(url)
                    self.assertLess(
                        reponse.status_code, 500,
                        f"{role} sur {url} : {reponse.status_code}",
                    )

    def test_sans_session_aucun_endpoint_nest_accessible(self):
        """ENF2 — toutes les routes exigent une session ouverte."""
        for url, libelle in ROUTES_LECTURE:
            with self.subTest(endpoint=libelle):
                reponse = self.client.get(url)
                self.assertIn(
                    reponse.status_code,
                    (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
                    f"{url} accessible sans session ({reponse.status_code})",
                )


class TestParcoursDeConnexion(ContratApiTestCase):
    """UC1 — déroulement complet de DS01."""

    def test_jeton_csrf_depose_avant_connexion(self):
        reponse = self.client.get(reverse('csrf'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertIn('csrftoken', reponse.cookies)

    def test_connexion_puis_profil_puis_deconnexion(self):
        self.connecter(self.agent)

        profil = self.client.get(reverse('moi'))
        self.assertEqual(profil.status_code, status.HTTP_200_OK)
        self.assertEqual(profil.data['matricule'], self.agent.matricule)
        self.assertEqual(profil.data['roles'], ['agent'])

        self.assertEqual(
            self.client.post(reverse('deconnexion')).status_code,
            status.HTTP_200_OK,
        )

    def test_tableau_de_bord_de_chaque_role(self):
        """Chaque rôle reçoit au moins son bloc."""
        for utilisateur in (self.administrateur, self.agent, self.mentor,
                            self.evaluateur, self.instructeur,
                            self.chefUnite, self.responsable):
            self.client = APIClient()
            self.connecter(utilisateur)
            reponse = self.client.get(reverse('tableau-de-bord'))
            with self.subTest(role=utilisateur.getRoles()[0]):
                self.assertEqual(reponse.status_code, status.HTTP_200_OK)
                self.assertTrue(reponse.data['blocs'])

    def test_changement_de_mot_de_passe(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('changer-mot-de-passe'),
            {
                'ancienMotDePasse': MOT_DE_PASSE_ESSAI,
                'nouveauMotDePasse': 'NouveauSecret2026!',
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.agent.refresh_from_db()
        self.assertTrue(self.agent.check_password('NouveauSecret2026!'))

    def test_changement_refuse_si_ancien_mot_de_passe_faux(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('changer-mot-de-passe'),
            {'ancienMotDePasse': 'faux', 'nouveauMotDePasse': 'NouveauSecret2026!'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)


class TestProtectionCsrf(ContratApiTestCase):
    """
    L'authentification repose sur la session : la protection CSRF doit être
    effective sur les écritures.
    """

    def test_ecriture_refusee_sans_jeton_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        reponse = client.post(
            reverse('connexion'),
            {'identifiant': self.agent.identifiant, 'motDePasse': MOT_DE_PASSE_ESSAI},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)


# =============================================================================
# Contrat front/back : les liens du tableau de bord
# =============================================================================

class CheminsTableauDeBordTest(TestCase):
    """
    Les blocs du tableau de bord portent un `chemin` : c'est une route de
    l'application React, pas une URL de l'API.

    Quatre d'entre eux pointaient vers des routes inexistantes
    (`/mon-parcours`, `/mentorats`, `/evaluations`, `/unite`) : le bloc menait
    donc à la page « introuvable ». Rien ne le signalait, puisque les deux
    moitiés du projet ne se parlent qu'au moment du clic. Ce test relit
    `App.tsx` et vérifie la correspondance.
    """

    @staticmethod
    def _routes_react():
        import re
        from pathlib import Path

        from django.conf import settings

        app_tsx = Path(settings.BASE_DIR).parent / 'frontend' / 'src' / 'App.tsx'
        if not app_tsx.exists():
            return None
        texte = app_tsx.read_text(encoding='utf-8')
        return set(re.findall(r'path="([^"]+)"', texte))

    def test_chaque_bloc_mene_a_une_route_existante(self):
        from apps.comptes.views import VueTableauDeBord

        routes = self._routes_react()
        if routes is None:
            self.skipTest("App.tsx introuvable : contrôle réservé au dépôt complet.")

        manquants = [
            (libelle, modele['chemin'])
            for libelle, modele in VueTableauDeBord.BLOCS.items()
            if modele['chemin'] not in routes
        ]
        self.assertEqual(
            manquants, [],
            "Ces blocs du tableau de bord mènent à une route absente de "
            f"App.tsx : {manquants}",
        )
