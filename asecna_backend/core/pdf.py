"""
Briques communes de mise en page des PDF (RG6, EF27).

⚠️ MISE EN PAGE PROVISOIRE — même avertissement que
`apps/documents/canevas.py` : les canevas officiels de l'unité QIP n'ont pas
été fournis, la présentation ci-dessous est une proposition.

Ce module appartient à la couche technique `core`, dont toutes les
applications dépendent : il évite que `carnet` dépende de `documents`
(le diagramme de paquetages ne prévoit aucune dépendance entre les deux).
Il ne contient aucune règle de gestion, seulement de la présentation.
"""

from __future__ import annotations

import io
from datetime import date, datetime

from django.core.files.base import ContentFile
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

#: En-tête commun. À remplacer par l'en-tête officiel de l'unité.
ORGANISME = "ASECNA — Agence pour la Sécurité de la Navigation Aérienne"
SERVICE = "Service MIRE-I — Unité QIP"
PAYS = "Burkina Faso"

MENTION_PROVISOIRE = (
    "Mise en page provisoire : les canevas officiels de l'unité QIP "
    "n'ont pas encore été communiqués."
)


# =============================================================================
# Petits utilitaires de contenu
# =============================================================================

def ligne(libelle, valeur):
    """
    Une ligne « libelle / valeur » d'un tableau.

    Les dates sont mises au format francais : `str()` sur un `date` rend la
    forme ISO de Python (« 2025-12-02 »), qui se retrouvait telle quelle sur
    le document imprime et dans son apercu a l'ecran.
    """
    if valeur in (None, ''):
        return [libelle, '—']
    if isinstance(valeur, datetime):
        valeur = timezone.localtime(valeur) if timezone.is_aware(valeur) else valeur
        return [libelle, valeur.strftime('%d/%m/%Y a %H:%M').replace(' a ', ' à ')]
    if isinstance(valeur, date):
        return [libelle, valeur.strftime('%d/%m/%Y')]
    return [libelle, str(valeur)]


def oui_non(valeur):
    if valeur is None:
        return 'Non renseigné'
    return 'Oui' if valeur else 'Non'


# =============================================================================
# Styles et éléments graphiques
# =============================================================================

def styles():
    feuille = getSampleStyleSheet()
    feuille.add(ParagraphStyle(
        name='EnTeteOrganisme', parent=feuille['Normal'],
        fontSize=9, textColor=colors.HexColor('#334155'), spaceAfter=2,
    ))
    feuille.add(ParagraphStyle(
        name='TitreDocument', parent=feuille['Title'],
        fontSize=16, spaceBefore=12, spaceAfter=4,
    ))
    feuille.add(ParagraphStyle(
        name='TitreSection', parent=feuille['Heading2'],
        fontSize=12, spaceBefore=14, spaceAfter=6,
        textColor=colors.HexColor('#1e3a8a'),
    ))
    feuille.add(ParagraphStyle(
        name='Mention', parent=feuille['Normal'],
        fontSize=8, textColor=colors.HexColor('#64748b'),
    ))
    return feuille


def tableau(lignes, feuille=None, largeurs=(65 * mm, 100 * mm)):
    """Tableau « libellé / valeur » à deux colonnes."""
    cadre = Table(lignes, colWidths=list(largeurs))
    cadre.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 9.5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#475569')),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('LINEBELOW', (0, 0), (-1, -2), 0.25, colors.HexColor('#e2e8f0')),
    ]))
    return cadre


def tableau_colonnes(entetes, lignes, largeurs):
    """Tableau à en-tête, pour une liste (les éléments d'un carnet)."""
    cadre = Table([list(entetes)] + [list(l) for l in lignes], colWidths=list(largeurs),
                  repeatRows=1)
    cadre.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e2e8f0')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#cbd5e1')),
    ]))
    return cadre


def espace_signature(feuille, intitule='Signature'):
    """
    EF27 — chaque PDF se termine par un espace de signature.

    Le document est téléchargé puis **signé à la main** : la signature
    électronique est hors périmètre (section 2 du dossier).
    """
    cadre = Table(
        [
            ["Nom et qualité du signataire", "Date"],
            ["", ""],
            ["Signature et cachet", ""],
            ["", ""],
        ],
        colWidths=[105 * mm, 60 * mm],
        rowHeights=[8 * mm, 14 * mm, 8 * mm, 24 * mm],
    )
    cadre.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.75, colors.HexColor('#94a3b8')),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#cbd5e1')),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#475569')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
    ]))
    return [
        Spacer(1, 14 * mm),
        Paragraph(intitule, feuille['TitreSection']),
        cadre,
    ]


def en_tete(feuille, titre, sous_titre=''):
    """En-tête commun : organisme, service, titre du document."""
    elements = [
        Paragraph(ORGANISME, feuille['EnTeteOrganisme']),
        Paragraph(f'{SERVICE} — {PAYS}', feuille['EnTeteOrganisme']),
        Paragraph(titre, feuille['TitreDocument']),
    ]
    if sous_titre:
        elements.append(Paragraph(sous_titre, feuille['Mention']))
    elements.append(Spacer(1, 6 * mm))
    return elements


def construire(elements, titre, mention_provisoire=True, feuille=None) -> ContentFile:
    """Assemble le PDF et le renvoie sous forme de `ContentFile`."""
    feuille = feuille or styles()
    tampon = io.BytesIO()
    document = SimpleDocTemplate(
        tampon, pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title=titre, author=ORGANISME,
    )
    corps = list(elements)
    if mention_provisoire:
        corps.append(Spacer(1, 6 * mm))
        corps.append(Paragraph(MENTION_PROVISOIRE, feuille['Mention']))
    document.build(corps)
    tampon.seek(0)
    return ContentFile(tampon.read())


__all__ = [
    'ORGANISME', 'SERVICE', 'PAYS', 'MENTION_PROVISOIRE',
    'ligne', 'oui_non', 'styles', 'tableau', 'tableau_colonnes',
    'espace_signature', 'en_tete', 'construire',
]
