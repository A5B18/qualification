"""
Verrous sur les deux éditions de la copie corrigée (UC18).

La copie téléchargée par l'**agent** ne porte ni les énoncés, ni les réponses
attendues, ni le nom de qui a corrigé ou visé la correction. Sans ces
vérifications, la prochaine retouche du canevas rétablirait sans bruit le
corrigé complet : rien, à la lecture du code, ne signale qu'une ligne de
tableau sort cent énoncés de la banque hors de l'application.

Comme dans `core/tests_pdf.py`, les contrôles portent sur les **blocs** et non
sur le PDF rendu — en lire le texte demanderait une dépendance de plus.
"""

from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from apps.comptes.models import LibelleRole, Role, Unite, Utilisateur
from apps.evaluations import canevas
from apps.evaluations.canevas import COLONNES_GRILLE
from apps.evaluations.models import (
    AvisCorrection,
    Copie,
    Evaluation,
    Question,
    Reponse,
    StatutCopie,
    TypeEvaluation,
    TypeQuestion,
)
from core import pdf as mise_en_page
# Le marcheur d'arbre de flowables est déjà écrit et éprouvé : le réécrire
# ici en ferait deux à maintenir.
from core.tests_pdf import _textes

ENONCE_PIEGE = "Sur quelle bande de fréquence le VOR émet-il ?"
BONNE_REPONSE = "Entre 108 et 117,975 MHz"
MAUVAISE_REPONSE = "Entre 329 et 335 MHz"


class BaseCopie(TestCase):
    """Une copie validée, corrigée et visée, avec une réponse juste et une fausse."""

    @classmethod
    def setUpTestData(cls):
        unite = Unite.objects.create(code='QIP', libelle='Unité QIP')
        for libelle in (LibelleRole.EVALUATEUR, LibelleRole.CHEF_UNITE):
            Role.objects.get_or_create(libelle=libelle)

        cls.agent = Utilisateur.objects.create_user(
            identifiant='agent.copie', email='agent.copie@exemple.test',
            password='MotDePasse1!', matricule='QIP-TEST-0001',
            nom='DIALLO', prenom='Hamadou', unite=unite,
        )
        cls.evaluateur = Utilisateur.objects.create_user(
            identifiant='eval.copie', email='eval.copie@exemple.test',
            password='MotDePasse1!', matricule='QIP-TEST-0002',
            nom='OUÉDRAOGO', prenom='Mariam', unite=unite,
        )
        cls.evaluateur.roles.add(Role.objects.get(libelle=LibelleRole.EVALUATEUR))
        cls.approbateur = Utilisateur.objects.create_user(
            identifiant='chef.copie', email='chef.copie@exemple.test',
            password='MotDePasse1!', matricule='QIP-TEST-0003',
            nom='NIKIEMA', prenom='Rasmané', unite=unite,
        )
        cls.approbateur.roles.add(Role.objects.get(libelle=LibelleRole.CHEF_UNITE))

        cls.question = Question.objects.create(
            enonce=ENONCE_PIEGE, type=TypeQuestion.TECHNIQUE,
            difficulte=2, concepteur=cls.evaluateur,
        )
        juste = cls.question.ajouterProposition(BONNE_REPONSE, True)
        fausse = cls.question.ajouterProposition(MAUVAISE_REPONSE, False)

        maintenant = timezone.now()
        cls.evaluation = Evaluation.objects.create(
            type=TypeEvaluation.ESSAI, intitule='Épreuve de contrôle',
            dateHeureDebut=maintenant - timedelta(hours=2),
            dateHeureFin=maintenant - timedelta(hours=1),
            concepteur=cls.evaluateur,
        )
        cls.evaluation.ajouterQuestions([cls.question])

        cls.copie = Copie.objects.create(
            evaluation=cls.evaluation, agent=cls.agent,
            statut=StatutCopie.VALIDEE,
            dateSoumission=maintenant - timedelta(hours=1),
            noteProvisoire=Decimal('0'), noteFinale=Decimal('0'),
            correcteur=cls.evaluateur, dateCorrection=maintenant,
        )
        reponse = Reponse.objects.create(copie=cls.copie, question=cls.question)
        reponse.propositions.add(fausse)   # l'agent s'est trompé
        AvisCorrection.objects.create(
            copie=cls.copie, approbateur=cls.approbateur,
            commentaire='Correction conforme au barème.',
        )
        cls.propositionJuste = juste

    def texte(self, pour_agent: bool) -> str:
        contenu = canevas.contenu_copie(self.copie)
        elements = canevas.elements_copie(
            contenu, mise_en_page.styles(), timezone.localtime(),
            pour_agent=pour_agent,
        )
        return _textes(elements)


class TestEditionAgent(BaseCopie):
    """Ce que l'agent reçoit, et surtout ce qu'il ne reçoit pas."""

    def test_l_enonce_des_questions_est_absent(self):
        self.assertNotIn(ENONCE_PIEGE, self.texte(pour_agent=True))

    def test_la_reponse_attendue_est_absente(self):
        self.assertNotIn(BONNE_REPONSE, self.texte(pour_agent=True))

    def test_la_reponse_donnee_est_absente(self):
        """Sans son énoncé, une réponse ne dit rien ; avec, elle livre le corrigé."""
        self.assertNotIn(MAUVAISE_REPONSE, self.texte(pour_agent=True))

    def test_le_detail_est_annonce(self):
        self.assertIn('Détail des réponses', self.texte(pour_agent=True))

    def test_le_nom_du_correcteur_est_absent(self):
        texte = self.texte(pour_agent=True)
        self.assertNotIn('Correction validée par', texte)
        self.assertNotIn(self.evaluateur.nomComplet, texte)

    def test_l_avis_et_son_approbateur_sont_absents(self):
        texte = self.texte(pour_agent=True)
        self.assertNotIn('Avis sur la correction', texte)
        self.assertNotIn(self.approbateur.nomComplet, texte)

    def test_la_note_et_le_seuil_restent_lisibles(self):
        """L'agent perd le corrigé, pas son résultat."""
        texte = self.texte(pour_agent=True)
        self.assertIn('Note définitive', texte)
        self.assertIn('Seuil de réussite', texte)
        self.assertIn('Résultat', texte)

    def test_chaque_question_garde_son_numero_et_sa_marque(self):
        texte = self.texte(pour_agent=True)
        self.assertIn('N°', texte)
        self.assertIn('réponse juste', texte)
        self.assertIn('réponse fausse', texte)
        # ✗ : l'unique réponse de cette copie est fausse.
        self.assertIn('✗', texte)


class TestGrilleDesResultats(SimpleTestCase):
    """
    La grille elle-même, sans base de données.

    Ses cellules sont des chaînes simples, que le marcheur de flowables ne
    collecte pas : on l'inspecte donc directement, ce qui vaut mieux — c'est
    l'ordre des numéros qui importe, et un texte à plat ne le montrerait pas.
    """

    @staticmethod
    def _grille(nombre):
        reponses = [{'correcte': rang % 7 != 0} for rang in range(1, nombre + 1)]
        return canevas._grille_resultats(reponses, mise_en_page.styles())

    def test_cent_questions_tiennent_en_vingt_lignes(self):
        lignes = self._grille(100)._cellvalues
        self.assertEqual(len(lignes), 21)              # un en-tête + vingt lignes
        self.assertEqual(len(lignes[0]), 2 * COLONNES_GRILLE)

    def test_les_numeros_se_lisent_en_colonnes(self):
        """
        Première colonne 1 à 20, deuxième 21 à 40, et ainsi de suite. Rangés
        en lignes, il aurait fallu lire en zigzag pour suivre l'épreuve.
        """
        lignes = self._grille(100)._cellvalues
        premiere = [lignes[1][2 * c] for c in range(COLONNES_GRILLE)]
        self.assertEqual(premiere, ['1', '21', '41', '61', '81'])
        derniere = [lignes[20][2 * c] for c in range(COLONNES_GRILLE)]
        self.assertEqual(derniere, ['20', '40', '60', '80', '100'])

    def test_aucun_numero_ne_manque(self):
        lignes = self._grille(100)._cellvalues[1:]
        numeros = {c for ligne in lignes for c in ligne[::2] if c}
        self.assertEqual(numeros, {str(n) for n in range(1, 101)})

    def test_un_compte_non_multiple_laisse_des_cases_vides(self):
        """Quatre-vingt-dix-huit réponses : les deux dernières cases restent vides."""
        lignes = self._grille(98)._cellvalues[1:]
        numeros = [c for ligne in lignes for c in ligne[::2] if c]
        self.assertEqual(len(numeros), 98)


class TestEditionComplete(BaseCopie):
    """
    L'édition du dossier nomme le correcteur, mais ne porte pas davantage le
    corrigé : **aucune** copie ne sort les énoncés de l'application.
    """

    def test_l_enonce_et_les_reponses_sont_absents_aussi(self):
        texte = self.texte(pour_agent=False)
        self.assertNotIn(ENONCE_PIEGE, texte)
        self.assertNotIn(BONNE_REPONSE, texte)
        self.assertNotIn(MAUVAISE_REPONSE, texte)

    def test_le_correcteur_et_l_approbateur_sont_nommes(self):
        texte = self.texte(pour_agent=False)
        self.assertIn('Correction validée par', texte)
        self.assertIn(self.evaluateur.nomComplet, texte)
        self.assertIn(self.approbateur.nomComplet, texte)

    def test_la_grille_des_numeros_est_la_meme_pour_tous(self):
        """Seule l'identité distingue les deux éditions, plus le détail."""
        for pour_agent in (True, False):
            with self.subTest(pour_agent=pour_agent):
                texte = self.texte(pour_agent=pour_agent)
                self.assertIn('N°', texte)
                self.assertIn('réponse juste', texte)
                self.assertIn('✗', texte)


class TestTelechargementSelonLeDemandeur(BaseCopie):
    """
    La vue choisit l'édition : c'est là que la règle s'applique réellement.
    Un test sur le seul canevas laisserait passer une vue qui oublie le drapeau.
    """

    URL = '/api/v1/evaluations/copies/{}/telecharger/'

    def test_l_agent_recoit_l_edition_reduite(self):
        self.client.force_login(self.agent)
        reponse = self.client.get(self.URL.format(self.copie.pk))
        self.assertEqual(reponse.status_code, 200)
        self.assertLess(
            len(b''.join(reponse.streaming_content)),
            self._taille_edition_complete(),
            "L'édition servie à l'agent devrait être plus légère : elle ne "
            "porte ni le nom du correcteur, ni l'avis de l'approbateur.",
        )

    def test_l_evaluateur_recoit_l_edition_complete(self):
        """
        Les deux rendus doivent tomber à l'octet près — donc être édités à la
        même minute.

        Le canevas imprime « Édité le … à HH:MM » dans le corps du document,
        et ce corps est compressé : passer d'une minute à la suivante entre
        les deux rendus change la chaîne, donc la sortie de zlib, donc la
        taille — d'un octet. Le test l'a appris en tombant un jour sur
        145368 != 145369, après des dizaines de passages verts. On fige donc
        l'horloge le temps de la mesure : c'est la comparaison qui l'exige,
        pas le canevas.
        """
        vraie_localtime = timezone.localtime
        instant = vraie_localtime()

        def horloge_figee(valeur=None, *args, **kwargs):
            if valeur is None:
                return instant
            return vraie_localtime(valeur, *args, **kwargs)

        with mock.patch('django.utils.timezone.localtime', horloge_figee):
            self.client.force_login(self.evaluateur)
            reponse = self.client.get(self.URL.format(self.copie.pk))
            self.assertEqual(reponse.status_code, 200)
            servi = len(b''.join(reponse.streaming_content))
            attendu = self._taille_edition_complete()

        self.assertEqual(servi, attendu)

    def _taille_edition_complete(self) -> int:
        _nom, fichier = canevas.engendrer_pdf(self.copie, pour_agent=False)
        return len(fichier.read())


class TestAvisServiALAgent(BaseCopie):
    """L'API ne nomme pas l'approbateur à l'agent (UC17)."""

    URL = '/api/v1/evaluations/copies/{}/avis/'

    def test_l_agent_lit_l_avis_sans_son_auteur(self):
        self.client.force_login(self.agent)
        reponse = self.client.get(self.URL.format(self.copie.pk))
        self.assertEqual(reponse.status_code, 200)
        avis = reponse.json()[0]
        self.assertEqual(avis['commentaire'], 'Correction conforme au barème.')
        self.assertIsNone(avis['approbateur'])
        self.assertIsNone(avis['approbateurDetail'])

    def test_l_evaluateur_voit_la_signature(self):
        self.client.force_login(self.evaluateur)
        reponse = self.client.get(self.URL.format(self.copie.pk))
        avis = reponse.json()[0]
        self.assertEqual(avis['approbateur'], self.approbateur.pk)
        self.assertEqual(
            avis['approbateurDetail']['nomComplet'], self.approbateur.nomComplet,
        )
