"""
Verrous sur le paramétrage de l'application.

Un paramètre qui ne change rien est pire qu'une constante : l'administrateur
croit avoir réglé l'application, et le comportement reste celui du code. Ces
tests vérifient donc moins l'écran que **l'effet** du réglage sur les règles —
le seuil de réussite, la durée de la période d'essai, la taille des fichiers.
"""

from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from core import constantes, parametres as parametrage
from core.validators import valider_taille_fichier

from .models import (
    JournalAction,
    LibelleRole,
    Parametre,
    Role,
    Unite,
    Utilisateur,
)

URL = '/api/v1/comptes/parametres/'


def _utilisateur(identifiant, matricule, unite, role=None):
    compte = Utilisateur.objects.create_user(
        identifiant=identifiant, email=f'{identifiant}@exemple.test',
        password='MotDePasse1!', matricule=matricule,
        nom='TRAORÉ', prenom=identifiant.capitalize(), unite=unite,
    )
    if role:
        compte.roles.add(Role.objects.get_or_create(libelle=role)[0])
    return compte


class TestValeursParDefaut(TestCase):
    """Table vide : l'application se comporte comme avant le paramétrage."""

    def test_sans_reglage_la_valeur_est_la_constante(self):
        self.assertEqual(
            parametrage.valeur('seuilReussite'), constantes.SEUIL_REUSSITE,
        )
        self.assertEqual(
            parametrage.valeur('dureePeriodeEssaiMois'),
            constantes.DUREE_PERIODE_ESSAI_MOIS,
        )

    def test_aucune_ligne_n_est_creee_tant_qu_on_ne_regle_rien(self):
        parametrage.tous()
        self.assertEqual(Parametre.objects.count(), 0)

    def test_une_cle_inconnue_est_refusee(self):
        with self.assertRaises(parametrage.CleInconnue):
            parametrage.valeur('seuilInvente')


class TestBornes(TestCase):
    """Les garde-fous contre la faute de frappe."""

    def test_un_seuil_hors_bornes_est_refuse(self):
        with self.assertRaises(ValidationError):
            parametrage.definir('seuilReussite', '150')
        with self.assertRaises(ValidationError):
            parametrage.definir('seuilReussite', '0')

    def test_une_duree_decimale_est_refusee(self):
        """Trois mois et demi de période d'essai n'ont pas de sens ici."""
        with self.assertRaises(ValidationError):
            parametrage.definir('dureePeriodeEssaiMois', '3,5')

    def test_un_texte_est_refuse(self):
        with self.assertRaises(ValidationError):
            parametrage.definir('seuilReussite', 'soixante-dix')

    def test_la_virgule_est_acceptee_comme_separateur(self):
        """Une saisie française : « 72,5 » et non « 72.5 »."""
        self.assertEqual(
            parametrage.definir('seuilReussite', '72,5'), Decimal('72.5'),
        )

    def test_un_reglage_refuse_n_ecrit_rien(self):
        with self.assertRaises(ValidationError):
            parametrage.definir('seuilReussite', '150')
        self.assertEqual(Parametre.objects.count(), 0)


class TestEffetDuReglage(TestCase):
    """Un paramètre réglé doit changer le comportement, pas seulement l'écran."""

    def test_le_seuil_regle_decide_de_la_reussite(self):
        self.assertTrue(constantes.est_reussi(Decimal('70')))
        self.assertFalse(constantes.est_reussi(Decimal('65')))

        parametrage.definir('seuilReussite', '60')
        self.assertTrue(constantes.est_reussi(Decimal('65')))

        parametrage.definir('seuilReussite', '80')
        self.assertFalse(constantes.est_reussi(Decimal('75')))

    def test_la_duree_reglee_decale_la_fin_de_periode_d_essai(self):
        from apps.parcours.models import PeriodeEssai

        unite = Unite.objects.create(code='QIP', libelle='Unité QIP')
        agent = _utilisateur('agent.param', 'QIP-PAR-0001', unite)

        parametrage.definir('dureePeriodeEssaiMois', '6')
        essai = PeriodeEssai.objects.create(
            agent=agent, dateDebut=date(2026, 1, 15),
        )
        self.assertEqual(essai.dateFin, date(2026, 7, 15))

    def test_le_delai_regle_decale_la_date_d_evaluation_prevue(self):
        from apps.parcours.models import PeriodeEssai

        unite = Unite.objects.create(code='QIP', libelle='Unité QIP')
        agent = _utilisateur('agent.delai', 'QIP-PAR-0002', unite)
        essai = PeriodeEssai.objects.create(
            agent=agent, dateDebut=date(2026, 1, 15),
        )

        parametrage.definir('delaiEvaluationEssaiJours', '30')
        self.assertEqual(
            essai.dateEvaluationPrevue, essai.dateFin - timedelta(days=30),
        )

    def test_la_taille_reglee_s_applique_au_depot(self):
        petit = SimpleUploadedFile('note.txt', b'x' * (2 * 1024 * 1024))
        valider_taille_fichier(petit)       # 2 Mo passent sous la limite de 5

        parametrage.definir('tailleMaxFichierMo', '1')
        with self.assertRaises(ValidationError):
            valider_taille_fichier(
                SimpleUploadedFile('note.txt', b'x' * (2 * 1024 * 1024)),
            )

    def test_reinitialiser_rend_la_valeur_par_defaut(self):
        parametrage.definir('seuilReussite', '90')
        self.assertEqual(parametrage.valeur('seuilReussite'), Decimal('90'))

        parametrage.reinitialiser('seuilReussite')
        self.assertEqual(
            parametrage.valeur('seuilReussite'), constantes.SEUIL_REUSSITE,
        )
        self.assertEqual(Parametre.objects.count(), 0)


class TestApi(TestCase):
    """L'écran passe par l'API : c'est là que la réservation s'applique."""

    @classmethod
    def setUpTestData(cls):
        unite = Unite.objects.create(code='QIP', libelle='Unité QIP')
        cls.administrateur = _utilisateur(
            'admin.param', 'QIP-PAR-0010', unite, LibelleRole.ADMINISTRATEUR,
        )
        cls.agent = _utilisateur('simple.param', 'QIP-PAR-0011', unite)

    def test_un_agent_ne_lit_pas_le_parametrage(self):
        self.client.force_login(self.agent)
        self.assertEqual(self.client.get(URL).status_code, 403)

    def test_un_agent_ne_regle_rien(self):
        self.client.force_login(self.agent)
        reponse = self.client.put(
            URL, {'parametres': {'seuilReussite': '50'}},
            content_type='application/json',
        )
        self.assertEqual(reponse.status_code, 403)
        self.assertEqual(Parametre.objects.count(), 0)

    def test_l_administrateur_lit_le_catalogue_complet(self):
        self.client.force_login(self.administrateur)
        reponse = self.client.get(URL)
        self.assertEqual(reponse.status_code, 200)
        resultats = reponse.json()['resultats']
        self.assertEqual(len(resultats), len(parametrage.CATALOGUE))
        self.assertTrue(all(not p['personnalise'] for p in resultats))

    def test_l_administrateur_regle_et_l_auteur_est_retenu(self):
        self.client.force_login(self.administrateur)
        reponse = self.client.put(
            URL, {'parametres': {'seuilReussite': '75'}},
            content_type='application/json',
        )
        self.assertEqual(reponse.status_code, 200)

        ligne = Parametre.objects.get(cle='seuilReussite')
        self.assertEqual(ligne.valeur, '75')
        self.assertEqual(ligne.modifiePar, self.administrateur)

        regle = next(
            p for p in reponse.json()['resultats'] if p['cle'] == 'seuilReussite'
        )
        self.assertTrue(regle['personnalise'])
        self.assertEqual(regle['modifiePar'], self.administrateur.nomComplet)

    def test_un_lot_invalide_n_applique_aucun_de_ses_reglages(self):
        """Sinon le paramétrage resterait à moitié appliqué, sans le dire."""
        self.client.force_login(self.administrateur)
        reponse = self.client.put(
            URL,
            {'parametres': {'seuilReussite': '75', 'alerteMaintienMois': '999'}},
            content_type='application/json',
        )
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('alerteMaintienMois', reponse.json()['error']['details'])
        self.assertEqual(Parametre.objects.count(), 0)

    def test_une_cle_inconnue_est_signalee(self):
        self.client.force_login(self.administrateur)
        reponse = self.client.put(
            URL, {'parametres': {'seuilInvente': '12'}},
            content_type='application/json',
        )
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('seuilInvente', reponse.json()['error']['details'])

    def test_le_reglage_est_trace_au_journal(self):
        """
        Qui a changé quoi, et quand. La ligne `Parametre` retient le dernier
        auteur ; le journal retient **chaque** appel, y compris ceux qui ont
        été ensuite écrasés.
        """
        self.client.force_login(self.administrateur)
        self.client.put(
            URL, {'parametres': {'seuilReussite': '75'}},
            content_type='application/json',
        )

        trace = JournalAction.objects.filter(chemin__contains='parametres').first()
        self.assertIsNotNone(trace, "Le réglage doit laisser une trace.")
        self.assertEqual(trace.methode, 'PUT')
        self.assertEqual(trace.utilisateur, self.administrateur)
        self.assertEqual(trace.donnees, {'parametres': {'seuilReussite': '75'}})

    def test_l_administrateur_retablit_une_valeur_par_defaut(self):
        self.client.force_login(self.administrateur)
        self.client.put(
            URL, {'parametres': {'seuilReussite': '75'}},
            content_type='application/json',
        )
        reponse = self.client.delete(f'{URL}?cle=seuilReussite')
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(Parametre.objects.count(), 0)
