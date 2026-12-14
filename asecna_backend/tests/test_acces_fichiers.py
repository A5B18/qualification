"""
Aucun fichier déposé ne sort sans passer devant un garde.

**La règle que ce module tient.** Les pièces du dossier, les supports de
cours, les rapports et les copies corrigées portent des données nominatives —
un certificat médical, un CV, une note. Chacun ne doit être servi que par une
action qui vérifie d'abord le droit de celui qui demande. Deux conditions,
donc, et la seconde se perd facilement de vue :

1. l'API ne publie pas le chemin du fichier sous ``/media/`` ;
2. le serveur ne sert pas ce chemin non plus.

La première sans la seconde ne protège de rien : une adresse qu'on n'imprime
plus se devine encore, puisque les noms de fichiers suivent l'identifiant de
l'agent. C'est exactement l'état dans lequel l'application se trouvait le
14 décembre 2026 — ``curl`` sur
``/media/pieces_dossier/2026/12/certificatMedical-<identifiant>.pdf``, sans la
moindre session, renvoyait le certificat.

Les photos de profil font exception, et c'est délibéré : elles s'affichent sur
presque tous les écrans et ne révèlent qu'un portrait.

Voir AUDIT.md §10.15.
"""

from __future__ import annotations

import importlib

from django.test import TestCase, override_settings
from django.urls import Resolver404, clear_url_caches, resolve

from apps.cours.serializers import CoursSerializer
from apps.documents.serializers import DocumentSerializer
from apps.parcours.serializers import PieceDossierSerializer


def _recharger_routes():
    """
    Relit `config/urls.py`.

    Le branchement des fichiers déposés s'évalue **au chargement du module**,
    sous `if settings.DEBUG`. `override_settings` seul ne le rejouerait donc
    pas : sans ce rechargement, le test mesurerait la table de routage du
    moment où le module a été importé, pas celle qu'il croit examiner.
    """
    import config.urls

    importlib.reload(config.urls)
    clear_url_caches()


class RoutageDesFichiersDeposesTest(TestCase):
    """
    Ce que le serveur accepte de servir en direct, et rien de plus.

    Le contrôle porte sur la table de routage plutôt que sur une requête : une
    adresse qui ne résout pas ne peut pas fuir, et l'échec dit alors quelle
    adresse s'est rouverte et ce qu'elle laisse passer.
    """

    #: Ce qui doit rester servi en direct, et la raison.
    SERVIS = {
        '/media/utilisateurs/photos/portrait.jpg':
            'les photos de profil : un portrait, sur presque tous les écrans',
    }

    #: Ce qui ne doit jamais être servi en direct.
    FERMES = {
        '/media/pieces_dossier/2026/12/certificatMedical-awa.traore.pdf':
            'un certificat médical',
        '/media/pieces_dossier/2026/12/cv-awa.traore.pdf':
            'un CV',
        '/media/cours/2026/12/support.pdf':
            'un support de cours, qui peut être en brouillon',
        '/media/documents/2026/12/rapport.pdf':
            "un rapport, qui nomme l'agent et peut attendre son approbation",
    }

    def setUp(self):
        # La table est globale au processus : on la remet d'aplomb après
        # chaque test, sinon le suivant hériterait d'un routage de DEBUG.
        self.addCleanup(_recharger_routes)

    def test_en_developpement_seules_les_photos_sont_servies(self):
        """`DEBUG=True` est le cas dangereux : Django sert alors lui-même."""
        with override_settings(DEBUG=True):
            _recharger_routes()

            for chemin, quoi in self.SERVIS.items():
                with self.subTest(servi=chemin):
                    try:
                        resolve(chemin)
                    except Resolver404:
                        self.fail(f'{chemin} devrait rester servi : {quoi}.')

            for chemin, quoi in self.FERMES.items():
                with self.subTest(ferme=chemin):
                    try:
                        vue = resolve(chemin)
                    except Resolver404:
                        continue
                    self.fail(
                        f'{chemin} est servi en direct par '
                        f"{vue.func.__name__} : c'est {quoi}, il doit passer "
                        f'par une action « telecharger » qui vérifie le droit.'
                    )

    def test_en_exploitation_rien_n_est_servi_en_direct(self):
        """Hors débogage, Django ne sert aucun fichier déposé ; Nginx non plus."""
        with override_settings(DEBUG=False):
            _recharger_routes()

            for chemin in list(self.SERVIS) + list(self.FERMES):
                with self.subTest(chemin=chemin):
                    with self.assertRaises(Resolver404):
                        resolve(chemin)


class CheminsNonPubliesParLApiTest(TestCase):
    """
    Les sérialiseurs ne rendent pas le chemin brut du fichier.

    Un champ publié finit en `href` : c'est ainsi que les fuites du
    14 décembre étaient nées.
    """

    def test_une_piece_du_dossier_ne_publie_pas_son_chemin(self):
        champs = PieceDossierSerializer().fields
        self.assertIn('urlTelechargement', champs)
        self.assertTrue(
            champs['fichier'].write_only,
            "Le chemin d'une pièce du dossier ne doit pas ressortir de l'API.",
        )

    def test_un_support_de_cours_ne_publie_pas_son_chemin(self):
        champs = CoursSerializer().fields
        self.assertIn('urlTelechargement', champs)
        self.assertTrue(
            champs['fichier'].write_only,
            "Le chemin d'un support ne doit pas ressortir : un brouillon se "
            'serait téléchargé sans session.',
        )

    def test_un_document_renvoie_une_adresse_gardee(self):
        """
        Le champ garde son nom — le contrat de l'API ne change pas — mais il
        porte l'adresse de l'action, pas le chemin du fichier.
        """
        from rest_framework import serializers

        champ = DocumentSerializer().fields['fichier']
        self.assertIsInstance(champ, serializers.SerializerMethodField)
