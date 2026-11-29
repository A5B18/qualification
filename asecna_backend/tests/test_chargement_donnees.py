"""
Chargement d'un fichier de donnees — les signaux se retirent.

Django envoie `pre_save` et `post_save` avec `raw=True` pendant `loaddata` :
la base est remplie a partir d'un instantane serialise, elle n'est pas dans
un etat coherent, et la documentation demande qu'un recepteur n'interroge ni
ne modifie d'autres enregistrements a ce moment.

Le signal qui cree le carnet ARCEP a la qualification ne le verifiait pas.
Recharger un export contenant a la fois les profils d'agents qualifies et
leurs carnets echouait donc : le signal fabriquait un carnet pour chaque
profil deserialise, puis le carnet de l'export arrivait sur la contrainte
« un carnet par agent ». C'est le chemin de transfert documente dans le
README (passage de SQLite a PostgreSQL), et celui de tout export recharge.

Le cycle est reproduit tel quel — serialiser, vider, recharger — plutot
qu'ecrit a la main : un fichier de donnees redige dans le test vieillirait
au premier champ ajoute a un modele.
"""

import datetime
import tempfile
from pathlib import Path

from django.core.management import call_command
from django.core import serializers
from django.test import TestCase

from apps.accounts.models import AgentProfile, AgentStatus, User
from apps.arcep.models import ARCEPBook
from apps.units.models import Unit


class ExportRechargeTest(TestCase):
    """Un export qui porte deja les carnets ne doit pas en voir surgir."""

    def setUp(self):
        self.unit = Unit.objects.create(
            code='TRF', name='Transfert', unit_type='ACC',
            location='Dakar', country='SN',
        )
        self.user = User.objects.create_user(
            matricule='ASE-9000-0001', email='transfert@asecna.org',
            first_name='Ame', last_name='Transferee', password='x',
        )
        # Agent qualifie : le signal lui donne son carnet, comme en service.
        self.profil = AgentProfile.objects.create(
            user=self.user, unit=self.unit, status=AgentStatus.QUALIFIED,
            hire_date=datetime.date(2019, 4, 2),
            qualification_date=datetime.date(2021, 9, 15),
        )
        self.carnet_initial = ARCEPBook.objects.get(agent=self.user)

    def exporter(self, objets):
        """Serialise les objets donnes et rend le chemin du fichier."""
        chemin = Path(tempfile.mkdtemp()) / 'export.json'
        chemin.write_text(
            serializers.serialize('json', objets, indent=1),
            encoding='utf-8',
        )
        return str(chemin)

    def vider(self):
        """Efface ce que l'export vient de capturer."""
        ARCEPBook.objects.all().delete()
        AgentProfile.objects.all().delete()
        User.objects.all().delete()
        Unit.objects.all().delete()

    def test_un_export_portant_profils_et_carnets_se_recharge(self):
        fichier = self.exporter(
            [self.unit, self.user, self.profil, self.carnet_initial]
        )
        cle_attendue = self.carnet_initial.pk
        self.vider()

        call_command('loaddata', fichier, verbosity=0)

        carnets = ARCEPBook.objects.all()
        self.assertEqual(carnets.count(), 1, 'le signal a ajoute un second carnet')
        self.assertEqual(
            carnets.first().pk, cle_attendue,
            "la cle de l'export n'a pas ete conservee",
        )

    def test_un_export_sans_carnet_n_en_fabrique_pas(self):
        """Le chargement reinstalle ce que le fichier contient, rien de plus.

        Un profil qualifie sans son carnet est un export partiel. Le signal
        ne doit pas combler le trou pendant la deserialisation : le carnet
        aurait alors une autre cle que celle attendue par la suite du
        fichier, et les entrees du releve tomberaient a cote.
        """
        fichier = self.exporter([self.unit, self.user, self.profil])
        self.vider()

        call_command('loaddata', fichier, verbosity=0)

        self.assertEqual(AgentProfile.objects.count(), 1)
        self.assertFalse(ARCEPBook.objects.exists())


class RegleMetierHorsChargementTest(TestCase):
    """Le garde-fou ne desarme pas la regle metier elle-meme."""

    @classmethod
    def setUpTestData(cls):
        cls.unit = Unit.objects.create(
            code='DKR', name='Dakar', unit_type='ACC',
            location='Dakar', country='SN',
        )

    def setUp(self):
        self.user = User.objects.create_user(
            matricule='ASE-9000-0002', email='regle@asecna.org',
            first_name='Regle', last_name='Metier', password='x',
        )

    def test_le_passage_a_qualifie_cree_le_carnet(self):
        profil = AgentProfile.objects.create(
            user=self.user, unit=self.unit, status=AgentStatus.NEW,
            hire_date=datetime.date(2019, 4, 2),
        )
        self.assertFalse(ARCEPBook.objects.filter(agent=self.user).exists())

        profil.status = AgentStatus.QUALIFIED
        profil.save()

        self.assertTrue(ARCEPBook.objects.filter(agent=self.user).exists())

    def test_un_agent_qualifie_des_sa_creation_recoit_son_carnet(self):
        AgentProfile.objects.create(
            user=self.user, unit=self.unit, status=AgentStatus.QUALIFIED,
            hire_date=datetime.date(2019, 4, 2),
        )
        self.assertTrue(ARCEPBook.objects.filter(agent=self.user).exists())
