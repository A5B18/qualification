"""
Briques communes de mise en page des PDF (RG6, EF27).

**Le modèle suivi.** Les canevas officiels de l'unité QIP n'ayant pas été
communiqués, la présentation reprend les conventions de la **rédaction
administrative** francophone, qui sont celles qu'un agent reconnaîtra sur
n'importe quel document de service :

  - le **timbre** en haut à gauche — organisme, représentation, service,
    unité, du plus général au plus précis, avec le logo ;
  - le **lieu et la date** en haut à droite, en toutes lettres ;
  - la **référence** du document, sous le timbre, sous la forme
    « N° ____/ASECNA/RBF/MIRE-I/QIP » ;
  - le **titre** centré, en capitales, encadré d'un filet ;
  - l'**objet**, puis le corps ;
  - la **suscription** — « À Monsieur le … » — pour les pièces adressées ;
  - le **bloc de signature** aligné à droite : la qualité du signataire,
    l'espace libre, puis le trait de signature ;
  - les **ampliations** en bas à gauche, et la **pagination** en pied de page.

Ce module appartient à la couche technique `core`, dont toutes les
applications dépendent : il évite que `carnet` dépende de `documents` (le
diagramme de paquetages ne prévoit aucune dépendance entre les deux). Il ne
contient aucune règle de gestion, seulement de la présentation.
"""

from __future__ import annotations

import io
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from django.core.files.base import ContentFile
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as moteur_canvas
from reportlab.platypus import (
    Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

# ── Identité portée par le timbre ───────────────────────────────────────────
ORGANISME = "ASECNA"
ORGANISME_LONG = (
    "Agence pour la Sécurité de la Navigation Aérienne "
    "en Afrique et à Madagascar"
)
REPRESENTATION = "Représentation du Burkina Faso"
SERVICE = "Service MIRE-I"
UNITE = "Unité QIP"
PAYS = "Burkina Faso"
VILLE = "Ouagadougou"

#: Gabarit de la référence administrative. Le numéro est laissé à remplir à
#: la main : il est attribué par le secrétariat au moment de l'enregistrement,
#: et l'application n'a pas vocation à tenir ce registre.
REFERENCE = "N° ______/ASECNA/RBF/MIRE-I/QIP"

#: Le logo, posé dans la couche technique : le back-end ne doit pas aller
#: chercher un fichier du front-end, dont l'arborescence ne le regarde pas.
LOGO = Path(__file__).resolve().parent / 'ressources' / 'asecna_logo.png'

MOIS = [
    'janvier', 'février', 'mars', 'avril', 'mai', 'juin',
    'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre',
]

# ── Encre ────────────────────────────────────────────────────────────
#
# Les pièces de service sont **en noir**. Les titres étaient bleu marine, les
# intitulés en ardoise : une pièce administrative se tire au noir, s'imprime
# au noir et se photocopie au noir, et la couleur n'y porte aucun sens. Seule
# subsiste une hiérarchie de gris, qui survit à la photocopie.
#
# `MARINE` garde son nom : d'autres modules l'importent, et le renommer
# aurait touché à cinq canevas pour un gain nul.

#: Encre pleine : titres, intitulés de section, en-têtes de tableau.
MARINE = colors.black
#: Gris soutenu : timbre, lieu et date, libellés de la colonne de gauche.
ARDOISE = colors.HexColor('#3f3f3f')
#: Gris clair : filets de séparation.
TRAIT = colors.HexColor('#bfbfbf')
#: Fond des lignes d'en-tête de tableau.
FOND_ENTETE = colors.HexColor('#e8e8e8')
#: Gris moyen : mentions secondaires, légendes, pied de page.
GRIS_MENTION = colors.HexColor('#5f5f5f')


# =============================================================================
# Petits utilitaires de contenu
# =============================================================================

def ligne(libelle, valeur):
    """
    Une ligne « libellé / valeur » d'un tableau.

    Les dates sont mises au format français : `str()` sur un `date` rend la
    forme ISO de Python (« 2025-12-02 »), qui se retrouvait telle quelle sur
    le document imprimé et dans son aperçu à l'écran.
    """
    if valeur in (None, ''):
        return [libelle, '—']
    if isinstance(valeur, datetime):
        valeur = timezone.localtime(valeur) if timezone.is_aware(valeur) else valeur
        return [libelle, valeur.strftime('%d/%m/%Y à %H:%M')]
    if isinstance(valeur, date):
        return [libelle, valeur.strftime('%d/%m/%Y')]
    if isinstance(valeur, (Decimal, float)):
        return [libelle, nombre(valeur)]
    return [libelle, str(valeur)]


def nombre(valeur) -> str:
    """
    « 85.00 » → « 85 » ; « 66.67 » → « 66,67 ».

    `str()` sur un `Decimal` rend le point décimal anglais et les zéros de
    l'échelle : la note d'un rapport sortait « 85.00 / 100 ». Les écrans
    avaient déjà reçu cette correction (`utils/nombres.ts`), les documents
    non.
    """
    if valeur is None:
        return '—'
    texte = f'{float(valeur):.2f}'.rstrip('0').rstrip('.')
    return (texte or '0').replace('.', ',')


def oui_non(valeur):
    if valeur is None:
        return 'Non renseigné'
    return 'Oui' if valeur else 'Non'


VOYELLES = 'aàâeéèêëiîïoôuùûüAÀÂEÉÈÊËIÎÏOÔUÙÛÜ'


def de_(texte: str) -> str:
    """
    « de » élidé devant une voyelle : de_('Oumar CAMARA') → « d'Oumar CAMARA ».

    Les objets des documents sont composés à partir du nom de l'agent :
    « Carnet ARCEP de Amadou DIALLO » se lisait mal sur une pièce officielle.
    """
    return f"d'{texte}" if texte[:1] in VOYELLES else f'de {texte}'


def date_en_toutes_lettres(valeur=None) -> str:
    """« Ouagadougou, le 18 novembre 2026 » — la formule du lieu et de la date."""
    jour = valeur or timezone.localdate()
    if isinstance(jour, datetime):
        jour = timezone.localtime(jour).date() if timezone.is_aware(jour) else jour.date()
    premier = '1er' if jour.day == 1 else str(jour.day)
    return f'{VILLE}, le {premier} {MOIS[jour.month - 1]} {jour.year}'


# =============================================================================
# Styles
# =============================================================================

def styles():
    feuille = getSampleStyleSheet()

    feuille.add(ParagraphStyle(
        name='TimbreFort', parent=feuille['Normal'],
        fontName='Helvetica-Bold', fontSize=11, leading=13,
        textColor=MARINE, spaceAfter=1,
    ))
    feuille.add(ParagraphStyle(
        name='Timbre', parent=feuille['Normal'],
        fontSize=7.5, leading=9.5, textColor=ARDOISE,
    ))
    feuille.add(ParagraphStyle(
        name='TimbreService', parent=feuille['Normal'],
        fontName='Helvetica-Bold', fontSize=8.5, leading=11, textColor=ARDOISE,
    ))
    feuille.add(ParagraphStyle(
        name='LieuDate', parent=feuille['Normal'],
        fontSize=9.5, leading=12, alignment=TA_RIGHT, textColor=ARDOISE,
    ))
    feuille.add(ParagraphStyle(
        name='Reference', parent=feuille['Normal'],
        fontSize=9, leading=12, textColor=ARDOISE, spaceBefore=4,
    ))
    feuille.add(ParagraphStyle(
        name='TitreDocument', parent=feuille['Normal'],
        fontName='Helvetica-Bold', fontSize=13.5, leading=17,
        alignment=TA_CENTER, textColor=MARINE,
    ))
    feuille.add(ParagraphStyle(
        name='TitreSection', parent=feuille['Heading2'],
        fontSize=11, spaceBefore=7, spaceAfter=4, textColor=MARINE,
        # Un intertitre ne reste jamais seul en bas d'une page : « Détail des
        # réponses » se retrouvait sans son tableau, « Avis » sans son texte.
        keepWithNext=True,
    ))
    feuille.add(ParagraphStyle(
        name='Objet', parent=feuille['Normal'],
        fontSize=10, leading=14, spaceBefore=8,
    ))
    feuille.add(ParagraphStyle(
        name='Suscription', parent=feuille['Normal'],
        fontSize=10, leading=14, alignment=TA_RIGHT, spaceBefore=6,
    ))
    feuille.add(ParagraphStyle(
        name='Qualite', parent=feuille['Normal'],
        fontName='Helvetica-Bold', fontSize=10, leading=13, alignment=TA_CENTER,
    ))
    feuille.add(ParagraphStyle(
        name='Mention', parent=feuille['Normal'],
        fontSize=8, leading=11, textColor=GRIS_MENTION,
    ))
    # Conservé : d'anciens appels nomment encore ce style.
    feuille.add(ParagraphStyle(
        name='EnTeteOrganisme', parent=feuille['Normal'],
        fontSize=9, textColor=ARDOISE, spaceAfter=2,
    ))
    return feuille


# =============================================================================
# Tableaux
# =============================================================================

def tableau(lignes, feuille=None, largeurs=(60 * mm, 110 * mm)):
    """Tableau « libellé / valeur » à deux colonnes, cellules repliables."""
    feuille = feuille or styles()
    cadre = Table(
        [[_cellule(valeur, feuille, colonne)
          for colonne, valeur in enumerate(l)] for l in lignes],
        colWidths=list(largeurs),
    )
    cadre.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 9.5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('LINEBELOW', (0, 0), (-1, -2), 0.25, FOND_ENTETE),
    ]))
    return cadre


def tableau_colonnes(entetes, lignes, largeurs, feuille=None):
    """Tableau à en-tête, pour une liste (les éléments d'un carnet)."""
    feuille = feuille or styles()
    cadre = Table(
        [list(entetes)]
        + [[_cellule(v, feuille, 1, taille=8.5) for v in l] for l in lignes],
        colWidths=list(largeurs), repeatRows=1,
    )
    cadre.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BACKGROUND', (0, 0), (-1, 0), FOND_ENTETE),
        ('TEXTCOLOR', (0, 0), (-1, 0), MARINE),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('GRID', (0, 0), (-1, -1), 0.25, TRAIT),
    ]))
    return cadre


def tableau_bordereau(lignes, feuille=None):
    """
    Le tableau réglementaire d'un bordereau d'envoi : trois colonnes,
    « Nombre de pièces », « Désignation des pièces », « Observations ».

    C'est la forme classique du bordereau administratif : le destinataire
    doit pouvoir cocher ce qu'il a reçu, et la colonne d'observations porte
    la mention d'acheminement — « Pour attribution », « Pour information ».
    """
    entetes = ['Nombre\nde pièces', 'Désignation des pièces', 'Observations']
    feuille = feuille or styles()
    cadre = Table(
        [entetes] + [[_cellule(v, feuille, 1, taille=9) for v in l] for l in lignes],
        colWidths=[25 * mm, 95 * mm, 50 * mm], repeatRows=1,
    )
    cadre.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('BACKGROUND', (0, 0), (-1, 0), FOND_ENTETE),
        ('TEXTCOLOR', (0, 0), (-1, 0), MARINE),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, TRAIT),
    ]))
    return cadre


# =============================================================================
# Blocs de la lettre administrative
# =============================================================================

def en_tete(feuille, titre, sous_titre='', reference=REFERENCE, lieu_date=None):
    """
    Le haut de page : timbre à gauche, lieu et date à droite, référence sous
    le timbre, puis le titre centré entre deux filets.
    """
    timbre = [
        Paragraph(ORGANISME, feuille['TimbreFort']),
        Paragraph(ORGANISME_LONG, feuille['Timbre']),
        Spacer(1, 2 * mm),
        Paragraph(REPRESENTATION, feuille['TimbreService']),
        Paragraph(SERVICE, feuille['Timbre']),
        Paragraph(UNITE, feuille['Timbre']),
    ]

    colonne_gauche = [[_logo(), timbre]] if LOGO.exists() else [[timbre]]
    largeurs_gauche = [17 * mm, 88 * mm] if LOGO.exists() else [105 * mm]
    bloc_timbre = Table(colonne_gauche, colWidths=largeurs_gauche)
    bloc_timbre.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))

    haut = Table(
        [[bloc_timbre, Paragraph(lieu_date or date_en_toutes_lettres(),
                                 feuille['LieuDate'])]],
        colWidths=[108 * mm, 62 * mm],
    )
    haut.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
    ]))

    elements = [haut]
    if reference:
        elements.append(Paragraph(reference, feuille['Reference']))
    elements += [
        Spacer(1, 4 * mm),
        _filet(),
        Spacer(1, 4 * mm),
        Paragraph(titre.upper(), feuille['TitreDocument']),
    ]
    if sous_titre:
        elements.append(Spacer(1, 1.5 * mm))
        elements.append(Paragraph(sous_titre, ParagraphStyle(
            name='SousTitreCentre', parent=feuille['Mention'], alignment=TA_CENTER,
        )))
    elements += [Spacer(1, 3 * mm), _filet(), Spacer(1, 5 * mm)]
    return elements


def suscription(feuille, destinataire, mention='À'):
    """
    La suscription : le destinataire de la pièce, aligné à droite.

    Elle n'a de sens que sur une pièce **adressée** — un bordereau d'envoi.
    Un rapport versé au dossier n'en porte pas.
    """
    return [
        Paragraph(f'{mention}<br/><b>{destinataire}</b>', feuille['Suscription']),
        Spacer(1, 4 * mm),
    ]


def objet(feuille, texte, reference=None):
    """La ligne « Objet : », et au besoin la ligne « Référence : » dessous."""
    elements = [Paragraph(f'<b>Objet :</b> {texte}', feuille['Objet'])]
    if reference:
        elements.append(Paragraph(f'<b>Référence :</b> {reference}', feuille['Objet']))
    elements.append(Spacer(1, 3 * mm))
    return elements


def espace_signature(feuille, intitule='Signature', qualite=None):
    """
    EF27 — chaque PDF se termine par un espace de signature.

    Forme classique : la **qualité du signataire** annoncée à droite, un blanc
    pour la signature et le cachet, puis le trait où se porte le nom. Le
    document est téléchargé puis **signé à la main** : la signature
    électronique est hors périmètre (section 2 du dossier).
    """
    cadre = Table(
        [
            [Paragraph(qualite or intitule, feuille['Qualite'])],
            [''],
            [Paragraph('<i>Signature et cachet</i>', ParagraphStyle(
                name='TraitSignature', parent=feuille['Mention'],
                alignment=TA_CENTER,
            ))],
        ],
        colWidths=[70 * mm],
        rowHeights=[6 * mm, 18 * mm, 5 * mm],
        hAlign='RIGHT',
    )
    cadre.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LINEABOVE', (0, 2), (0, 2), 0.75, ARDOISE),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]))
    # Insécable : la qualité du signataire, le blanc et le trait doivent
    # rester ensemble. Coupés par un saut de page, ils laissaient « Le Chef de
    # l'unité QIP » seul en bas d'une page et le trait seul en haut de la
    # suivante.
    return [KeepTogether([Spacer(1, 5 * mm), cadre])]


def espace_signature_double(feuille, gauche, droite):
    """
    Deux signataires côte à côte.

    Une copie corrigée est visée par l'évaluateur **et** contresignée par
    l'agent, qui en accuse réception. Un bloc unique obligeait à écrire
    « Visa de l'évaluateur et accusé de réception de l'agent » sur deux
    lignes, au-dessus d'un seul espace : on ne savait plus qui signait où.
    """
    def colonne(qualite):
        cadre = Table(
            [
                [Paragraph(qualite, feuille['Qualite'])],
                [''],
                [Paragraph('<i>Signature</i>', ParagraphStyle(
                    name='TraitSignatureDouble', parent=feuille['Mention'],
                    alignment=TA_CENTER,
                ))],
            ],
            colWidths=[75 * mm],
            rowHeights=[6 * mm, 18 * mm, 5 * mm],
        )
        cadre.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LINEABOVE', (0, 2), (0, 2), 0.75, ARDOISE),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ]))
        return cadre

    paire = Table([[colonne(gauche), colonne(droite)]],
                  colWidths=[85 * mm, 85 * mm])
    paire.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    return [KeepTogether([Spacer(1, 5 * mm), paire])]


def ampliations(feuille, destinataires):
    """
    Les ampliations : à qui le document est adressé en copie.

    Elles se portent en bas à gauche, après la signature — c'est la place
    que leur donne l'usage administratif.
    """
    if not destinataires:
        return []
    lignes = ''.join(f'&nbsp;&nbsp;— {d}<br/>' for d in destinataires)
    return [KeepTogether([
        Spacer(1, 8 * mm),
        Paragraph(f'<b>Ampliations :</b><br/>{lignes}', feuille['Mention']),
    ])]


# =============================================================================
# Assemblage
# =============================================================================

class _CanevasNumerote(moteur_canvas.Canvas):
    """
    Pied de page « Page x / y ».

    Le total ne se connaît qu'une fois le document monté : les pages sont donc
    gardées en mémoire, puis écrites en une seconde passe. C'est la recette
    usuelle de ReportLab, qui n'offre pas le nombre total pendant la
    composition.
    """

    def __init__(self, *args, **kwargs):
        self._libelle_pied = kwargs.pop('libelle_pied', '')
        super().__init__(*args, **kwargs)
        self._pages_en_attente = []

    def showPage(self):
        self._pages_en_attente.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._pages_en_attente)
        for etat in self._pages_en_attente:
            self.__dict__.update(etat)
            self._pied_de_page(total)
            super().showPage()
        super().save()

    def _pied_de_page(self, total):
        largeur, _hauteur = self._pagesize
        y = 12 * mm
        self.setStrokeColor(TRAIT)
        self.setLineWidth(0.5)
        self.line(20 * mm, y + 5 * mm, largeur - 20 * mm, y + 5 * mm)
        self.setFont('Helvetica', 7.5)
        self.setFillColor(ARDOISE)
        self.drawString(20 * mm, y, self._libelle_pied)
        self.drawRightString(largeur - 20 * mm, y,
                             f'Page {self._pageNumber} / {total}')


def construire(elements, titre, mention_provisoire=False, feuille=None,
               libelle_pied=None) -> ContentFile:
    """
    Assemble le PDF et le renvoie sous forme de `ContentFile`.

    `mention_provisoire` est conservé pour compatibilité mais vaut désormais
    faux par défaut : la mise en page suit les conventions de la rédaction
    administrative, elle n'est plus une invention qu'il faudrait signaler sur
    chaque page d'un document destiné à être signé. L'écart subsiste au
    dossier (AUDIT.md, écart E1) tant que les canevas officiels de l'unité ne
    sont pas communiqués.
    """
    feuille = feuille or styles()
    tampon = io.BytesIO()
    document = SimpleDocTemplate(
        tampon, pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=15 * mm, bottomMargin=22 * mm,
        title=titre, author=f'{ORGANISME} — {SERVICE}',
    )
    corps = list(elements)
    if mention_provisoire:
        corps.append(Spacer(1, 6 * mm))
        corps.append(Paragraph(MENTION_PROVISOIRE, feuille['Mention']))

    pied = libelle_pied or f'{ORGANISME} · {SERVICE} · {UNITE} · {PAYS}'

    def fabrique(*args, **kwargs):
        return _CanevasNumerote(*args, libelle_pied=pied, **kwargs)

    document.build(corps, canvasmaker=fabrique)
    tampon.seek(0)
    return ContentFile(tampon.read())


MENTION_PROVISOIRE = (
    "Mise en page conforme aux usages de la rédaction administrative ; "
    "les canevas officiels de l'unité QIP n'ont pas été communiqués."
)


# =============================================================================
# Internes
# =============================================================================

def _cellule(valeur, feuille, colonne=0, taille=9.5):
    """
    Une cellule repliable.

    Une chaîne brute ne se replie pas dans un tableau ReportLab : elle
    déborde. Un libellé d'unité un peu long — « MIRE-RSI-MTO — RSI/MTO
    (Réseaux et Systèmes d'Information / Météorologie) » — sortait ainsi de
    la marge droite. Le libellé (colonne 0) garde l'ardoise, la valeur passe
    en noir : c'est la hiérarchie que donnait l'ancien `TEXTCOLOR`.
    """
    if hasattr(valeur, 'wrap'):          # déjà un flowable
        return valeur
    texte = '' if valeur is None else str(valeur)
    style = ParagraphStyle(
        name=f'Cellule-{colonne}-{taille}', parent=feuille['Normal'],
        fontSize=taille, leading=taille * 1.35,
        textColor=ARDOISE if colonne == 0 else colors.black,
    )
    return Paragraph(texte.replace(chr(10), '<br/>'), style)


def _logo(hauteur=15 * mm):
    """Le logo, mis à l'échelle en conservant ses proportions."""
    image = Image(str(LOGO))
    rapport = image.imageWidth / image.imageHeight
    image.drawHeight = hauteur
    image.drawWidth = hauteur * rapport
    image.hAlign = 'LEFT'
    return image


def _filet(epaisseur=0.75):
    """Un filet horizontal pleine largeur."""
    trait = Table([['']], colWidths=[170 * mm], rowHeights=[0.1 * mm])
    trait.setStyle(TableStyle([
        ('LINEABOVE', (0, 0), (-1, 0), epaisseur, MARINE),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))
    return trait


__all__ = [
    'ORGANISME', 'ORGANISME_LONG', 'REPRESENTATION', 'SERVICE', 'UNITE',
    'PAYS', 'VILLE', 'REFERENCE', 'LOGO', 'MENTION_PROVISOIRE',
    'MARINE', 'ARDOISE', 'TRAIT', 'FOND_ENTETE', 'GRIS_MENTION',
    'ligne', 'oui_non', 'nombre', 'de_', 'date_en_toutes_lettres', 'styles',
    'tableau', 'tableau_colonnes', 'tableau_bordereau',
    'en_tete', 'suscription', 'objet', 'espace_signature',
    'espace_signature_double', 'ampliations',
    'construire',
]
