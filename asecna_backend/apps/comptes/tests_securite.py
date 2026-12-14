"""
Tests du freinage des tentatives de connexion (voir `securite.py`).

RG12 fait journaliser les échecs ; ces tests vérifient qu'ils sont aussi
comptés, et que le compte se vide quand il le doit.
"""

from __future__ import annotations

import datetime

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from core.test_utils import MOT_DE_PASSE_ESSAI, creer_utilisateur, unite_essai

from .models import JournalConnexion, ResultatConnexion
from .securite import (
    DUREE_VERROU_MINUTES,
    TENTATIVES_MAX_PAR_ADRESSE,
    TENTATIVES_MAX_PAR_COMPTE,
    delai_lisible,
    verrou_connexion,
)



class BaseVerrou(TestCase):
    """Un agent, et de quoi s'acharner sur son mot de passe."""

    @classmethod
    def setUpTestData(cls):
        cls.unite = unite_essai('SEC', 'Unité de sécurité')
        cls.agent = creer_utilisateur(
            'SEC-0001', roles=['agent'], unite=cls.unite,
            identifiant='awa.traore', nom='TRAORE', prenom='Awa',
        )

    def setUp(self):
        self.client = APIClient()

    def essayer(self, motDePasse='faux', identifiant=None):
        return self.client.post(
            reverse('connexion'),
            {
                'identifiant': identifiant or self.agent.identifiant,
                'motDePasse': motDePasse,
            },
            format='json',
        )

    def rater(self, combien, identifiant=None):
        """Épuise `combien` tentatives, en vérifiant qu'aucune n'est bloquée."""
        for rang in range(combien):
            reponse = self.essayer(identifiant=identifiant)
            self.assertEqual(
                reponse.status_code, status.HTTP_401_UNAUTHORIZED,
                f"La tentative {rang + 1} aurait dû être refusée sur le mot de "
                f"passe, pas bloquée (reçu {reponse.status_code}).",
            )


class TestVerrouDeCompte(BaseVerrou):
    """Le plafond par compte, depuis une même machine."""

    def test_les_premieres_tentatives_passent_le_verrou(self):
        """Avant le plafond, c'est le mot de passe qui refuse, pas le verrou."""
        self.rater(TENTATIVES_MAX_PAR_COMPTE - 1)

    def test_le_plafond_atteint_bloque_la_suivante(self):
        self.rater(TENTATIVES_MAX_PAR_COMPTE)
        reponse = self.essayer()
        self.assertEqual(reponse.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(reponse.data['error']['code'], 'trop_de_tentatives')

    def test_le_bon_mot_de_passe_est_refuse_pendant_le_verrou(self):
        """
        Le verrou précède la vérification : sans cela, il suffirait de glisser
        le bon mot de passe entre deux essais pour que la protection ne serve
        à rien.
        """
        self.rater(TENTATIVES_MAX_PAR_COMPTE)
        reponse = self.essayer(motDePasse=MOT_DE_PASSE_ESSAI)
        self.assertEqual(reponse.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_la_reponse_indique_le_delai_a_attendre(self):
        self.rater(TENTATIVES_MAX_PAR_COMPTE)
        reponse = self.essayer()
        self.assertIn('Retry-After', reponse)
        self.assertGreater(int(reponse['Retry-After']), 0)
        self.assertLessEqual(
            int(reponse['Retry-After']), DUREE_VERROU_MINUTES * 60,
        )

    def test_une_tentative_bloquee_est_journalisee(self):
        """UC5 — l'administrateur doit voir qu'on a continué de frapper."""
        self.rater(TENTATIVES_MAX_PAR_COMPTE)
        avant = JournalConnexion.objects.filter(
            resultat=ResultatConnexion.ECHEC,
        ).count()
        self.essayer()
        self.assertEqual(
            JournalConnexion.objects.filter(
                resultat=ResultatConnexion.ECHEC,
            ).count(),
            avant + 1,
        )

    def test_le_verrou_expire(self):
        """Un verrou définitif serait une panne, pas une protection."""
        self.rater(TENTATIVES_MAX_PAR_COMPTE)
        self.assertEqual(
            self.essayer().status_code, status.HTTP_429_TOO_MANY_REQUESTS,
        )

        # On vieillit les échecs au-delà de la fenêtre.
        JournalConnexion.objects.all().update(
            dateHeure=timezone.now() - datetime.timedelta(
                minutes=DUREE_VERROU_MINUTES + 1,
            ),
        )
        reponse = self.essayer(motDePasse=MOT_DE_PASSE_ESSAI)
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

    def test_une_connexion_reussie_solde_les_echecs(self):
        """
        L'agent qui se trompe quatre fois puis entre repart de zéro : sinon,
        deux fautes de frappe aujourd'hui et trois demain le mettraient dehors.
        """
        self.rater(TENTATIVES_MAX_PAR_COMPTE - 1)
        self.assertEqual(
            self.essayer(motDePasse=MOT_DE_PASSE_ESSAI).status_code,
            status.HTTP_200_OK,
        )
        self.client.post(reverse('deconnexion'))

        # Le compteur est reparti de zéro : ces tentatives ne doivent pas
        # buter sur le verrou.
        self.rater(TENTATIVES_MAX_PAR_COMPTE - 1)


class TestVerrouNEstPasUneArme(BaseVerrou):
    """Le verrou ne doit pas servir à priver un agent de son compte."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.autre = creer_utilisateur(
            'SEC-0002', roles=['agent'], unite=cls.unite,
            identifiant='boris.kone', nom='KONE', prenom='Boris',
        )

    def test_une_autre_machine_n_est_pas_verrouillee(self):
        """
        C'est tout l'intérêt du couple (identifiant, adresse) : l'attaquant
        est arrêté sur sa machine, l'agent entre depuis la sienne.
        """
        self.rater(TENTATIVES_MAX_PAR_COMPTE)
        self.assertEqual(
            self.essayer().status_code, status.HTTP_429_TOO_MANY_REQUESTS,
        )

        voisin = APIClient(REMOTE_ADDR='10.0.0.42')
        reponse = voisin.post(
            reverse('connexion'),
            {
                'identifiant': self.agent.identifiant,
                'motDePasse': MOT_DE_PASSE_ESSAI,
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

    def test_un_autre_compte_n_est_pas_verrouille(self):
        """Verrouiller un compte ne verrouille pas le poste pour les autres."""
        self.rater(TENTATIVES_MAX_PAR_COMPTE)
        reponse = self.essayer(
            motDePasse=MOT_DE_PASSE_ESSAI, identifiant=self.autre.identifiant,
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

    def test_le_balayage_d_identifiants_est_arrete(self):
        """
        Le plafond par adresse arrête celui qui change d'identifiant à chaque
        essai pour rester sous le plafond par compte.
        """
        for rang in range(TENTATIVES_MAX_PAR_ADRESSE):
            self.essayer(identifiant=f'inconnu{rang}')
        reponse = self.essayer(
            motDePasse=MOT_DE_PASSE_ESSAI, identifiant=self.autre.identifiant,
        )
        self.assertEqual(reponse.status_code, status.HTTP_429_TOO_MANY_REQUESTS)


class TestCalculDuVerrou(TestCase):
    """La fonction elle-même, hors de toute requête."""

    def test_aucun_echec_ne_verrouille_rien(self):
        self.assertEqual(verrou_connexion('personne', '127.0.0.1'), 0)

    def test_les_echecs_sans_adresse_comptent_ensemble(self):
        """
        Sans `REMOTE_ADDR`, on regroupe plutôt que de retomber sur
        l'identifiant seul : ce serait rouvrir le blocage de compte par un
        tiers.
        """
        for _ in range(TENTATIVES_MAX_PAR_COMPTE):
            JournalConnexion.objects.create(
                utilisateur=None, identifiantSaisi='awa.traore',
                resultat=ResultatConnexion.ECHEC, adresseIP=None,
            )
        self.assertGreater(verrou_connexion('awa.traore', None), 0)
        self.assertEqual(verrou_connexion('awa.traore', '127.0.0.1'), 0)

    def test_la_casse_de_l_identifiant_ne_contourne_pas_le_verrou(self):
        for _ in range(TENTATIVES_MAX_PAR_COMPTE):
            JournalConnexion.objects.create(
                utilisateur=None, identifiantSaisi='awa.traore',
                resultat=ResultatConnexion.ECHEC, adresseIP='127.0.0.1',
            )
        self.assertGreater(verrou_connexion('AWA.TRAORE', '127.0.0.1'), 0)

    def test_delai_lisible(self):
        self.assertEqual(delai_lisible(30), "moins d'une minute")
        self.assertEqual(delai_lisible(60), '1 minute')
        self.assertEqual(delai_lisible(61), '2 minutes')
        self.assertEqual(delai_lisible(15 * 60), '15 minutes')
