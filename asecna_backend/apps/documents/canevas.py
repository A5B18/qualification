"""
Canevas des documents PDF (RG6, EF27).

⚠️ MISE EN PAGE PROVISOIRE.

Le dossier de développement est formel : « le rapport de période d'essai, le
bordereau d'envoi et le rapport de mentorat suivent les canevas de l'unité
QIP. Il faut fournir ces canevas à l'assistant, sinon il inventera une mise
en page. » Ces canevas n'ont pas été fournis.

La mise en page ci-dessous est donc une **proposition**, construite à partir
des données que le modèle rend disponibles. Elle respecte ce qui est exigé par
la spécification :
  - les trois types de documents sont produits ;
  - chaque document se termine par un **espace de signature** (EF27) ;
  - le contenu provient des méthodes des modèles (getDonnees, getDetails).

Dès que les canevas officiels seront communiqués, seuls ce module et
`core/pdf.py` sont à reprendre : ni le modèle `Document`, ni les vues n'en
dépendent autrement que par `contenu_document()` et `engendrer_pdf()`.

Les briques de présentation communes aux PDF de l'application (en-tête,
tableaux, espace de signature) sont dans `core/pdf.py`, afin que le carnet
ARCEP (lot 7) les réutilise sans que `carnet` dépende de `documents`.
"""

from __future__ import annotations

from django.utils import timezone
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, Spacer

from core import pdf as mise_en_page
from core.pdf import ORGANISME, PAYS, SERVICE

# Noms privés conservés : ils sont utilisés par les tests du lot 6 et par les
# fonctions de ce module.
_ligne = mise_en_page.ligne
_oui_non = mise_en_page.oui_non
_styles = mise_en_page.styles
_espace_signature = mise_en_page.espace_signature


def _tableau(lignes, feuille=None):
    return mise_en_page.tableau(lignes, feuille)


# =============================================================================
# Contenu : ce que chaque type de document présente
# =============================================================================


def contenu_document(document) -> dict:
    """
    DS13 — getContenu() : données structurées du document.

    Utilisé à la fois par l'aperçu de l'écran de validation et par la
    génération du PDF, pour que les deux montrent exactement la même chose.
    """
    agent = document.agent
    commun = {
        'type': document.type,
        'libelleType': document.get_type_display(),
        'statut': document.statut,
        'libelleStatut': document.get_statut_display(),
        'dateGeneration': document.dateGeneration,
        'agent': agent.getInformations() if agent is not None else None,
        'organisme': ORGANISME,
        'service': SERVICE,
    }

    if document.periodeEssai_id:
        commun['sections'] = _sections_rapport_essai(document.periodeEssai)
    elif document.mentorat_id:
        commun['sections'] = _sections_rapport_mentorat(document.mentorat)
    elif document.formation_id:
        commun['sections'] = _sections_bordereau(document.formation)
    else:
        commun['sections'] = []

    return commun


def _sections_rapport_essai(periode) -> list:
    """Rapport de période d'essai, à partir de PeriodeEssai.getDonnees()."""
    donnees = periode.getDonnees()
    return [
        {
            'titre': "Période d'essai",
            'lignes': [
                _ligne('Date de début', donnees['dateDebut']),
                _ligne('Date de fin', donnees['dateFin']),
                _ligne('Renouvellements', f"{donnees['nombreRenouvellements']} / 1"),
                _ligne('Date prévue de l\'évaluation', donnees['dateEvaluationPrevue']),
            ],
        },
        {
            'titre': 'Résultat',
            'lignes': [
                _ligne('Note obtenue',
                       f"{donnees['note']} / 100" if donnees['note'] is not None else None),
                _ligne('Période concluante', _oui_non(donnees['concluante'])),
                _ligne('Contrat rompu', _oui_non(donnees['contratRompu'])),
            ],
        },
        {
            'titre': 'Avis',
            'paragraphes': [
                ("Avis du chef d'unité", donnees['avisChefUnite'] or 'Néant'),
                ('Avis du mentor', donnees['avisMentor'] or 'Néant'),
            ],
        },
    ]


def _sections_rapport_mentorat(mentorat) -> list:
    """Rapport de mentorat, à partir de Mentorat.getDetails()."""
    details = mentorat.getDetails()
    return [
        {
            'titre': 'Mentorat',
            'lignes': [
                _ligne('Mentor', details['mentor']['nomComplet']),
                _ligne('Date de début', details['dateDebut']),
                _ligne('Date de fin', details['dateFin']),
            ],
        },
        {
            'titre': 'Résultat',
            'lignes': [
                _ligne('Note obtenue',
                       f"{details['note']} / 100" if details['note'] is not None else None),
                _ligne('Mentorat réussi', _oui_non(details['reussi'])),
            ],
        },
        {
            'titre': 'Objectifs et appréciation',
            'paragraphes': [
                ('Objectifs', details['objectifs'] or 'Néant'),
                ('Observations du mentor', details['observations'] or 'Néant'),
                ('Appréciation', details['appreciation'] or 'Néant'),
            ],
        },
    ]


def _sections_bordereau(formation) -> list:
    """
    Bordereau d'envoi, à partir d'une formation.

    Le bordereau accompagne l'envoi du dossier au représentant de l'ASECNA,
    qui n'utilise pas l'application (section 2 du dossier) : il est donc
    imprimé puis signé à la main.
    """
    agent = formation.agent
    pieces = list(agent.piecesDossier.all()) if agent is not None else []
    return [
        {
            'titre': 'Objet',
            'lignes': [
                _ligne('Formation', formation.intitule),
                _ligne('Type', formation.get_type_display()),
                # Construite ici, la plage echappait au formatage de `_ligne`
                # et sortait en ISO : chaque borne est donc formatee a part.
                _ligne('Période', '{} → {}'.format(
                    formation.dateDebut.strftime('%d/%m/%Y') if formation.dateDebut else '…',
                    formation.dateFin.strftime('%d/%m/%Y') if formation.dateFin else '…',
                )),
                _ligne('Résultat', _oui_non(formation.resultat)),
            ],
        },
        {
            'titre': 'Pièces jointes',
            'lignes': (
                [_ligne(piece.get_typePiece_display(),
                        piece.dateDepot.strftime('%d/%m/%Y')) for piece in pieces]
                or [['Aucune pièce déposée', '—']]
            ),
        },
    ]


# =============================================================================
# Génération du PDF
# =============================================================================

def engendrer_pdf(document):
    """
    Produit le PDF du document et le renvoie sous forme (nom, contenu).

    RG6 — mise en page provisoire, voir l'avertissement en tête de module.
    EF27 — le document se termine par un espace de signature.
    """
    contenu = contenu_document(document)
    feuille = _styles()

    elements = mise_en_page.en_tete(
        feuille,
        contenu['libelleType'],
        f"Établi le {timezone.localtime(contenu['dateGeneration']):%d/%m/%Y à %H:%M}",
    )

    agent = contenu['agent']
    if agent is not None:
        elements += [
            Paragraph("Agent concerné", feuille['TitreSection']),
            _tableau([
                _ligne('Matricule', agent['matricule']),
                _ligne('Nom et prénom', agent['nomComplet']),
                _ligne('Unité', agent['unite']),
                _ligne('Date de recrutement', agent['dateRecrutement']),
            ], feuille),
        ]

    for section in contenu['sections']:
        elements.append(Paragraph(section['titre'], feuille['TitreSection']))
        if section.get('lignes'):
            elements.append(_tableau(section['lignes'], feuille))
        for intitule, texte in section.get('paragraphes', []):
            elements.append(Spacer(1, 3 * mm))
            elements.append(Paragraph(f'<b>{intitule}</b>', feuille['Normal']))
            elements.append(Paragraph(str(texte).replace('\n', '<br/>'), feuille['Normal']))

    elements += _espace_signature(feuille)

    fichier = mise_en_page.construire(elements, contenu['libelleType'], feuille=feuille)

    horodatage = timezone.localtime(contenu['dateGeneration']).strftime('%Y%m%d-%H%M')
    matricule = (agent or {}).get('matricule', 'document')
    nom = f"{document.type}-{matricule}-{horodatage}.pdf"
    return nom, fichier


__all__ = ['contenu_document', 'engendrer_pdf', 'PageBreak']
