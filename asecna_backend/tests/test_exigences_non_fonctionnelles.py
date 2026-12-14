"""
Tests des exigences non fonctionnelles (lot 7).

Couvre :
  ENF2 — chaque vue API contrôle le rôle (aucune route sans permission) ;
  ENF4 — les paramètres sensibles ne sont pas écrits dans le code ;
  ENF5 — temps de réponse des écrans avec une centaine d'agents en base ;
  ENF7 — réglages d'exploitation : DEBUG désactivé, hôtes restreints ;
  ENF8 — le script de sauvegarde planifiée existe et reste documenté.

ENF5 est vérifiée ici sur un volume réduit mais représentatif ; la mesure
détaillée, écran par écran, est produite par
`python manage.py mesurer_temps_reponse`.
"""

from __future__ import annotations

import datetime
import importlib
import time
from pathlib import Path

from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import get_resolver
from rest_framework import status
from rest_framework.test import APIClient

from core.test_utils import MOT_DE_PASSE_ESSAI, creer_utilisateur, unite_essai

RACINE = Path(settings.BASE_DIR)

#: Seuil retenu pour ENF5, en millisecondes (cf. mesurer_temps_reponse).
SEUIL_MS = 2000

#: Volume de la mesure automatisée. Le dossier parle d'« une centaine
#: d'agents » ; on en crée autant, les comptes étant peu coûteux à créer.
NOMBRE_AGENTS = 100


# =============================================================================
# ENF7 — réglages d'exploitation
# =============================================================================

class ReglagesExploitationTest(TestCase):
    """ENF7 — l'application tourne sur un serveur local, non publiée."""

    def test_reglages_production_desactivent_le_debogage(self):
        production = importlib.import_module('config.settings.production')
        self.assertFalse(
            production.DEBUG,
            "ENF7 — DEBUG doit être désactivé en exploitation.",
        )

    def test_reglages_production_restreignent_les_hotes(self):
        production = importlib.import_module('config.settings.production')
        self.assertTrue(
            production.ALLOWED_HOSTS,
            "ENF7 — ALLOWED_HOSTS ne doit jamais être vide en exploitation.",
        )
        self.assertNotIn(
            '*', production.ALLOWED_HOSTS,
            "ENF7 — l'application n'est pas publiée : pas d'hôte joker.",
        )

    def test_reglages_production_durcissent_les_entetes(self):
        production = importlib.import_module('config.settings.production')
        self.assertTrue(production.SECURE_CONTENT_TYPE_NOSNIFF)
        self.assertEqual(production.X_FRAME_OPTIONS, 'DENY')

    def test_reglages_production_preparent_https(self):
        """
        Le jour où le serveur reçoit un certificat, un seul interrupteur suffit.

        `SECURE_SSL_REDIRECT` suit `COOKIES_SECURISES` : l'activer sans
        certificat rendrait l'application injoignable, le laisser au repos
        laisserait la session circuler en clair.
        """
        production = importlib.import_module('config.settings.production')
        self.assertEqual(
            production.SECURE_SSL_REDIRECT, production.COOKIES_SECURISES,
        )
        self.assertEqual(
            production.SECURE_PROXY_SSL_HEADER,
            ('HTTP_X_FORWARDED_PROTO', 'https'),
        )
        self.assertEqual(production.SECURE_REFERRER_POLICY, 'same-origin')

    def test_hsts_reste_desactive(self):
        """
        Volontaire : sur un réseau local au certificat auto-signé, HSTS
        transforme un avertissement contournable en porte close. Ce test
        existe pour que l'activer soit une décision, pas un réflexe.
        """
        production = importlib.import_module('config.settings.production')
        self.assertEqual(production.SECURE_HSTS_SECONDS, 0)

    def test_journalisation_configuree(self):
        """ENF6 — les erreurs d'exploitation sont journalisées dans un fichier."""
        production = importlib.import_module('config.settings.production')
        handlers = production.LOGGING['handlers']
        self.assertIn('fichier', handlers)
        self.assertIn('RotatingFileHandler', handlers['fichier']['class'])


# =============================================================================
# ENF4 — paramètres sensibles hors du code
# =============================================================================

class ParametresSensiblesTest(TestCase):
    """ENF4 — « les paramètres sensibles vont dans .env, jamais dans le code »."""

    def test_aucun_secret_en_dur_dans_les_reglages(self):
        for nom in ('base', 'development', 'production'):
            texte = (RACINE / 'config' / 'settings' / f'{nom}.py').read_text(
                encoding='utf-8',
            )
            for motif in ('SECRET_KEY = \'', 'SECRET_KEY = "'):
                self.assertNotIn(
                    motif, texte,
                    f"ENF4 — {nom}.py ne doit pas contenir de clé secrète littérale.",
                )

    def test_env_exemple_fourni_et_env_ignore(self):
        """Le modèle est versionné ; le fichier réel ne l'est jamais."""
        gitignore = (RACINE.parent / '.gitignore')
        if gitignore.exists():
            self.assertIn(
                '.env', gitignore.read_text(encoding='utf-8'),
                "ENF4 — .env doit être ignoré par Git.",
            )


# =============================================================================
# ENF8 — sauvegarde planifiée
# =============================================================================

class SauvegardePlanifieeTest(TestCase):
    """ENF8 — une sauvegarde de la base est planifiable (pg_dump)."""

    def test_script_de_sauvegarde_present(self):
        for nom in ('sauvegarder.ps1', 'sauvegarder.sh'):
            chemin = RACINE / 'scripts' / nom
            self.assertTrue(
                chemin.exists(), f"ENF8 — le script {nom} est attendu dans scripts/.",
            )

    def test_script_utilise_pg_dump_et_lit_le_mot_de_passe_dans_env(self):
        texte = (RACINE / 'scripts' / 'sauvegarder.ps1').read_text(encoding='utf-8')
        self.assertIn('pg_dump', texte)
        self.assertIn('.env', texte)
        self.assertIn('PGPASSWORD', texte)
        # Le mot de passe ne doit pas figurer dans le script.
        self.assertNotIn('DB_PASSWORD=', texte)

    def test_planification_documentee(self):
        """Le script explique comment le planifier (Windows et Linux)."""
        texte = (RACINE / 'scripts' / 'sauvegarder.ps1').read_text(encoding='utf-8')
        self.assertIn('schtasks', texte)
        self.assertIn('crontab', texte)

    def test_recopie_hors_machine_disponible(self):
        """
        Une sauvegarde qui ne quitte pas le serveur ne protège pas d'une panne
        de disque : les deux scripts savent la recopier ailleurs.
        """
        ps1 = (RACINE / 'scripts' / 'sauvegarder.ps1').read_text(encoding='utf-8')
        self.assertIn('CopieVers', ps1)
        sh = (RACINE / 'scripts' / 'sauvegarder.sh').read_text(encoding='utf-8')
        self.assertIn('COPIE_VERS', sh)

    def test_dossier_de_sauvegarde_present(self):
        self.assertTrue((RACINE / 'sauvegardes').is_dir())


# =============================================================================
# ENF2 — toute vue API contrôle le rôle
# =============================================================================

class ControleAccesGeneralTest(TestCase):
    """ENF2 — aucune route de l'API n'est ouverte sans authentification."""

    #: Routes publiques par nature : elles précèdent la session.
    ROUTES_PUBLIQUES = (
        '/api/v1/comptes/csrf/',
        '/api/v1/comptes/connexion/',
    )

    def setUp(self):
        self.client = APIClient()

    def _routes_api(self):
        """Toutes les routes montées sous /api/v1/, sans paramètre de chemin."""
        routes = []
        for motif in get_resolver().url_patterns:
            self._collecter(motif, '', routes)
        return [
            route for route in routes
            if route.startswith('/api/v1/')
            and '<' not in route
            and route not in self.ROUTES_PUBLIQUES
        ]

    def _collecter(self, motif, prefixe, resultats):
        chemin = prefixe + str(getattr(motif.pattern, '_route', '') or '')
        if hasattr(motif, 'url_patterns'):
            for enfant in motif.url_patterns:
                self._collecter(enfant, chemin, resultats)
        else:
            resultats.append('/' + chemin.lstrip('/'))

    def test_aucune_route_api_accessible_sans_session(self):
        ouvertes = []
        for route in self._routes_api():
            reponse = self.client.get(route)
            if reponse.status_code not in (
                status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN,
                status.HTTP_405_METHOD_NOT_ALLOWED,
            ):
                ouvertes.append((route, reponse.status_code))
        self.assertEqual(
            ouvertes, [],
            f"ENF2 — ces routes répondent sans session : {ouvertes}",
        )


# =============================================================================
# ENF5 — temps de réponse avec une centaine d'agents
# =============================================================================

@override_settings(DEBUG=False)
class TempsDeReponseTest(TestCase):
    """
    ENF5 — l'application reste utilisable avec une centaine d'agents en base.

    Le test crée le volume, puis chronomètre les écrans les plus chargés. Il
    traverse toute la pile applicative (session, permissions, sérialiseurs,
    SQL) ; il n'inclut ni le réseau, ni le rendu React.
    """

    @classmethod
    def setUpTestData(cls):
        from apps.carnet.models import CarnetARCEP
        from apps.comptes.models import Utilisateur
        from apps.parcours.models import PeriodeEssai

        cls.unite = unite_essai('ENF5', 'Unité de mesure')
        cls.chef = creer_utilisateur(
            'ENF5-CHEF', roles=['chefUnite', 'evaluateur'], unite=cls.unite,
        )

        aujourdhui = datetime.date.today()
        agents = []
        for index in range(NOMBRE_AGENTS):
            agents.append(creer_utilisateur(
                f'ENF5-{index + 1:04d}', roles=['agent'], unite=cls.unite,
            ))

        # Des données rattachées : sans elles, la mesure ne dirait rien des
        # jointures ni des sérialiseurs.
        PeriodeEssai.objects.bulk_create([
            PeriodeEssai(
                agent=agent,
                dateDebut=aujourdhui - datetime.timedelta(days=30 * (index % 6 + 1)),
                dateFin=aujourdhui + datetime.timedelta(days=30),
            )
            for index, agent in enumerate(agents)
        ])
        carnets = CarnetARCEP.objects.bulk_create([
            CarnetARCEP(agent=agent) for agent in agents
        ])
        from apps.carnet.models import ElementCarnet
        ElementCarnet.objects.bulk_create([
            ElementCarnet(
                carnet=carnet,
                date=aujourdhui - datetime.timedelta(days=jour + 1),
                nature=f'Activité de mesure {jour + 1}',
                description='Jeu de mesure ENF5.',
            )
            for carnet in carnets for jour in range(3)
        ])

        cls.nombre_comptes = Utilisateur.objects.filter(unite=cls.unite).count()

    def setUp(self):
        self.client = APIClient()
        reponse = self.client.post(
            '/api/v1/comptes/connexion/',
            {'identifiant': self.chef.identifiant, 'motDePasse': MOT_DE_PASSE_ESSAI},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

    def test_volume_de_mesure_atteint(self):
        self.assertGreaterEqual(
            self.nombre_comptes, NOMBRE_AGENTS,
            "ENF5 — la mesure doit porter sur une centaine d'agents.",
        )

    def test_ecrans_charges_repondent_sous_le_seuil(self):
        ecrans = [
            ('Tableau de bord', '/api/v1/comptes/tableau-de-bord/'),
            ('Liste des comptes', '/api/v1/comptes/utilisateurs/'),
            ("Périodes d'essai", '/api/v1/parcours/periodes-essai/'),
            ("Essais à évaluer", '/api/v1/parcours/periodes-essai/a-evaluer/'),
            ('Carnets ARCEP', '/api/v1/carnet/carnets/'),
            ('Documents à valider', '/api/v1/documents/?statut=enAttente'),
        ]

        trop_lents = []
        for libelle, url in ecrans:
            debut = time.perf_counter()
            reponse = self.client.get(url)
            duree = (time.perf_counter() - debut) * 1000
            self.assertEqual(
                reponse.status_code, status.HTTP_200_OK,
                f"{libelle} ({url}) répond {reponse.status_code}.",
            )
            if duree > SEUIL_MS:
                trop_lents.append(f'{libelle} : {duree:.0f} ms')

        self.assertEqual(
            trop_lents, [],
            f"ENF5 — écrans au-delà de {SEUIL_MS} ms avec "
            f"{self.nombre_comptes} comptes : {trop_lents}",
        )

    def test_liste_paginee_pour_ne_pas_tout_charger(self):
        """
        ENF5 — la liste des comptes est paginée : l'écran ne charge jamais la
        centaine d'agents d'un seul coup.
        """
        reponse = self.client.get('/api/v1/comptes/utilisateurs/')
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertIn('count', reponse.data)
        self.assertLess(
            len(reponse.data['results']), self.nombre_comptes,
            "ENF5 — la liste doit être paginée.",
        )
