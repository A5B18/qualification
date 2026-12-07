"""
Édition de la copie corrigée (UC18 — téléchargement de la copie validée).

⚠️ MISE EN PAGE PROVISOIRE, pour la même raison que les documents du lot 6 et
le carnet du lot 7 : les canevas officiels de l'unité QIP n'ont pas été
fournis. Les briques de présentation viennent de `core/pdf.py` ; dès que les
canevas officiels seront communiqués, seuls ces modules sont à reprendre.

La copie n'est pas stockée sous forme de fichier : elle est **éditée à la
demande** à partir des réponses enregistrées, puis imprimée et signée à la
main (EF27 — la signature électronique est hors périmètre).

RG16 — une copie n'est éditée qu'une fois **validée** : avant cela la note
n'est pas définitive et ne doit pas quitter l'application.
"""

from __future__ import annotations

from django.utils import timezone
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer

from core import pdf as mise_en_page
from core.constantes import SEUIL_REUSSITE

TITRE = "Copie corrigée"


def contenu_copie(copie) -> dict:
    """
    Données structurées de la copie corrigée, partagées par l'aperçu
    (`getDetails()`) et par le PDF : les deux montrent la même chose.
    """
    details = copie.getDetails()
    details.update({
        'libelleStatut': copie.get_statut_display(),
        'libelleTypeEvaluation': copie.evaluation.get_type_display(),
        'dateCorrection': copie.dateCorrection,
        'correcteur': (
            copie.correcteur.getInformations() if copie.correcteur_id else None
        ),
        'avis': [
            {
                'commentaire': avis.commentaire,
                'approbateur': (
                    avis.approbateur.nomComplet if avis.approbateur_id else None
                ),
                'date': avis.date,
            }
            for avis in copie.avis.select_related('approbateur').order_by('date')
        ],
        'organisme': mise_en_page.ORGANISME,
        'service': mise_en_page.SERVICE,
    })
    return details


def engendrer_pdf(copie):
    """
    Produit le PDF de la copie corrigée et le renvoie sous forme (nom, contenu).

    EF27 — la copie se termine par un espace de signature : elle est imprimée
    puis signée par l'évaluateur et par l'agent, qui en accuse réception.
    """
    contenu = contenu_copie(copie)
    feuille = mise_en_page.styles()
    maintenant = timezone.localtime()

    elements = mise_en_page.en_tete(
        feuille, TITRE, f"Édité le {maintenant:%d/%m/%Y à %H:%M}",
    )

    # ── Agent ───────────────────────────────────────────────────────────────
    agent = contenu['agent']
    if agent is not None:
        elements += [
            Paragraph('Agent', feuille['TitreSection']),
            mise_en_page.tableau([
                mise_en_page.ligne('Matricule', agent['matricule']),
                mise_en_page.ligne('Nom et prénom', agent['nomComplet']),
                mise_en_page.ligne('Unité', agent['unite']),
            ], feuille),
        ]

    # ── Évaluation et résultat ──────────────────────────────────────────────
    evaluation = contenu['evaluation']
    elements += [
        Paragraph('Évaluation', feuille['TitreSection']),
        mise_en_page.tableau([
            mise_en_page.ligne('Intitulé', evaluation['intitule']),
            mise_en_page.ligne('Type', contenu['libelleTypeEvaluation']),
            mise_en_page.ligne('Copie soumise le', _horodatage(contenu['dateSoumission'])),
            mise_en_page.ligne('Corrigée le', _horodatage(contenu['dateCorrection'])),
            mise_en_page.ligne('État', contenu['libelleStatut']),
        ], feuille),
        Paragraph('Résultat', feuille['TitreSection']),
        mise_en_page.tableau([
            mise_en_page.ligne('Note définitive', _note(contenu['noteFinale'])),
            mise_en_page.ligne('Seuil de réussite', f'{_entier(SEUIL_REUSSITE)} / 100'),
            mise_en_page.ligne('Résultat', _resultat(contenu['reussi'])),
            mise_en_page.ligne(
                'Correction validée par',
                (contenu['correcteur'] or {}).get('nomComplet'),
            ),
        ], feuille),
    ]

    # ── Détail des réponses ─────────────────────────────────────────────────
    elements.append(Paragraph('Détail des réponses', feuille['TitreSection']))
    reponses = contenu['reponses']
    if reponses:
        lignes = [
            [
                str(rang),
                Paragraph(reponse['question'], feuille['Normal']),
                Paragraph(
                    ' / '.join(reponse['propositionsChoisies']) or 'Aucune réponse',
                    feuille['Normal'],
                ),
                Paragraph(
                    ' / '.join(reponse['propositionsAttendues']) or '—',
                    feuille['Normal'],
                ),
                'Oui' if reponse['correcte'] else 'Non',
            ]
            for rang, reponse in enumerate(reponses, start=1)
        ]
        elements.append(mise_en_page.tableau_colonnes(
            ['N°', 'Question', 'Réponse donnée', 'Réponse attendue', 'Juste'],
            lignes,
            largeurs=(8 * mm, 57 * mm, 42 * mm, 42 * mm, 16 * mm),
        ))
    else:
        elements.append(Paragraph('Aucune réponse enregistrée.', feuille['Normal']))

    # ── Avis portés sur la correction (UC17) ────────────────────────────────
    if contenu['avis']:
        elements.append(Paragraph('Avis sur la correction', feuille['TitreSection']))
        for avis in contenu['avis']:
            elements.append(Paragraph(
                f"« {avis['commentaire'] } » — {avis['approbateur'] or 'approbateur'}"
                f", le {_horodatage(avis['date'])}",
                feuille['Normal'],
            ))
            elements.append(Spacer(1, 2 * mm))

    elements.append(Spacer(1, 4 * mm))
    elements.append(Paragraph(
        "La note portée ci-dessus est définitive : la correction a été validée "
        "par l'évaluateur (RG16).",
        feuille['Normal'],
    ))
    elements += mise_en_page.espace_signature(
        feuille, intitule="Visa de l'évaluateur et accusé de réception de l'agent",
    )

    fichier = mise_en_page.construire(elements, TITRE, feuille=feuille)
    nom = (
        f"copieCorrigee-{(agent or {}).get('matricule', 'agent')}"
        f"-{maintenant:%Y%m%d-%H%M}.pdf"
    )
    return nom, fichier


def _horodatage(valeur):
    if not valeur:
        return None
    return timezone.localtime(valeur).strftime('%d/%m/%Y à %H:%M')


def _entier(valeur):
    """Une note se lit « 82 » et non « 82.00 » : les zéros inutiles tombent."""
    from decimal import Decimal

    return f'{Decimal(str(valeur)).normalize():f}'


def _note(valeur):
    if valeur is None:
        return None
    return f'{_entier(valeur)} / 100'


def _resultat(valeur):
    if valeur is None:
        return 'Non calculé'
    return 'Réussi' if valeur else 'Non réussi'


__all__ = ['contenu_copie', 'engendrer_pdf', 'TITRE']
