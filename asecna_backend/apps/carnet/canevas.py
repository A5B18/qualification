"""
Édition du carnet ARCEP (UC24 — télécharger le carnet validé).

⚠️ MISE EN PAGE PROVISOIRE, pour la même raison que les documents du lot 6 :
les canevas officiels de l'unité QIP n'ont pas été fournis. Les briques de
présentation viennent de `core/pdf.py` ; dès que les canevas officiels seront
communiqués, seuls ce module et `core/pdf.py` sont à reprendre.

Le carnet n'est pas stocké sous forme de fichier : il est **édité à la
demande** à partir des éléments consignés, puis imprimé et signé à la main
(RG10 — la validation est enregistrée dans l'application, la signature
manuscrite reste sur le papier).
"""

from __future__ import annotations

from django.utils import timezone
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer

from core import pdf as mise_en_page

TITRE = "Carnet ARCEP"


def contenu_carnet(carnet) -> dict:
    """
    Données structurées du carnet, partagées par l'aperçu et par le PDF :
    les deux montrent ainsi exactement la même chose.
    """
    agent = carnet.agent
    return {
        'agent': agent.getInformations() if agent is not None else None,
        'dateOuverture': carnet.dateOuverture,
        'valide': carnet.valide,
        'libelleEtat': carnet.libelleEtat,
        'dateValidation': carnet.dateValidation,
        'chefUnite': (
            carnet.chefUnite.getInformations() if carnet.chefUnite_id else None
        ),
        'nombreElements': carnet.nombreElements,
        'elements': [
            {
                'date': element.date,
                'nature': element.nature,
                'description': element.description,
                'dureeHeures': element.dureeHeures,
            }
            for element in carnet.getElements().order_by('date', 'id')
        ],
        'organisme': mise_en_page.ORGANISME,
        'service': mise_en_page.SERVICE,
    }


def engendrer_pdf(carnet):
    """
    Produit le PDF du carnet et le renvoie sous forme (nom, contenu).

    EF27 — le carnet se termine par un espace de signature : il est imprimé
    puis signé par le chef d'unité et par l'agent.
    """
    contenu = contenu_carnet(carnet)
    feuille = mise_en_page.styles()
    maintenant = timezone.localtime()
    agent = contenu['agent']

    elements = mise_en_page.en_tete(
        feuille, TITRE,
        sous_titre=f"Édité le {maintenant:%d/%m/%Y à %H:%M}",
        lieu_date=mise_en_page.date_en_toutes_lettres(maintenant),
    )

    # L'objet, comme sur toute pièce administrative : de quel carnet il s'agit.
    if agent is not None:
        elements += mise_en_page.objet(
            feuille,
            'Carnet ARCEP '
            + mise_en_page.de_(
                f"{agent['nomComplet']} (matricule {agent['matricule']})"
            ),
        )

    if agent is not None:
        elements += [
            Paragraph("Agent", feuille['TitreSection']),
            mise_en_page.tableau([
                mise_en_page.ligne('Matricule', agent['matricule']),
                mise_en_page.ligne('Nom et prénom', agent['nomComplet']),
                mise_en_page.ligne('Unité', agent['unite']),
                mise_en_page.ligne('Date de recrutement', agent['dateRecrutement']),
            ], feuille),
        ]

    elements += [
        Paragraph("Carnet", feuille['TitreSection']),
        mise_en_page.tableau([
            mise_en_page.ligne("Date d'ouverture", _date(contenu['dateOuverture'])),
            mise_en_page.ligne('Nombre d\'éléments', contenu['nombreElements']),
            mise_en_page.ligne('État', contenu['libelleEtat']),
            mise_en_page.ligne(
                'Validé le',
                _horodatage(contenu['dateValidation']),
            ),
            mise_en_page.ligne(
                "Validé par",
                (contenu['chefUnite'] or {}).get('nomComplet'),
            ),
        ], feuille),
    ]

    elements.append(Paragraph("Éléments consignés", feuille['TitreSection']))
    if contenu['elements']:
        lignes = [
            [
                _date(element['date']),
                Paragraph(element['nature'], feuille['Normal']),
                Paragraph(element['description'] or '—', feuille['Normal']),
                _heures(element['dureeHeures']),
            ]
            for element in contenu['elements']
        ]
        elements.append(mise_en_page.tableau_colonnes(
            ['Date', 'Nature', 'Description', 'Durée'],
            lignes,
            largeurs=(22 * mm, 45 * mm, 86 * mm, 17 * mm),
            feuille=feuille,
        ))
    else:
        elements.append(Paragraph('Aucun élément consigné.', feuille['Normal']))

    elements.append(Spacer(1, 4 * mm))
    elements.append(Paragraph(
        "Je certifie exactes les activités consignées dans le présent carnet.",
        feuille['Normal'],
    ))
    elements += mise_en_page.espace_signature(
        feuille, intitule="Visa du chef d'unité",
        qualite="Le Chef de l'unité QIP",
    )

    fichier = mise_en_page.construire(elements, TITRE, feuille=feuille)
    nom = f"carnetARCEP-{(agent or {}).get('matricule', 'agent')}-{maintenant:%Y%m%d-%H%M}.pdf"
    return nom, fichier


def _heures(valeur) -> str:
    """« 4.5 » → « 4,5 h ». Le point décimal anglais sortait tel quel."""
    nombre = float(valeur or 0)
    texte = f'{nombre:g}'.replace('.', ',')
    return f'{texte} h'


def _date(valeur):
    return valeur.strftime('%d/%m/%Y') if valeur else None


def _horodatage(valeur):
    if not valeur:
        return None
    return timezone.localtime(valeur).strftime('%d/%m/%Y à %H:%M')


__all__ = ['contenu_carnet', 'engendrer_pdf', 'TITRE']
