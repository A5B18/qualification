"""
Le jeu de démonstration doit permettre d'exercer **toutes** les
fonctionnalités, téléchargements compris.

Ce module verrouille un défaut constaté à la revue des écrans du 3 décembre
2026 : les documents *validés* n'avaient pas de fichier et les documents *en
attente* en avaient un, de sorte que RG17 — « seul un document validé est
téléchargeable » — était **indémontrable**. La règle était bien codée ; c'est
le jeu de données qui l'empêchait de se voir.

Les tests ci-dessous vérifient donc le jeu de données lui-même : après
`manage.py donnees_demo`, chaque chemin de téléchargement de l'application a
au moins un objet qui le démontre, et au moins un objet qui démontre le refus.
"""

import tempfile

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

MOT_DE_PASSE_DEMO = 'password'


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class TestJeuDeDemonstration(TestCase):
    """Le jeu de démonstration, tel que la commande le produit."""

    @classmethod
    def setUpTestData(cls):
        call_command('donnees_demo', verbosity=0)

    def setUp(self):
        self.client = APIClient()

    def connecter(self, identifiant):
        reponse = self.client.post(
            reverse('connexion'),
            {'identifiant': identifiant, 'motDePasse': MOT_DE_PASSE_DEMO},
            format='json',
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        return reponse

    # ── Comptes ─────────────────────────────────────────────────────────────

    def test_un_compte_par_role_et_un_cumul(self):
        """RG22 — un utilisateur cumule deux rôles."""
        from apps.comptes.models import LibelleRole, Utilisateur

        comptes = Utilisateur.objects.filter(matricule__startswith='QIP-DEMO-')
        self.assertGreaterEqual(comptes.count(), 9)
        for libelle in LibelleRole.values:
            self.assertTrue(
                any(compte.aRole(libelle) for compte in comptes),
                f"aucun compte de démonstration ne porte le rôle « {libelle} »",
            )
        self.assertTrue(
            any(len(compte.getRoles()) > 1 for compte in comptes),
            'aucun cumul de rôles (RG22)',
        )

    def test_rg14_chaque_etape_du_parcours_a_son_agent(self):
        """
        Les huit étapes doivent être visibles à l'écran, donc portées par un
        agent.

        Une étape que le jeu n'atteint jamais est une étape qu'on ne peut ni
        montrer ni essayer : ni ce qu'elle affiche, ni ce qu'elle autorise.
        Quatre d'entre elles étaient dans ce cas — en période d'essai, essai
        non concluant, contrat rompu, maintien échu — avant que le jeu ne
        leur donne chacun son agent.
        """
        from apps.comptes.models import Utilisateur
        from apps.parcours.services import EtapeParcours, etape_parcours

        comptes = Utilisateur.objects.filter(matricule__startswith='QIP-DEMO-')
        atteintes = {etape_parcours(compte) for compte in comptes}

        manquantes = sorted(
            EtapeParcours(valeur).label
            for valeur in EtapeParcours.values
            if valeur not in atteintes
        )
        self.assertEqual(
            manquantes, [],
            "Aucun agent de démonstration n'atteint ces étapes : "
            + ', '.join(manquantes),
        )

    def test_rg14_les_etapes_rares_ne_designent_quun_agent(self):
        """
        Une capture d'écran se lit mieux quand l'étape désigne une personne.

        « Recruté » fait exception : c'est l'étape de qui n'a pas encore de
        parcours, donc celle de tous les comptes qui ne sont pas des agents.
        """
        from apps.comptes.models import Utilisateur
        from apps.parcours.services import EtapeParcours, etape_parcours

        comptes = Utilisateur.objects.filter(matricule__startswith='QIP-DEMO-')
        porteurs = {}
        for compte in comptes:
            porteurs.setdefault(etape_parcours(compte), []).append(compte.identifiant)

        for valeur, libelle in EtapeParcours.choices:
            if valeur == EtapeParcours.RECRUTE:
                continue
            with self.subTest(etape=libelle):
                self.assertEqual(
                    len(porteurs.get(valeur, [])), 1,
                    f'« {libelle} » devrait désigner un seul agent, '
                    f'mais en désigne {porteurs.get(valeur, [])}.',
                )


    # ── RG17 — documents ────────────────────────────────────────────────────

    def test_rg17_tout_document_valide_porte_son_fichier(self):
        """
        Le défaut d'origine : un document validé sans fichier affiche le
        bouton de téléchargement, puis répond « fichier introuvable ».
        """
        from apps.documents.models import Document, StatutDocument

        valides = Document.objects.filter(statut=StatutDocument.VALIDE)
        self.assertGreater(valides.count(), 0, 'aucun document validé à télécharger')
        sans_fichier = [d.pk for d in valides if not d.fichier]
        self.assertEqual(
            sans_fichier, [],
            f"documents validés sans fichier : {sans_fichier} — RG17 est "
            f"indémontrable en l'état",
        )

    def test_rg17_les_quatre_etats_du_document_sont_representes(self):
        """
        UC22 — il faut un document en attente pour exercer la décision, et un
        document rejeté pour voir le motif.
        """
        from apps.documents.models import Document, TypeDocument

        types_valides = set(
            Document.objects.filter(statut='valide').values_list('type', flat=True)
        )
        self.assertIn(TypeDocument.RAPPORT_PERIODE_ESSAI, types_valides)
        self.assertIn(TypeDocument.RAPPORT_MENTORAT, types_valides)
        self.assertTrue(Document.objects.filter(statut='enAttente').exists())

        rejetes = Document.objects.filter(statut='rejete')
        self.assertTrue(rejetes.exists())
        for document in rejetes:
            self.assertTrue(document.motifRejet.strip(), 'rejet sans motif (figure D7)')

    def test_rg17_le_rapport_desssai_valide_se_telecharge_vraiment(self):
        """De bout en bout : connexion, puis téléchargement par l'approbateur."""
        from apps.documents.models import Document, TypeDocument

        document = Document.objects.filter(
            type=TypeDocument.RAPPORT_PERIODE_ESSAI, statut='valide',
        ).first()
        self.assertIsNotNone(document)

        self.connecter('rasmane.nikiema')          # responsable (approbateur)
        reponse = self.client.get(
            reverse('document-telecharger', args=[document.pk]),
        )
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertTrue(b''.join(reponse.streaming_content).startswith(b'%PDF'))

    def test_rg17_un_document_en_attente_refuse_le_telechargement(self):
        from apps.documents.models import Document

        document = Document.objects.filter(statut='enAttente').first()
        self.assertIsNotNone(document)

        self.connecter('rasmane.nikiema')
        reponse = self.client.get(
            reverse('document-telecharger', args=[document.pk]),
        )
        self.assertEqual(reponse.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(reponse.data['error']['code'], 'document_non_valide')

    # ── Seconde unité ───────────────────────────────────────────────────────

    def test_la_seconde_unite_est_pourvue_et_connectable(self):
        """
        Le cantonnement des écrans à l'unité ne se démontre qu'avec **deux**
        unités pourvues. Celle de l'ancienne base ne pouvait pas servir : ses
        comptes sont désactivés et leurs mots de passe inconnus.
        """
        from apps.comptes.models import LibelleRole, Utilisateur

        comptes = Utilisateur.objects.filter(matricule__startswith='RSI-DEMO-')
        self.assertGreaterEqual(comptes.count(), 10)
        self.assertTrue(
            all(compte.actif for compte in comptes),
            'un compte de la seconde unité est désactivé',
        )
        self.assertEqual(
            {compte.unite.code for compte in comptes}, {'MIRE-RSI-MTO'},
            "RG13 — tous ces comptes appartiennent à la même unité",
        )
        for libelle in (LibelleRole.CHEF_UNITE, LibelleRole.EVALUATEUR,
                        LibelleRole.INSTRUCTEUR, LibelleRole.MENTOR,
                        LibelleRole.RESPONSABLE, LibelleRole.AGENT):
            self.assertTrue(
                any(compte.aRole(libelle) for compte in comptes),
                f"la seconde unité n'a personne pour tenir « {libelle} »",
            )
        # Et l'on peut s'y connecter, ce qui était tout l'objet de l'ajout.
        self.connecter('abdoulaye.sawadogo')

    def test_la_seconde_unite_porte_lalerte_de_rg3(self):
        """
        RG3 — aucune période d'essai de l'unité QIP ne tombe dans la fenêtre
        d'alerte : la tuile « Évaluations d'essai à lancer » y reste à zéro.
        La seconde unité porte cette alerte, sans quoi elle ne se verrait
        nulle part.
        """
        from apps.comptes.models import Utilisateur
        from apps.parcours import services

        chef = Utilisateur.objects.get(matricule='RSI-DEMO-0001')
        self.assertGreaterEqual(
            services.essais_a_evaluer(chef.unite).count(), 1,
            "aucune évaluation d'essai due : l'alerte de RG3 est indémontrable",
        )

    def test_la_seconde_unite_a_de_quoi_corriger_et_viser(self):
        """UC16 et UC24 doivent être démontrables depuis RSI/MTO."""
        from apps.carnet.models import CarnetARCEP
        from apps.evaluations.models import Copie, StatutCopie

        self.assertTrue(
            Copie.objects.filter(
                agent__matricule__startswith='RSI-DEMO-',
                statut=StatutCopie.CORRIGEE,
            ).exists(),
            'aucune correction à valider dans la seconde unité (UC16)',
        )
        carnets = CarnetARCEP.objects.filter(
            agent__matricule__startswith='RSI-DEMO-',
        )
        self.assertTrue(
            carnets.filter(valide=True).exists(),
            'aucun carnet visé dans la seconde unité (UC24)',
        )
        self.assertTrue(
            carnets.filter(valide=False).exclude(elements=None).exists(),
            'aucun carnet à viser dans la seconde unité (RG10)',
        )

    def test_la_seconde_unite_couvre_les_situations_ajoutees(self):
        """
        Trois démonstrations ne dépendaient que de l'unité QIP : l'étape
        « maintien échu », le renouvellement d'un essai (UC7) et le
        téléchargement d'un document validé (UC25). La seconde unité les porte
        désormais, puisque c'est depuis elle que la soutenance se fait.
        """
        from apps.comptes.models import Utilisateur
        from apps.documents.models import Document, StatutDocument, TypeDocument
        from apps.parcours.models import PeriodeEssai, Qualification
        from apps.parcours.services import EtapeParcours, etape_parcours

        unite = Utilisateur.objects.get(matricule='RSI-DEMO-0001').unite
        agents = [u for u in Utilisateur.objects.filter(unite=unite)
                  if u.aRole('agent')]

        # 1 — une échéance de maintien déjà dépassée, pas seulement proche.
        echues = [q for q in Qualification.objects.filter(
            formation__agent__unite=unite) if q.echue]
        self.assertTrue(echues, "aucune échéance de maintien échue dans RSI/MTO")

        # RG14 — et, de proche en proche, les huit étapes du parcours, pour que
        # la soutenance se mène entièrement depuis cette unité.
        couvertes = {etape_parcours(agent) for agent in agents}
        for etape in EtapeParcours:
            self.assertIn(
                etape, couvertes,
                f"aucun agent de RSI/MTO à l'étape « {etape.label} »",
            )

        # 2 — un essai non concluant, que RG2 autorise encore à renouveler, et
        # une rupture **sur une autre période** : rompre celle de l'agent non
        # concluant consommerait le renouvellement, les deux gestes portant
        # sur la même ligne.
        aRenouveler = PeriodeEssai.objects.filter(
            agent__unite=unite, concluante=False, contratRompu=False,
        )
        rompues = PeriodeEssai.objects.filter(
            agent__unite=unite, contratRompu=True,
        )
        self.assertTrue(
            aRenouveler.exists(),
            'aucun essai non concluant à renouveler dans RSI/MTO (UC7)',
        )
        self.assertTrue(
            rompues.exists(), 'aucun contrat rompu dans RSI/MTO (RG7)',
        )
        self.assertFalse(
            set(aRenouveler.values_list('agent_id', flat=True))
            & set(rompues.values_list('agent_id', flat=True)),
            'le renouvellement et la rupture portent sur le même agent : '
            'une démonstration consommerait l\'autre',
        )

        # 3 — un document validé, donc téléchargeable, et un en attente.
        documents = Document.objects.filter(
            type=TypeDocument.BORDEREAU_ENVOI,
            formation__agent__unite=unite,
        )
        self.assertTrue(
            documents.filter(statut=StatutDocument.VALIDE).exists(),
            'aucun document validé dans RSI/MTO (UC25, RG17)',
        )
        self.assertTrue(
            documents.filter(statut=StatutDocument.EN_ATTENTE).exists(),
            'aucun document à valider dans RSI/MTO (UC22)',
        )

    # ── UC24 — carnet ARCEP ─────────────────────────────────────────────────

    def test_uc24_un_carnet_valide_et_un_carnet_a_viser(self):
        from apps.carnet.models import CarnetARCEP

        carnets = CarnetARCEP.objects.filter(
            agent__matricule__startswith='QIP-DEMO-',
        )
        self.assertTrue(
            carnets.filter(valide=True).exists(),
            'aucun carnet validé : UC24 est indémontrable',
        )
        self.assertTrue(
            carnets.filter(valide=False, elements__isnull=False).exists(),
            "aucun carnet à viser : RG10 est indémontrable",
        )

    def test_uc24_le_visa_consomme_se_rearme_au_semis_suivant(self):
        """
        La démonstration de UC24 se consomme : dès que le chef d'unité vise le
        carnet, il n'y a plus rien à viser et la tuile « Carnets à viser »
        retombe à zéro. C'est arrivé le 30 décembre 2026 pendant la revue des
        écrans. Une nouvelle exécution de la commande doit rearmer la
        démonstration, en consignant une activité de plus (RG10).
        """
        from apps.carnet.models import CarnetARCEP
        from apps.comptes.models import Utilisateur

        def a_viser():
            return CarnetARCEP.objects.filter(
                agent__matricule__startswith='QIP-DEMO-', valide=False,
            ).exclude(elements=None)

        carnet = a_viser().first()
        self.assertIsNotNone(carnet, 'le semis ne laisse aucun carnet à viser')

        # Le chef d'unité vise : la matière de la démonstration est consommée.
        chef = Utilisateur.objects.get(matricule='QIP-DEMO-0006')
        carnet.valider(chefUnite=chef)
        self.assertFalse(
            a_viser().exists(), 'le visa aurait dû épuiser la démonstration',
        )

        call_command('donnees_demo', verbosity=0)
        self.assertTrue(
            a_viser().exists(),
            "le semis ne rearme pas « viser un carnet » une fois le visa posé",
        )

    def test_uc24_le_carnet_valide_se_telecharge(self):
        from apps.carnet.models import CarnetARCEP

        carnet = CarnetARCEP.objects.filter(
            valide=True, agent__matricule__startswith='QIP-DEMO-',
        ).first()
        self.assertIsNotNone(carnet)

        self.connecter(carnet.agent.identifiant)
        reponse = self.client.get(reverse('carnet-telecharger', args=[carnet.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertTrue(b''.join(reponse.streaming_content).startswith(b'%PDF'))

    # ── UC18 — copie corrigée ───────────────────────────────────────────────

    def test_uc18_une_copie_validee_et_une_copie_a_valider(self):
        from apps.evaluations.models import Copie, StatutCopie

        copies = Copie.objects.filter(agent__matricule__startswith='QIP-DEMO-')
        self.assertTrue(
            copies.filter(statut=StatutCopie.VALIDEE).exists(),
            'aucune copie validée : la copie corrigée est intéléchargeable',
        )
        self.assertTrue(
            copies.filter(statut=StatutCopie.CORRIGEE).exists(),
            "aucune copie à valider : UC16 est indémontrable",
        )

    def test_uc18_la_copie_validee_se_telecharge_par_son_agent(self):
        from apps.evaluations.models import Copie, StatutCopie

        copie = Copie.objects.filter(
            statut=StatutCopie.VALIDEE, agent__matricule__startswith='QIP-DEMO-',
        ).select_related('agent').first()
        self.assertIsNotNone(copie)

        self.connecter(copie.agent.identifiant)
        reponse = self.client.get(reverse('copie-telecharger', args=[copie.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertTrue(b''.join(reponse.streaming_content).startswith(b'%PDF'))

    # ── RG9 et RG20 — le maintien de qualification ──────────────────────────

    def test_rg9_une_evaluation_de_maintien_figure_au_jeu(self):
        """
        Le quatrième type d'évaluation doit se voir à l'écran, sans quoi
        rien ne montre que le maintien se compose sur la plateforme.
        """
        from apps.evaluations.models import Evaluation, TypeEvaluation

        evaluation = Evaluation.objects.filter(
            type=TypeEvaluation.MAINTIEN,
        ).first()
        self.assertIsNotNone(
            evaluation,
            "aucune évaluation de maintien : le type MAINTIEN n'apparaît "
            'nulle part dans le jeu de démonstration',
        )
        self.assertEqual(evaluation.nombreQuestions, 100)
        self.assertFalse(
            evaluation.estOuverte(),
            'le créneau de la session de maintien doit être clos : '
            "l'épreuve a eu lieu",
        )

    def test_rg9_la_copie_de_maintien_est_validee_et_reussie(self):
        from apps.evaluations.models import Copie, StatutCopie, TypeEvaluation

        copie = Copie.objects.filter(
            evaluation__type=TypeEvaluation.MAINTIEN,
        ).select_related('evaluation').first()
        self.assertIsNotNone(copie)
        self.assertEqual(copie.statut, StatutCopie.VALIDEE)
        self.assertTrue(copie.reussi)
        self.assertGreaterEqual(
            copie.dateSoumission, copie.evaluation.dateHeureDebut,
            'une copie rendue hors de son créneau est une incohérence de jeu',
        )
        self.assertLessEqual(copie.dateSoumission, copie.evaluation.dateHeureFin)

    def test_rg9_la_formation_de_maintien_attend_son_resultat(self):
        """
        RG9 adosse le maintien à une formation **et** à une évaluation du
        même type. La formation est au jeu, non notée : l'instructeur a de
        quoi exercer UC11.
        """
        from apps.parcours.models import Formation, TypeFormation

        formation = Formation.objects.filter(
            type=TypeFormation.MAINTIEN,
            agent__matricule__startswith='QIP-DEMO-',
        ).first()
        self.assertIsNotNone(formation)
        self.assertIsNone(
            formation.resultat,
            'une formation de maintien déjà notée repousserait '
            "l'échéance et viderait l'écran des alertes",
        )

    def test_rg9_reussir_le_maintien_ne_repousse_pas_lecheance(self):
        """
        Règle en vigueur, décidée le 13 décembre 2026 : **seul**
        l'enregistrement du résultat de la formation de maintien repousse
        l'échéance. Réussir l'évaluation n'y change rien.

        Ce test est le verrou de cette décision : s'il tombe, c'est que la
        validation d'une copie a été branchée sur la Qualification.
        """
        from apps.evaluations.models import Copie, TypeEvaluation
        from apps.parcours.models import Qualification

        copie = Copie.objects.filter(
            evaluation__type=TypeEvaluation.MAINTIEN, reussi=True,
        ).select_related('agent').first()
        self.assertIsNotNone(copie)

        qualification = Qualification.objects.filter(
            formation__agent=copie.agent,
        ).first()
        self.assertIsNotNone(
            qualification,
            "l'agent qui passe le maintien doit être qualifié",
        )
        self.assertTrue(
            qualification.enAlerte,
            "l'échéance de maintien a bougé : la copie réussie a été "
            'branchée sur la Qualification, ce qui change la règle',
        )
        self.assertEqual(
            qualification.dateEcheanceMaintien,
            qualification.calculerEcheanceMaintien(
                depuis=qualification.dateObtention,
            ),
            "l'échéance ne doit se compter que depuis la qualification, "
            'tant que la formation de maintien n\'est pas notée',
        )

    # ── UC20 — supports de cours ────────────────────────────────────────────

    def test_uc20_des_supports_portent_un_fichier(self):
        from apps.cours.models import Cours

        avec_fichier = [c for c in Cours.objects.filter(publie=True) if c.fichier]
        self.assertGreater(
            len(avec_fichier), 0,
            "aucun support publié n'a de fichier : l'écran « Cours et "
            "supports » n'offre aucun téléchargement",
        )

    def test_uc20_un_support_publie_se_telecharge(self):
        from apps.cours.models import Cours

        cours = next(c for c in Cours.objects.filter(publie=True) if c.fichier)

        self.connecter('fatoumata.kabore')         # un simple agent
        reponse = self.client.get(reverse('cours-telecharger', args=[cours.pk]))
        self.assertEqual(reponse.status_code, status.HTTP_200_OK)
        self.assertIn('attachment', reponse['Content-Disposition'])

    # ── UC26 — pièces du dossier ────────────────────────────────────────────

    def test_uc26_le_dossier_dun_agent_porte_des_pieces(self):
        from apps.parcours.models import PieceDossier

        pieces = PieceDossier.objects.filter(
            agent__matricule__startswith='QIP-DEMO-',
        )
        self.assertGreaterEqual(pieces.count(), 3)
        for piece in pieces:
            self.assertTrue(piece.fichier, 'pièce sans fichier')

    # ── Idempotence ─────────────────────────────────────────────────────────

    def test_la_commande_est_idempotente(self):
        """
        Une seconde exécution ne doit rien dupliquer : la commande sert aussi
        à compléter un jeu partiel.
        """
        from apps.comptes.models import Utilisateur
        from apps.cours.models import Cours
        from apps.documents.models import Document
        from apps.evaluations.models import Copie
        from apps.parcours.models import PieceDossier

        avant = {
            'comptes': Utilisateur.objects.count(),
            'documents': Document.objects.count(),
            'cours': Cours.objects.count(),
            'copies': Copie.objects.count(),
            'pieces': PieceDossier.objects.count(),
        }
        call_command('donnees_demo', verbosity=0)
        apres = {
            'comptes': Utilisateur.objects.count(),
            'documents': Document.objects.count(),
            'cours': Cours.objects.count(),
            'copies': Copie.objects.count(),
            'pieces': PieceDossier.objects.count(),
        }
        self.assertEqual(avant, apres)
