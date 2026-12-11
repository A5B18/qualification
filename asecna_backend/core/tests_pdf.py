"""
Verrous sur la mise en page des documents officiels (RG6, EF27).

Les canevas de l'unité n'ayant pas été communiqués, la présentation suit les
conventions de la rédaction administrative. Ces conventions sont ce que
l'agent reconnaît sur un document de service : si l'une d'elles disparaît, le
document cesse de ressembler à une pièce officielle sans qu'aucun test ne
s'en aperçoive. D'où ces vérifications, portées sur les **blocs** plutôt que
sur le PDF rendu — lire le texte d'un PDF demanderait une dépendance de plus
pour rien.
"""

from datetime import date

from django.test import SimpleTestCase
from reportlab.platypus import Paragraph

from core import pdf as mise_en_page


def _textes(elements) -> str:
    """
    Le texte de tous les paragraphes d'un arbre de flowables, à plat.

    Un tableau de ReportLab peut contenir, dans une seule cellule, une liste
    de flowables — c'est le cas du timbre, empilé à côté du logo. La fonction
    descend donc aussi dans les listes.
    """
    morceaux = []
    for element in elements:
        if isinstance(element, (list, tuple)):
            morceaux.append(_textes(element))
            continue
        if hasattr(element, 'text'):
            morceaux.append(element.text)
        for attribut in ('_content', '_cellvalues'):
            contenu = getattr(element, attribut, None)
            if contenu:
                morceaux.append(_textes(contenu))
    return ' '.join(morceaux)


class TestLieuEtDate(SimpleTestCase):
    """« Ouagadougou, le 18 novembre 2026 » — la formule administrative."""

    def test_le_jour_le_mois_et_l_annee_sont_en_toutes_lettres(self):
        self.assertEqual(
            mise_en_page.date_en_toutes_lettres(date(2026, 11, 18)),
            'Ouagadougou, le 18 novembre 2026',
        )

    def test_le_premier_du_mois_prend_son_rang(self):
        """Le 1er, et non « le 1 » : c'est l'usage."""
        self.assertEqual(
            mise_en_page.date_en_toutes_lettres(date(2026, 3, 1)),
            'Ouagadougou, le 1er mars 2026',
        )


class TestEnTete(SimpleTestCase):
    """Le timbre, la référence et le titre."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.feuille = mise_en_page.styles()
        cls.elements = mise_en_page.en_tete(cls.feuille, "Rapport de période d'essai")
        cls.texte = _textes(cls.elements)

    def test_le_timbre_descend_de_l_organisme_a_l_unite(self):
        for attendu in (mise_en_page.ORGANISME, mise_en_page.REPRESENTATION,
                        mise_en_page.SERVICE, mise_en_page.UNITE):
            with self.subTest(attendu=attendu):
                self.assertIn(attendu, self.texte)

    def test_la_reference_administrative_est_portee(self):
        self.assertIn('/ASECNA/RBF/MIRE-I/QIP', self.texte)

    def test_le_titre_est_en_capitales(self):
        self.assertIn("RAPPORT DE PÉRIODE D'ESSAI", self.texte)

    def test_le_lieu_et_la_date_figurent_en_haut(self):
        self.assertIn('Ouagadougou, le', self.texte)


class TestBlocsAdministratifs(SimpleTestCase):

    def setUp(self):
        self.feuille = mise_en_page.styles()

    def test_la_suscription_nomme_le_destinataire(self):
        texte = _textes(mise_en_page.suscription(
            self.feuille, "Monsieur le Représentant de l'ASECNA",
        ))
        self.assertIn("Monsieur le Représentant de l'ASECNA", texte)

    def test_l_objet_est_annonce_comme_tel(self):
        texte = _textes(mise_en_page.objet(self.feuille, 'Transmission du dossier'))
        self.assertIn('Objet :', texte)
        self.assertIn('Transmission du dossier', texte)

    def test_la_reference_se_place_sous_l_objet(self):
        texte = _textes(mise_en_page.objet(
            self.feuille, 'Transmission', reference='Note n° 12',
        ))
        self.assertIn('Référence :', texte)

    def test_les_ampliations_listent_les_destinataires_en_copie(self):
        texte = _textes(mise_en_page.ampliations(
            self.feuille, ["Dossier de l'agent", "Chrono de l'unité"],
        ))
        self.assertIn('Ampliations', texte)
        self.assertIn("Dossier de l'agent", texte)

    def test_aucune_ampliation_ne_produit_aucun_bloc(self):
        self.assertEqual(mise_en_page.ampliations(self.feuille, []), [])


class TestEspaceSignature(SimpleTestCase):
    """EF27 — et le bloc ne doit pas se couper entre deux pages."""

    def setUp(self):
        self.feuille = mise_en_page.styles()

    def test_le_bloc_est_insecable(self):
        elements = mise_en_page.espace_signature(self.feuille)
        self.assertEqual(len(elements), 1)
        self.assertTrue(hasattr(elements[0], '_content'))

    def test_la_qualite_du_signataire_est_annoncee(self):
        texte = _textes(mise_en_page.espace_signature(
            self.feuille, qualite="Le Chef de l'unité QIP",
        ))
        self.assertIn("Le Chef de l'unité QIP", texte)
        self.assertIn('Signature et cachet', texte)


class TestTableaux(SimpleTestCase):

    def setUp(self):
        self.feuille = mise_en_page.styles()

    def test_une_valeur_longue_est_repliee_et_non_debordante(self):
        """
        Une chaîne brute ne se replie pas dans un tableau ReportLab : elle
        sort de la marge. Les cellules passent donc par un `Paragraph`.
        """
        cadre = mise_en_page.tableau(
            [['Unité', "MIRE-RSI-MTO — RSI/MTO (Réseaux et Systèmes "
                       "d'Information / Météorologie)"]],
            self.feuille,
        )
        cellules = [c for ligne in cadre._cellvalues for c in ligne]
        self.assertTrue(all(isinstance(c, Paragraph) for c in cellules))

    def test_le_bordereau_porte_les_trois_colonnes_reglementaires(self):
        cadre = mise_en_page.tableau_bordereau(
            [['1', 'Rapport de période d\'essai', 'Pour attribution']],
            self.feuille,
        )
        entetes = ' '.join(str(c) for c in cadre._cellvalues[0])
        self.assertIn('Nombre', entetes)
        self.assertIn('Désignation des pièces', entetes)
        self.assertIn('Observations', entetes)


class TestDocumentAssemble(SimpleTestCase):
    """Le PDF se construit, et il est bien un PDF."""

    def test_le_fichier_produit_commence_par_la_signature_pdf(self):
        feuille = mise_en_page.styles()
        elements = mise_en_page.en_tete(feuille, 'Document de contrôle')
        elements += mise_en_page.espace_signature(feuille, qualite='Le Chef')
        fichier = mise_en_page.construire(elements, 'Document de contrôle',
                                          feuille=feuille)
        self.assertTrue(fichier.read(5).startswith(b'%PDF'))

    def test_le_logo_accompagne_le_timbre(self):
        """Le logo est embarqué dans la couche technique, pas pris au front."""
        self.assertTrue(mise_en_page.LOGO.exists(), mise_en_page.LOGO)
