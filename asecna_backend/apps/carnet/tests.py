"""
Tests du lot 7 — carnet ARCEP.

Règle couverte : RG10 — un seul carnet par agent, validé par le chef d'unité,
**et tout ajout relance la validation** (figure D8).

Les scénarios T25 et T26 de la section 9 sont repris ici, ainsi que le contrôle
d'accès (ENF2, RG15) et l'édition du carnet validé (EF27).
"""

import datetime

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from core.test_utils import MOT_DE_PASSE_ESSAI, creer_utilisateur, unite_essai

from .models import CarnetARCEP, ElementCarnet


class BaseCarnet(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.unite = unite_essai('CNS', 'Unité CNS')
        cls.autre_unite = unite_essai('TWR', 'Unité TWR')
        cls.agent = creer_utilisateur('AGT-700', roles=['agent'], unite=cls.unite)
        cls.collegue = creer_utilisateur('AGT-701', roles=['agent'], unite=cls.unite)
        cls.chef = creer_utilisateur('CHF-700', roles=['chefUnite'], unite=cls.unite)
        cls.chef_ailleurs = creer_utilisateur(
            'CHF-701', roles=['chefUnite'], unite=cls.autre_unite,
        )
        cls.mentor = creer_utilisateur('MEN-700', roles=['mentor'], unite=cls.unite)
        cls.evaluateur = creer_utilisateur(
            'EVA-700', roles=['evaluateur'], unite=cls.unite,
        )

    def setUp(self):
        self.client = APIClient()
        self.hier = timezone.localdate() - datetime.timedelta(days=1)
        self.avant_hier = timezone.localdate() - datetime.timedelta(days=2)

    def connecter(self, utilisateur):
        reponse = self.client.post(
            reverse('connexion'),
            {'identifiant': utilisateur.identifiant, 'motDePasse': MOT_DE_PASSE_ESSAI},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

    def carnet_garni(self, agent=None, nombre=2):
        """Un carnet avec quelques éléments, prêt à être validé."""
        carnet = CarnetARCEP.pourAgent(agent or self.agent)
        for index in range(nombre):
            carnet.ajouterElement(
                date=self.hier - datetime.timedelta(days=index),
                nature=f'Maintenance préventive {index + 1}',
                description='Intervention conforme aux procédures.',
            )
        carnet.refresh_from_db()
        return carnet


# =============================================================================
# RG10 — un seul carnet par agent
# =============================================================================

class UniciteCarnetTest(BaseCarnet):

    def test_un_seul_carnet_par_agent(self):
        """RG10 — la relation est un OneToOne : un second carnet est refusé."""
        CarnetARCEP.objects.create(agent=self.agent)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                CarnetARCEP.objects.create(agent=self.agent)

    def test_pourAgent_ouvre_puis_retrouve_le_meme_carnet(self):
        premier = CarnetARCEP.pourAgent(self.agent)
        second = CarnetARCEP.pourAgent(self.agent)
        self.assertEqual(premier.pk, second.pk)
        self.assertEqual(CarnetARCEP.objects.filter(agent=self.agent).count(), 1)

    def test_carnet_ouvert_non_valide(self):
        carnet = CarnetARCEP.pourAgent(self.agent)
        self.assertFalse(carnet.valide)
        self.assertIsNone(carnet.dateValidation)
        self.assertIsNone(carnet.chefUnite)
        self.assertEqual(carnet.dateOuverture, timezone.localdate())

    def test_libelle_etat(self):
        carnet = self.carnet_garni()
        self.assertEqual(carnet.libelleEtat, 'Non validé')
        carnet.valider(chefUnite=self.chef)
        self.assertEqual(carnet.libelleEtat, 'Validé')


# =============================================================================
# DS15 — ajouterElement()
# =============================================================================

class AjoutElementTest(BaseCarnet):

    def test_ajouter_element_consigne_la_ligne(self):
        carnet = CarnetARCEP.pourAgent(self.agent)
        element = carnet.ajouterElement(
            date=self.hier, nature='Supervision du réseau AFTN',
            description='Relève de poste à 14h.',
        )
        self.assertEqual(element.carnet, carnet)
        self.assertEqual(element.nature, 'Supervision du réseau AFTN')
        self.assertEqual(carnet.nombreElements, 1)

    def test_elements_du_plus_recent_au_plus_ancien(self):
        """DS16 — getElements() présente les éléments en ordre décroissant."""
        carnet = CarnetARCEP.pourAgent(self.agent)
        carnet.ajouterElement(date=self.avant_hier, nature='Ancien')
        carnet.ajouterElement(date=self.hier, nature='Récent')
        natures = [element.nature for element in carnet.getElements()]
        self.assertEqual(natures, ['Récent', 'Ancien'])

    def test_elements_supprimes_avec_le_carnet(self):
        """Composition — un élément n'existe pas sans son carnet."""
        carnet = self.carnet_garni(nombre=3)
        identifiants = list(carnet.elements.values_list('pk', flat=True))
        carnet.delete()
        self.assertFalse(ElementCarnet.objects.filter(pk__in=identifiants).exists())


# =============================================================================
# RG10 — tout ajout relance la validation (figure D8)
# =============================================================================

class RelanceValidationTest(BaseCarnet):

    def test_validation_par_le_chef_unite(self):
        carnet = self.carnet_garni()
        carnet.valider(chefUnite=self.chef)
        carnet.refresh_from_db()
        self.assertTrue(carnet.valide)
        self.assertEqual(carnet.chefUnite, self.chef)
        self.assertIsNotNone(carnet.dateValidation)

    def test_ajout_apres_validation_relance_la_validation(self):
        """RG10 — cœur de la règle : l'état « Validé » revient à « Non validé »."""
        carnet = self.carnet_garni()
        carnet.valider(chefUnite=self.chef)
        self.assertTrue(carnet.valide)

        carnet.ajouterElement(date=timezone.localdate(), nature='Nouvelle activité')

        carnet.refresh_from_db()
        self.assertFalse(carnet.valide)
        self.assertIsNone(carnet.dateValidation)
        self.assertIsNone(carnet.chefUnite)
        # L'élément est bien consigné : la relance ne l'annule pas.
        self.assertEqual(carnet.nombreElements, 3)

    def test_ajout_avant_validation_ne_change_rien(self):
        carnet = self.carnet_garni()
        self.assertFalse(carnet.valide)
        carnet.ajouterElement(date=timezone.localdate(), nature='Autre activité')
        carnet.refresh_from_db()
        self.assertFalse(carnet.valide)

    def test_revalidation_possible_apres_relance(self):
        carnet = self.carnet_garni()
        carnet.valider(chefUnite=self.chef)
        carnet.ajouterElement(date=timezone.localdate(), nature='Nouvelle activité')
        carnet.refresh_from_db()

        carnet.valider(chefUnite=self.chef)
        carnet.refresh_from_db()
        self.assertTrue(carnet.valide)

    def test_carnet_vide_non_validable(self):
        carnet = CarnetARCEP.pourAgent(self.agent)
        with self.assertRaises(ValidationError):
            carnet.valider(chefUnite=self.chef)

    def test_carnet_deja_valide_non_revalidable(self):
        carnet = self.carnet_garni()
        carnet.valider(chefUnite=self.chef)
        with self.assertRaises(ValidationError):
            carnet.valider(chefUnite=self.chef)


# =============================================================================
# UC23 — Consigner une activité (API)
# =============================================================================

class ApiConsignationTest(BaseCarnet):

    def test_agent_consigne_dans_son_carnet(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('carnet-ajouter-element'),
            {
                'date': self.hier.isoformat(),
                'nature': 'Étalonnage des capteurs météo',
                'description': 'Écarts dans la tolérance.',
                'dureeHeures': '3.5',
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            reponse.data['element']['nature'], 'Étalonnage des capteurs météo',
        )
        self.assertEqual(float(reponse.data['element']['dureeHeures']), 3.5)
        self.assertEqual(reponse.data['carnet']['nombreElements'], 1)
        self.assertFalse(reponse.data['validationRelancee'])

    def test_api_signale_la_relance_de_validation(self):
        """RG10 — l'interface doit pouvoir avertir que le visa est à refaire."""
        carnet = self.carnet_garni()
        carnet.valider(chefUnite=self.chef)

        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('carnet-ajouter-element'),
            {'date': timezone.localdate().isoformat(), 'nature': 'Nouvelle activité'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        self.assertTrue(reponse.data['validationRelancee'])
        self.assertFalse(reponse.data['carnet']['valide'])

    def test_date_future_refusee(self):
        self.connecter(self.agent)
        demain = timezone.localdate() + datetime.timedelta(days=1)
        reponse = self.client.post(
            reverse('carnet-ajouter-element'),
            {'date': demain.isoformat(), 'nature': 'Activité à venir'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)

    def test_nature_obligatoire(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('carnet-ajouter-element'),
            {'date': self.hier.isoformat(), 'nature': '   '},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)

    def test_agent_ne_consigne_pas_dans_le_carnet_d_un_autre(self):
        """RG15 — un agent n'écrit que dans son propre carnet."""
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('carnet-ajouter-element'),
            {
                'date': self.hier.isoformat(), 'nature': 'Activité du collègue',
                'agent': self.collegue.pk,
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(
            CarnetARCEP.objects.filter(agent=self.collegue).exists()
        )

    def test_chef_unite_consigne_pour_un_agent_de_son_unite(self):
        self.connecter(self.chef)
        reponse = self.client.post(
            reverse('carnet-ajouter-element'),
            {
                'date': self.hier.isoformat(), 'nature': 'Relevé contradictoire',
                'agent': self.agent.pk,
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            CarnetARCEP.objects.get(agent=self.agent).nombreElements, 1,
        )

    def test_chef_d_une_autre_unite_refuse(self):
        self.connecter(self.chef_ailleurs)
        reponse = self.client.post(
            reverse('carnet-ajouter-element'),
            {
                'date': self.hier.isoformat(), 'nature': 'Hors unité',
                'agent': self.agent.pk,
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_mon_carnet_ouvre_le_carnet_au_besoin(self):
        self.connecter(self.agent)
        self.assertFalse(CarnetARCEP.objects.filter(agent=self.agent).exists())
        reponse = self.client.get(reverse('carnet-mon-carnet'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(reponse.data['agent'], self.agent.pk)
        self.assertEqual(reponse.data['elements'], [])
        self.assertTrue(CarnetARCEP.objects.filter(agent=self.agent).exists())

    def test_anonyme_refuse(self):
        reponse = self.client.get(reverse('carnet-mon-carnet'))
        self.assertIn(
            reponse.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )


# =============================================================================
# UC24 — Valider le carnet (API)
# =============================================================================

class ApiValidationTest(BaseCarnet):

    def test_chef_unite_valide_le_carnet(self):
        carnet = self.carnet_garni()
        self.connecter(self.chef)
        reponse = self.client.post(
            reverse('carnet-valider', args=[carnet.pk]), {}, format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertTrue(reponse.data['valide'])
        self.assertEqual(reponse.data['chefUniteDetail']['matricule'], 'CHF-700')
        carnet.refresh_from_db()
        self.assertTrue(carnet.valide)

    def test_agent_ne_valide_pas_son_carnet(self):
        """ENF2 — la validation est réservée au chef d'unité."""
        carnet = self.carnet_garni()
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('carnet-valider', args=[carnet.pk]), {}, format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)
        carnet.refresh_from_db()
        self.assertFalse(carnet.valide)

    def test_evaluateur_ne_valide_pas(self):
        carnet = self.carnet_garni()
        self.connecter(self.evaluateur)
        reponse = self.client.post(
            reverse('carnet-valider', args=[carnet.pk]), {}, format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_chef_d_une_autre_unite_ne_valide_pas(self):
        carnet = self.carnet_garni()
        self.connecter(self.chef_ailleurs)
        reponse = self.client.post(
            reverse('carnet-valider', args=[carnet.pk]), {}, format='json',
        )
        # Le carnet est hors de son périmètre : il ne figure pas dans sa liste.
        self.assertIn(
            reponse.status_code,
            (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND),
        )
        carnet.refresh_from_db()
        self.assertFalse(carnet.valide)

    def test_carnet_vide_refuse_a_la_validation(self):
        carnet = CarnetARCEP.pourAgent(self.agent)
        self.connecter(self.chef)
        reponse = self.client.post(
            reverse('carnet-valider', args=[carnet.pk]), {}, format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(reponse.data['error']['code'], 'validation_refusee')

    def test_chef_unite_voit_les_carnets_de_son_unite(self):
        self.carnet_garni(self.agent)
        self.carnet_garni(self.collegue)
        self.connecter(self.chef)
        reponse = self.client.get(reverse('carnet-list'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        matricules = {
            ligne['agentDetail']['matricule']
            for ligne in reponse.data.get('results', reponse.data)
        }
        self.assertEqual(matricules, {'AGT-700', 'AGT-701'})

    def test_agent_ne_voit_que_son_carnet(self):
        """RG15 — l'agent n'accède qu'à ses propres données."""
        self.carnet_garni(self.agent)
        self.carnet_garni(self.collegue)
        self.connecter(self.agent)
        reponse = self.client.get(reverse('carnet-list'))
        lignes = reponse.data.get('results', reponse.data)
        self.assertEqual(len(lignes), 1)
        self.assertEqual(lignes[0]['agentDetail']['matricule'], 'AGT-700')

    def test_elements_et_contenu_accessibles_au_chef(self):
        carnet = self.carnet_garni(nombre=3)
        self.connecter(self.chef)

        elements = self.client.get(reverse('carnet-elements', args=[carnet.pk]))
        self.assertEqual(elements.status_code, status.HTTP_200_OK)
        self.assertEqual(elements.data['count'], 3)

        contenu = self.client.get(reverse('carnet-contenu', args=[carnet.pk]))
        self.assertEqual(contenu.status_code, status.HTTP_200_OK)
        self.assertEqual(contenu.data['nombreElements'], 3)
        self.assertEqual(len(contenu.data['elements']), 3)


# =============================================================================
# Téléchargement du carnet validé (UC24, EF27)
# =============================================================================

class TelechargementCarnetTest(BaseCarnet):

    def test_carnet_non_valide_non_telechargeable(self):
        carnet = self.carnet_garni()
        self.assertFalse(carnet.televersable)
        self.connecter(self.agent)
        reponse = self.client.get(reverse('carnet-telecharger', args=[carnet.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(reponse.data['error']['code'], 'carnet_non_valide')

    def test_carnet_valide_telechargeable(self):
        carnet = self.carnet_garni(nombre=4)
        carnet.valider(chefUnite=self.chef)
        self.assertTrue(carnet.televersable)

        self.connecter(self.agent)
        reponse = self.client.get(reverse('carnet-telecharger', args=[carnet.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertEqual(reponse['Content-Type'], 'application/pdf')
        self.assertIn('attachment', reponse['Content-Disposition'])
        contenu = b''.join(reponse.streaming_content)
        self.assertTrue(contenu.startswith(b'%PDF'))
        self.assertGreater(len(contenu), 1000)

    def test_pdf_comporte_un_espace_de_signature(self):
        """
        EF27 — le carnet édité se termine par un espace de signature.

        Le bloc est **insécable** : la qualité du signataire, le blanc et le
        trait restent sur la même page. Il est donc rendu dans un
        `KeepTogether`, et c'est son contenu qu'on inspecte.
        """
        from core.pdf import espace_signature, styles

        elements = espace_signature(
            styles(), intitule="Visa du chef d'unité",
            qualite="Le Chef de l'unité QIP",
        )
        self.assertEqual(len(elements), 1, 'le bloc doit être insécable')

        contenu = elements[0]._content
        cadres = [element for element in contenu if hasattr(element, '_cellvalues')]
        self.assertEqual(len(cadres), 1)

        # Trois lignes : la qualité, le blanc à signer, le trait.
        cellules = cadres[0]._cellvalues
        self.assertEqual(len(cellules), 3)
        textes = ' '.join(
            getattr(cellule[0], 'text', str(cellule[0])) for cellule in cellules
        )
        self.assertIn("Le Chef de l'unité QIP", textes)
        self.assertIn('Signature et cachet', textes)

    def test_pdf_cite_l_agent_et_le_chef_unite(self):
        from .canevas import contenu_carnet

        carnet = self.carnet_garni()
        carnet.valider(chefUnite=self.chef)
        contenu = contenu_carnet(carnet)
        self.assertEqual(contenu['agent']['matricule'], 'AGT-700')
        self.assertEqual(contenu['chefUnite']['matricule'], 'CHF-700')
        self.assertTrue(contenu['valide'])


# =============================================================================
# Correction d'une saisie
# =============================================================================

class CorrectionElementTest(BaseCarnet):

    def test_agent_corrige_un_element_non_vise(self):
        carnet = self.carnet_garni()
        element = carnet.getElements().first()
        self.connecter(self.agent)
        reponse = self.client.patch(
            reverse('element-carnet-detail', args=[element.pk]),
            {'description': 'Description corrigée.'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        element.refresh_from_db()
        self.assertEqual(element.description, 'Description corrigée.')

    def test_element_d_un_carnet_valide_non_modifiable(self):
        carnet = self.carnet_garni()
        carnet.valider(chefUnite=self.chef)
        element = carnet.getElements().first()

        self.connecter(self.agent)
        reponse = self.client.patch(
            reverse('element-carnet-detail', args=[element.pk]),
            {'description': 'Tentative après visa.'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(reponse.data['error']['code'], 'carnet_valide')

    def test_element_d_un_carnet_valide_non_supprimable(self):
        carnet = self.carnet_garni()
        carnet.valider(chefUnite=self.chef)
        element = carnet.getElements().first()

        self.connecter(self.agent)
        reponse = self.client.delete(
            reverse('element-carnet-detail', args=[element.pk]),
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(ElementCarnet.objects.filter(pk=element.pk).exists())

    def test_agent_ne_corrige_pas_l_element_d_un_autre(self):
        carnet = self.carnet_garni(self.collegue)
        element = carnet.getElements().first()
        self.connecter(self.agent)
        reponse = self.client.patch(
            reverse('element-carnet-detail', args=[element.pk]),
            {'description': 'Intrusion.'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_404_NOT_FOUND)


# =============================================================================
# Scénarios d'acceptation T25 et T26 (section 9)
# =============================================================================

class ScenariosAcceptationTest(BaseCarnet):

    def test_T25_agent_consigne_puis_chef_valide(self):
        """
        T25 — l'agent consigne une activité, le chef d'unité valide le carnet,
        le carnet devient téléchargeable.
        """
        self.connecter(self.agent)
        ajout = self.client.post(
            reverse('carnet-ajouter-element'),
            {
                'date': self.hier.isoformat(),
                'nature': 'Maintenance préventive VOR/DME',
                'description': 'Intervention conforme aux procédures.',
                'dureeHeures': '4.5',
            },
            format='json',
        )
        self.assertEqual(ajout.status_code, status.HTTP_201_CREATED)
        identifiant = ajout.data['carnet']['id']
        self.assertFalse(ajout.data['carnet']['televersable'])

        self.client.post(reverse('deconnexion'))
        self.connecter(self.chef)
        validation = self.client.post(
            reverse('carnet-valider', args=[identifiant]), {}, format='json',
        )
        self.assertEqual(validation.status_code, status.HTTP_200_OK)
        self.assertTrue(validation.data['valide'])
        self.assertTrue(validation.data['televersable'])

        self.client.post(reverse('deconnexion'))
        self.connecter(self.agent)
        edition = self.client.get(reverse('carnet-telecharger', args=[identifiant]))
        self.assertEqual(edition.status_code, status.HTTP_200_OK)
        self.assertTrue(b''.join(edition.streaming_content).startswith(b'%PDF'))

    def test_T26_ajout_apres_validation_relance_le_visa(self):
        """
        T26 — RG10 : après validation, l'agent consigne une nouvelle activité ;
        le carnet repasse « non validé » et n'est plus téléchargeable jusqu'au
        nouveau visa du chef d'unité.
        """
        carnet = self.carnet_garni()
        carnet.valider(chefUnite=self.chef)

        self.connecter(self.agent)
        ajout = self.client.post(
            reverse('carnet-ajouter-element'),
            {'date': timezone.localdate().isoformat(), 'nature': 'Supervision AFTN'},
            format='json',
        )
        self.assertEqual(ajout.status_code, status.HTTP_201_CREATED)
        self.assertTrue(ajout.data['validationRelancee'])
        self.assertFalse(ajout.data['carnet']['valide'])

        refus = self.client.get(reverse('carnet-telecharger', args=[carnet.pk]))
        self.assertEqual(refus.status_code, status.HTTP_403_FORBIDDEN)

        self.client.post(reverse('deconnexion'))
        self.connecter(self.chef)
        nouveau_visa = self.client.post(
            reverse('carnet-valider', args=[carnet.pk]), {}, format='json',
        )
        self.assertEqual(nouveau_visa.status_code, status.HTTP_200_OK)
        self.assertTrue(nouveau_visa.data['valide'])
        self.assertEqual(len(nouveau_visa.data['elements']), 3)
