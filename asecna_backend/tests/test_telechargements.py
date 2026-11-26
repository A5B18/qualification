"""
Téléchargement des pièces jointes et export du carnet.

Quatre champs fichier existaient en base — certificat d'un agent, support de
cours, pièce jointe d'un rapport, photo de profil — mais un seul avait une
commande pour le déposer, aucun pour le relire. Les fichiers n'étaient servis
que par l'URL statique de `MEDIA_URL`, c'est-à-dire : nulle part en
production, et sans aucun contrôle d'accès ailleurs.

Ces tests tiennent les deux propriétés d'un téléchargement : il aboutit pour
qui a le droit de lire, et il échoue pour les autres.
"""

import csv
import datetime
import io

from django.core.files.uploadedfile import SimpleUploadedFile

from apps.agents.models import AgentCertification
from apps.reports.models import Report
from apps.training.models import Course

from tests.test_api_contract import ApiContractTestCase, make_user


def un_fichier(nom='certificat.pdf', contenu=b'%PDF-1.4 piece jointe'):
    return SimpleUploadedFile(nom, contenu, content_type='application/pdf')


def corps(reponse) -> bytes:
    """Concatène une réponse en flux (`FileResponse` est un itérateur)."""
    return b''.join(reponse.streaming_content)


class CertificatTest(ApiContractTestCase):
    """Le certificat d'un agent ne se télécharge pas sans y avoir droit."""

    def setUp(self):
        self.certification = AgentCertification.objects.create(
            agent=self.agent, name='Licence ATC', issuing_body='EAMAC',
            issue_date=datetime.date(2024, 1, 10),
            certificate_file=un_fichier(),
        )
        self.url = f'/api/v1/agents/certifications/{self.certification.id}/download/'

    def test_le_titulaire_telecharge_son_certificat(self):
        reponse = self.client_for(self.agent).get(self.url)
        # `FileResponse` est un flux : `.content` lève, d'où `streaming_content`.
        self.assertEqual(reponse.status_code, 200)
        self.assertIn('attachment', reponse['Content-Disposition'])
        self.assertIn(b'piece jointe', corps(reponse))

    def test_le_nom_propose_est_lisible(self):
        """
        Le nom stocké porte un suffixe aléatoire quand deux dépôts se
        télescopent : on propose un nom construit sur la pièce et l'agent.
        """
        reponse = self.client_for(self.agent).get(self.url)
        disposition = reponse['Content-Disposition']
        self.assertIn('Licence-ATC', disposition)
        self.assertIn(self.agent.matricule, disposition)
        self.assertIn('.pdf', disposition)

    def test_un_encadrant_telecharge_dans_son_perimetre(self):
        self.assertEqual(self.client_for(self.chief).get(self.url).status_code, 200)

    def test_un_autre_agent_ne_telecharge_pas(self):
        """
        Le cloisonnement est celui du ViewSet : hors périmètre, l'objet est
        introuvable. Une URL de média statique, elle, aurait livré le fichier
        à qui connaissait son chemin.
        """
        tiers = make_user('ASE-2024-0700')
        self.assertEqual(self.client_for(tiers).get(self.url).status_code, 404)

    def test_une_certification_sans_piece_repond_404(self):
        sans_piece = AgentCertification.objects.create(
            agent=self.agent, name='Attestation orale',
            issue_date=datetime.date(2025, 5, 2),
        )
        reponse = self.client_for(self.agent).get(
            f'/api/v1/agents/certifications/{sans_piece.id}/download/'
        )
        self.assertEqual(reponse.status_code, 404)
        self.assertIn('Aucun fichier', reponse.json()['error']['message'])

    def test_le_depot_passe_par_l_api(self):
        """Dépôt en multipart : c'est la seule façon d'envoyer un fichier."""
        reponse = self.client_for(self.agent).post(
            '/api/v1/agents/certifications/',
            {
                'agent': self.agent.id, 'name': 'Habilitation électrique',
                'issue_date': '2026-02-01',
                'certificate_file': un_fichier('habilitation.pdf'),
            },
            format='multipart',
        )
        self.assertEqual(reponse.status_code, 201, reponse.content)
        self.assertTrue(reponse.json()['has_file'])
        self.assertIn('habilitation', reponse.json()['file_name'])
        # Le chemin de stockage n'est jamais renvoyé : il ne vaudrait qu'en
        # DEBUG et ne contrôlerait aucun accès.
        self.assertNotIn('certificate_file', reponse.json())


class SupportDeCoursTest(ApiContractTestCase):
    """Un support en brouillon ne doit pas fuir vers les agents."""

    def setUp(self):
        self.cours = Course.objects.create(
            training=self.training, instructor=self.instructor,
            title='Principes du radar', content='…',
            file=un_fichier('radar.pdf', b'support de cours'),
            is_published=False,
        )
        self.url = f'/api/v1/training/courses/{self.cours.id}/download/'

    def test_l_instructeur_telecharge_son_support(self):
        reponse = self.client_for(self.instructor).get(self.url)
        self.assertEqual(reponse.status_code, 200)
        self.assertIn(b'support de cours', corps(reponse))

    def test_un_agent_ne_telecharge_pas_un_brouillon(self):
        self.assertEqual(self.client_for(self.agent).get(self.url).status_code, 404)

    def test_un_agent_telecharge_un_support_publie(self):
        self.cours.is_published = True
        self.cours.save(update_fields=['is_published'])
        self.assertEqual(self.client_for(self.agent).get(self.url).status_code, 200)

    def test_la_liste_annonce_la_presence_du_support(self):
        self.cours.is_published = True
        self.cours.save(update_fields=['is_published'])
        resultats = self.client_for(self.agent).get('/api/v1/training/courses/').json()['results']
        cours = next(c for c in resultats if c['id'] == self.cours.id)
        self.assertTrue(cours['has_file'])
        self.assertIn('radar', cours['file_name'])


class PieceDuRapportTest(ApiContractTestCase):
    """La pièce d'un rapport suit le cloisonnement du rapport."""

    def setUp(self):
        self.report.file = un_fichier('bilan.pdf', b'bilan annuel')
        self.report.save(update_fields=['file'])
        self.url = f'/api/v1/reports/{self.report.id}/download/'

    def test_un_encadrant_telecharge_la_piece(self):
        reponse = self.client_for(self.chief).get(self.url)
        self.assertEqual(reponse.status_code, 200)
        self.assertIn(b'bilan annuel', corps(reponse))

    def test_l_agent_concerne_telecharge_la_piece(self):
        self.assertEqual(self.client_for(self.agent).get(self.url).status_code, 200)

    def test_un_agent_etranger_au_rapport_ne_telecharge_pas(self):
        tiers = make_user('ASE-2024-0701')
        self.assertEqual(self.client_for(tiers).get(self.url).status_code, 404)


class ExportDuCarnetTest(ApiContractTestCase):
    """Le relevé du carnet s'exporte en CSV, visas compris."""

    def url(self):
        return f'/api/v1/arcep/books/{self.book.id}/export/'

    def lire_csv(self, reponse):
        texte = reponse.content.decode('utf-8-sig')
        return list(csv.reader(io.StringIO(texte), delimiter=';'))

    def test_le_titulaire_exporte_son_releve(self):
        reponse = self.client_for(self.agent).get(self.url())
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertIn('text/csv', reponse['Content-Type'])
        self.assertIn('attachment', reponse['Content-Disposition'])
        self.assertIn(self.agent.matricule, reponse['Content-Disposition'])

    def test_le_releve_porte_l_en_tete_et_les_entrees(self):
        lignes = self.lire_csv(self.client_for(self.agent).get(self.url()))
        self.assertEqual(
            lignes[0], ['Date', 'Activité', 'Durée (h)', 'Observations', 'Visé'],
        )
        # Le jeu de données porte une entrée du jour, couverte par la signature.
        self.assertEqual(len(lignes), 2)
        self.assertEqual(lignes[1][1], 'Vol')
        self.assertEqual(lignes[1][4], 'Oui')

    def test_une_entree_hors_periode_signee_est_marquee_non_visee(self):
        from apps.arcep.models import ARCEPEntry

        ARCEPEntry.objects.create(
            book=self.book,
            entry_date=datetime.date.today() + datetime.timedelta(days=2),
            activity='Maintenance radar', duration_hours=2,
        )
        lignes = self.lire_csv(self.client_for(self.agent).get(self.url()))
        derniere = lignes[-1]
        self.assertEqual(derniere[1], 'Maintenance radar')
        self.assertEqual(derniere[4], 'Non')

    def test_la_virgule_decimale_est_celle_du_tableur_francais(self):
        from apps.arcep.models import ARCEPEntry

        ARCEPEntry.objects.create(
            book=self.book, entry_date=datetime.date(2026, 1, 15),
            activity='Test VOR', duration_hours='2.5',
        )
        lignes = self.lire_csv(self.client_for(self.agent).get(self.url()))
        ligne = next(l for l in lignes if l[1] == 'Test VOR')
        self.assertEqual(ligne[2], '2,5')

    def test_un_agent_n_exporte_pas_le_carnet_d_un_autre(self):
        tiers = make_user('ASE-2024-0702')
        self.assertEqual(self.client_for(tiers).get(self.url()).status_code, 404)
