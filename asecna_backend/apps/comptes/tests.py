"""
Tests du lot 1 — application « comptes ».

Règles couvertes : RG12 (journalisation des connexions), RG13 (une seule unité
par agent), RG15 (un agent n'accède qu'à ses propres données), RG22 (cumul de
rôles) et ENF2 (contrôle d'accès par rôle).

Les règles sont vérifiées **au niveau de l'API**, comme le demande le dossier.
Les scénarios T1 à T5 de la section 9 (tests d'acceptation) sont repris ici
sous forme automatisée.
"""

from django.db.utils import IntegrityError
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from .models import (
    JournalConnexion,
    LibelleRole,
    ResultatConnexion,
    Role,
    Unite,
    Utilisateur,
)

MOT_DE_PASSE = 'MotDePasse2026!'


class BaseComptes(TestCase):
    """Jeu d'essai commun : deux unités et quelques comptes."""

    @classmethod
    def setUpTestData(cls):
        for libelle in LibelleRole.values:
            Role.objects.get_or_create(libelle=libelle)

        cls.unite = Unite.objects.create(code='QIP', libelle='Unité QIP')
        cls.autreUnite = Unite.objects.create(code='MIR', libelle='Service MIRE-I')

        cls.administrateur = cls.creerUtilisateur(
            'admin', 'ADM-001', ['administrateur'],
        )
        cls.agent = cls.creerUtilisateur('agent1', 'AGT-001', ['agent'])
        cls.autreAgent = cls.creerUtilisateur('agent2', 'AGT-002', ['agent'])
        # RG22 — un utilisateur cumulant deux rôles.
        cls.agentMentor = cls.creerUtilisateur(
            'mentor1', 'MEN-001', ['agent', 'mentor'],
        )

    @classmethod
    def creerUtilisateur(cls, identifiant, matricule, roles, unite=None, actif=True):
        utilisateur = Utilisateur.objects.create_user(
            identifiant=identifiant,
            email=f'{identifiant}@qip.local',
            password=MOT_DE_PASSE,
            matricule=matricule,
            nom=identifiant.upper(),
            prenom='Essai',
            unite=unite or cls.unite,
            actif=actif,
        )
        utilisateur.attribuerRoles(roles)
        return utilisateur

    def setUp(self):
        self.client = APIClient()

    def connecter(self, utilisateur):
        """Ouvre une session pour cet utilisateur."""
        reponse = self.client.post(
            reverse('connexion'),
            {'identifiant': utilisateur.identifiant, 'motDePasse': MOT_DE_PASSE},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        return reponse


# =============================================================================
# UC1 — S'authentifier (tests d'acceptation T1, T2, T3)
# =============================================================================

class TestAuthentification(BaseComptes):
    """UC1 et RG12."""

    def test_t1_mot_de_passe_errone_refuse(self):
        """T1 — connexion avec un mot de passe erroné : message d'erreur, pas d'accès."""
        reponse = self.client.post(
            reverse('connexion'),
            {'identifiant': self.agent.identifiant, 'motDePasse': 'mauvais'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(reponse.data['error']['code'], 'identifiants_invalides')
        # Aucune session ouverte : /moi/ reste inaccessible.
        self.assertEqual(
            self.client.get(reverse('moi')).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_t2_compte_desactive_refuse(self):
        """T2 — un compte désactivé ne peut pas se connecter (UC1, réponse P2)."""
        desactive = self.creerUtilisateur(
            'inactif', 'INA-001', ['agent'], actif=False,
        )
        reponse = self.client.post(
            reverse('connexion'),
            {'identifiant': desactive.identifiant, 'motDePasse': MOT_DE_PASSE},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(reponse.data['error']['code'], 'compte_desactive')

    def test_t3_connexion_reussie_journalisee(self):
        """T3 — RG12 : une connexion réussie ajoute une ligne au journal."""
        avant = JournalConnexion.objects.count()
        self.connecter(self.agent)
        self.assertEqual(JournalConnexion.objects.count(), avant + 1)

        trace = JournalConnexion.objects.latest('dateHeure')
        self.assertEqual(trace.utilisateur, self.agent)
        self.assertEqual(trace.resultat, ResultatConnexion.SUCCES)

    def test_rg12_echec_de_connexion_journalise(self):
        """RG12 — une tentative échouée est également tracée."""
        avant = JournalConnexion.objects.filter(resultat=ResultatConnexion.ECHEC).count()
        self.client.post(
            reverse('connexion'),
            {'identifiant': self.agent.identifiant, 'motDePasse': 'mauvais'},
            format='json',
        )
        apres = JournalConnexion.objects.filter(resultat=ResultatConnexion.ECHEC).count()
        self.assertEqual(apres, avant + 1)

    def test_deconnexion_ferme_la_session(self):
        self.connecter(self.agent)
        self.assertEqual(self.client.get(reverse('moi')).status_code, status.HTTP_200_OK)
        self.client.post(reverse('deconnexion'))
        self.assertEqual(
            self.client.get(reverse('moi')).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_verifier_identifiants_refuse_un_compte_desactive(self):
        """L'opération du diagramme de classes refuse un compte désactivé."""
        self.agent.actif = False
        self.assertFalse(
            self.agent.verifierIdentifiants(self.agent.identifiant, MOT_DE_PASSE)
        )


# =============================================================================
# RG22 — cumul de rôles (test d'acceptation T5)
# =============================================================================

class TestCumulDeRoles(BaseComptes):
    """RG22."""

    def test_rg22_un_utilisateur_peut_cumuler_plusieurs_roles(self):
        roles = self.agentMentor.getRoles()
        self.assertCountEqual(roles, ['agent', 'mentor'])
        self.assertTrue(self.agentMentor.aRole('agent'))
        self.assertTrue(self.agentMentor.aRole('mentor'))

    def test_t5_tableau_de_bord_affiche_un_bloc_par_role(self):
        """T5 — un utilisateur agent et mentor voit les deux blocs."""
        self.connecter(self.agentMentor)
        reponse = self.client.get(reverse('tableau-de-bord'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

        roles_affiches = {bloc['role'] for bloc in reponse.data['blocs']}
        self.assertSetEqual(roles_affiches, {'agent', 'mentor'})

    def test_rg22_attribuer_roles_revoque_les_roles_retires(self):
        """Un rôle retiré est désactivé, pas supprimé (ENF3)."""
        self.agentMentor.attribuerRoles(['agent'])
        self.assertCountEqual(self.agentMentor.getRoles(), ['agent'])
        # L'attribution révoquée est conservée pour la traçabilité.
        self.assertTrue(
            self.agentMentor.attributions.filter(
                role__libelle='mentor', active=False,
            ).exists()
        )

    def test_rg22_au_moins_un_role_est_obligatoire(self):
        from django.core.exceptions import ValidationError

        with self.assertRaises(ValidationError):
            self.agent.attribuerRoles([])


# =============================================================================
# RG13 — un agent appartient à une seule unité
# =============================================================================

class TestUniteUnique(BaseComptes):
    """RG13."""

    def test_rg13_unite_obligatoire_a_la_creation(self):
        """Sans unité, la création est refusée."""
        with self.assertRaises(ValueError):
            Utilisateur.objects.create_user(
                identifiant='sansunite',
                email='sansunite@qip.local',
                password=MOT_DE_PASSE,
                matricule='SAN-001',
                nom='SANS', prenom='Unité',
            )

    def test_rg13_la_colonne_unite_est_non_nulle(self):
        """La contrainte est portée par la base, pas seulement par le code."""
        champ = Utilisateur._meta.get_field('unite')
        self.assertFalse(champ.null)

    def test_rg13_un_agent_na_quune_seule_unite(self):
        """L'attribut est une clé étrangère simple : un agent ne peut en cumuler."""
        self.assertEqual(self.agent.unite, self.unite)
        self.agent.unite = self.autreUnite
        self.agent.save(update_fields=['unite'])
        self.agent.refresh_from_db()
        self.assertEqual(self.agent.unite, self.autreUnite)

    def test_rg13_unite_protegee_contre_la_suppression(self):
        """Supprimer une unité affectée est refusé par l'API."""
        self.connecter(self.administrateur)
        reponse = self.client.delete(
            reverse('unite-detail', args=[self.unite.pk])
        )
        self.assertEqual(reponse.status_code, status.HTTP_409_CONFLICT)


# =============================================================================
# ENF2 — contrôle d'accès par rôle (test d'acceptation T4)
# =============================================================================

class TestControleAccesParRole(BaseComptes):
    """ENF2."""

    def test_t4_un_agent_sur_un_ecran_administrateur_est_refuse(self):
        """T4 — un agent qui ouvre l'URL du journal reçoit un refus."""
        self.connecter(self.agent)
        reponse = self.client.get(reverse('journal-connexion-list'))
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_enf2_administrateur_accede_au_journal(self):
        self.connecter(self.administrateur)
        reponse = self.client.get(reverse('journal-connexion-list'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

    def test_enf2_un_agent_ne_peut_pas_creer_de_compte(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('utilisateur-list'),
            {
                'matricule': 'NEW-001', 'identifiant': 'nouveau',
                'nom': 'NOUVEAU', 'prenom': 'Essai',
                'email': 'nouveau@qip.local', 'unite': self.unite.pk,
                'roles': ['agent'],
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_enf2_un_agent_ne_peut_pas_creer_dunite(self):
        self.connecter(self.agent)
        reponse = self.client.post(
            reverse('unite-list'), {'code': 'XXX', 'libelle': 'Test'}, format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_enf2_sans_session_tout_est_refuse(self):
        for nom in ('utilisateur-list', 'unite-list', 'journal-connexion-list'):
            with self.subTest(route=nom):
                self.assertEqual(
                    self.client.get(reverse(nom)).status_code,
                    status.HTTP_403_FORBIDDEN,
                )

    def test_enf2_role_abstrait_approbateur(self):
        """Chef d'unité et responsable héritent des droits d'approbateur."""
        chef = self.creerUtilisateur('chef1', 'CHF-001', ['chefUnite'])
        responsable = self.creerUtilisateur('resp1', 'RSP-001', ['responsable'])
        self.assertTrue(chef.estApprobateur)
        self.assertTrue(responsable.estApprobateur)
        self.assertFalse(self.agent.estApprobateur)


# =============================================================================
# RG15 — un agent n'accède qu'à ses propres données
# =============================================================================

class TestCloisonnementDesDonnees(BaseComptes):
    """RG15."""

    def test_rg15_un_agent_ne_voit_que_sa_propre_fiche(self):
        self.connecter(self.agent)
        reponse = self.client.get(reverse('utilisateur-list'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

        resultats = reponse.data['results'] if 'results' in reponse.data else reponse.data
        self.assertEqual(len(resultats), 1)
        self.assertEqual(resultats[0]['matricule'], self.agent.matricule)

    def test_rg15_un_agent_ne_peut_pas_ouvrir_la_fiche_dun_autre(self):
        self.connecter(self.agent)
        reponse = self.client.get(
            reverse('utilisateur-detail', args=[self.autreAgent.pk])
        )
        self.assertEqual(reponse.status_code, status.HTTP_404_NOT_FOUND)

    def test_le_chef_dunite_voit_les_agents_de_son_unite(self):
        """
        Section 3 — le chef d'unité gère « les agents de son unité ». Il doit
        donc pouvoir les lister, sans voir ceux des autres unités (RG15).
        """
        chef = self.creerUtilisateur('chef2', 'CHF-002', ['chefUnite'])
        ailleurs = self.creerUtilisateur(
            'agent3', 'AGT-003', ['agent'], unite=self.autreUnite,
        )

        self.connecter(chef)
        reponse = self.client.get(reverse('utilisateur-list'))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)

        resultats = reponse.data['results'] if 'results' in reponse.data else reponse.data
        matricules = {ligne['matricule'] for ligne in resultats}
        self.assertIn(self.agent.matricule, matricules)
        self.assertNotIn(ailleurs.matricule, matricules)

    def test_le_chef_dunite_ne_peut_pas_creer_de_compte(self):
        """Lister n'est pas administrer : la création reste à l'administrateur (ENF2)."""
        chef = self.creerUtilisateur('chef3', 'CHF-003', ['chefUnite'])
        self.connecter(chef)
        reponse = self.client.post(
            reverse('utilisateur-list'),
            {
                'matricule': 'NEW-003', 'nom': 'NOUVEAU', 'prenom': 'Essai',
                'email': 'nouveau3@qip.local', 'unite': self.unite.pk, 'roles': ['agent'],
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)

    def test_rg15_ladministrateur_voit_tous_les_comptes(self):
        self.connecter(self.administrateur)
        reponse = self.client.get(reverse('utilisateur-list'))
        total = reponse.data['count'] if 'count' in reponse.data else len(reponse.data)
        self.assertEqual(total, Utilisateur.objects.count())

    def test_rg15_moi_renvoie_le_profil_de_lappelant(self):
        self.connecter(self.agentMentor)
        reponse = self.client.get(reverse('moi'))
        self.assertEqual(reponse.data['matricule'], self.agentMentor.matricule)


# =============================================================================
# UC2 / UC3 — gestion des comptes et attribution des rôles (DS19)
# =============================================================================

class TestGestionDesComptes(BaseComptes):
    """UC2 et UC3."""

    def setUp(self):
        super().setUp()
        self.connecter(self.administrateur)

    def test_uc2_creation_dun_compte_avec_ses_roles(self):
        reponse = self.client.post(
            reverse('utilisateur-list'),
            {
                'matricule': 'NEW-001', 'identifiant': 'nouveau',
                'nom': 'NOUVEAU', 'prenom': 'Essai',
                'email': 'nouveau@qip.local', 'unite': self.unite.pk,
                'roles': ['agent', 'mentor'],
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)
        cree = Utilisateur.objects.get(matricule='NEW-001')
        self.assertCountEqual(cree.getRoles(), ['agent', 'mentor'])
        # Un mot de passe provisoire est communiqué une seule fois.
        self.assertIn('motDePasseProvisoire', reponse.data)

    def test_uc2_creation_refusee_sans_role(self):
        reponse = self.client.post(
            reverse('utilisateur-list'),
            {
                'matricule': 'NEW-002', 'identifiant': 'nouveau2',
                'nom': 'NOUVEAU', 'prenom': 'Essai',
                'email': 'nouveau2@qip.local', 'unite': self.unite.pk,
                'roles': [],
            },
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)

    def test_uc2_desactivation_plutot_que_suppression(self):
        reponse = self.client.delete(
            reverse('utilisateur-detail', args=[self.agent.pk])
        )
        self.assertEqual(reponse.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        reponse = self.client.post(
            reverse('utilisateur-desactiver', args=[self.agent.pk])
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.agent.refresh_from_db()
        self.assertFalse(self.agent.actif)

    def test_uc3_attribution_des_roles(self):
        reponse = self.client.put(
            reverse('utilisateur-roles', args=[self.agent.pk]),
            {'roles': ['agent', 'evaluateur']},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.agent.refresh_from_db()
        self.assertCountEqual(self.agent.getRoles(), ['agent', 'evaluateur'])

    def test_uc3_role_inconnu_refuse(self):
        reponse = self.client.put(
            reverse('utilisateur-roles', args=[self.agent.pk]),
            {'roles': ['pilote']},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_400_BAD_REQUEST)

    def test_uc4_creation_dune_unite(self):
        reponse = self.client.post(
            reverse('unite-list'),
            {'code': 'NAV', 'libelle': 'Navigation aérienne'},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_201_CREATED)

    def test_uc5_journal_filtrable_par_utilisateur(self):
        self.client.post(reverse('deconnexion'))
        self.connecter(self.agent)
        self.client.post(reverse('deconnexion'))
        self.connecter(self.administrateur)

        reponse = self.client.get(
            reverse('journal-connexion-list'), {'utilisateur': self.agent.pk},
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        resultats = reponse.data['results'] if 'results' in reponse.data else reponse.data
        self.assertTrue(resultats)
        for ligne in resultats:
            self.assertEqual(ligne['utilisateur'], self.agent.pk)


# =============================================================================
# Opérations du diagramme de classes
# =============================================================================

class TestOperationsDuModele(BaseComptes):
    """Vérifie les opérations nommées dans le diagramme de classes."""

    def test_getUnite(self):
        self.assertEqual(Unite.getUnite(self.unite.pk), self.unite)
        self.assertIsNone(Unite.getUnite(999999))

    def test_listerParRole(self):
        mentors = Utilisateur.listerParRole('mentor')
        self.assertIn(self.agentMentor, mentors)
        self.assertNotIn(self.agent, mentors)

    def test_listerParRole_restreint_a_une_unite(self):
        ailleurs = self.creerUtilisateur(
            'mentor2', 'MEN-002', ['mentor'], unite=self.autreUnite,
        )
        mentors = Utilisateur.listerParRole('mentor', unite=self.unite)
        self.assertIn(self.agentMentor, mentors)
        self.assertNotIn(ailleurs, mentors)

    def test_getInformations(self):
        informations = self.agent.getInformations()
        self.assertEqual(informations['matricule'], self.agent.matricule)
        self.assertEqual(informations['roles'], ['agent'])

    def test_identifiant_construit_en_prenom_point_nom(self):
        """Convention retenue : l'identifiant est « prenom.nom », sans accents."""
        from .utils import construire_identifiant

        utilisateur = Utilisateur.objects.create_user(
            email='rasmane.nikiema@qip.local',
            password=MOT_DE_PASSE,
            matricule='CNV-001',
            nom='NIKIEMA',
            prenom='Rasmané',
            unite=self.unite,
        )
        self.assertEqual(utilisateur.identifiant, 'rasmane.nikiema')
        self.assertEqual(construire_identifiant('Jean-Pierre', "DA SILVA"), 'jean-pierre.da-silva')

    def test_identifiant_numerote_les_homonymes(self):
        """Deux agents de même nom reçoivent des identifiants distincts."""
        premier = Utilisateur.objects.create_user(
            email='h1@qip.local', password=MOT_DE_PASSE, matricule='HOM-001',
            nom='OUEDRAOGO', prenom='Paul', unite=self.unite,
        )
        second = Utilisateur.objects.create_user(
            email='h2@qip.local', password=MOT_DE_PASSE, matricule='HOM-002',
            nom='OUEDRAOGO', prenom='Paul', unite=self.unite,
        )
        self.assertEqual(premier.identifiant, 'paul.ouedraogo')
        self.assertEqual(second.identifiant, 'paul.ouedraogo2')

    def test_identifiant_fourni_explicitement_est_conserve(self):
        utilisateur = Utilisateur.objects.create_user(
            identifiant='identifiant.impose',
            email='impose@qip.local', password=MOT_DE_PASSE, matricule='IMP-001',
            nom='IMPOSE', prenom='Test', unite=self.unite,
        )
        self.assertEqual(utilisateur.identifiant, 'identifiant.impose')

    def test_matricule_et_identifiant_sont_uniques(self):
        with self.assertRaises(IntegrityError):
            Utilisateur.objects.create_user(
                identifiant='encore', email='encore@qip.local',
                password=MOT_DE_PASSE, matricule=self.agent.matricule,
                nom='X', prenom='Y', unite=self.unite,
            )
