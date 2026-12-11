"""
Édition de la copie corrigée (UC18 — téléchargement de la copie validée).

La mise en page suit les conventions de la rédaction administrative, comme
les documents du lot 6 et le carnet du lot 7 : les briques viennent de
`core/pdf.py`. Les canevas officiels de l'unité QIP n'ayant pas été
communiqués, c'est cette convention qui fait foi ; dès qu'ils le seront, seuls
ces modules sont à reprendre.

La copie n'est pas stockée sous forme de fichier : elle est **éditée à la
demande** à partir des réponses enregistrées, puis imprimée et signée à la
main (EF27 — la signature électronique est hors périmètre).

RG16 — une copie n'est éditée qu'une fois **validée** : avant cela la note
n'est pas définitive et ne doit pas quitter l'application.
"""

from __future__ import annotations

from django.utils import timezone
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether, Paragraph, Spacer, Table, TableStyle,
)

from core import pdf as mise_en_page
from core.constantes import seuil_reussite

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
        'organisme': f'{mise_en_page.ORGANISME} — {mise_en_page.ORGANISME_LONG}',
        'service': f'{mise_en_page.SERVICE} — {mise_en_page.UNITE}',
    })
    return details


def _synthese(contenu) -> str:
    """
    Le commentaire de synthèse sur l'agent, en tête de la copie.

    Comme sur les rapports, il est **tiré des données** et ne porte aucun
    jugement : l'appréciation revient à l'évaluateur, dont l'avis figure plus
    bas. Aucune formulation ne s'accorde en genre.
    """
    agent = contenu['agent'] or {}
    qui = (
        f"{agent.get('nomComplet')} (matricule {agent.get('matricule')})"
        if agent else "L'agent"
    )
    evaluation = contenu['evaluation']
    justes = sum(1 for r in contenu['reponses'] if r['correcte'])
    total = len(contenu['reponses'])

    phrases = [
        f"L'agent {qui} a composé l'épreuve « {evaluation['intitule']} » "
        f"({contenu['libelleTypeEvaluation'].lower()})."
    ]
    if total:
        phrases.append(
            f"Il y a répondu juste à {justes} question{'s' if justes > 1 else ''} "
            f"sur {total}."
        )
    if contenu['noteFinale'] is not None:
        verdict = (
            'la copie est donc réussie' if contenu['reussi']
            else "la copie n'est donc pas réussie" if contenu['reussi'] is False
            else 'le résultat reste à prononcer'
        )
        phrases.append(
            f"La note définitive est de "
            f"{mise_en_page.nombre(contenu['noteFinale'])} sur 100 ; le seuil "
            f"de réussite étant fixé à {mise_en_page.nombre(seuil_reussite())} "
            f"sur 100, {verdict}."
        )
    return ' '.join(phrases)


def engendrer_pdf(copie, pour_agent: bool = False):
    """
    Produit le PDF de la copie corrigée et le renvoie sous forme (nom, contenu).

    EF27 — la copie se termine par un espace de signature : elle est imprimée
    puis signée par l'évaluateur et par l'agent, qui en accuse réception.

    **Ce que porte une copie.** Le numéro de chaque question et la marque
    disant si la réponse était juste — jamais les énoncés, jamais les
    réponses attendues. Une copie téléchargée sortirait sinon un corrigé
    complet de cent questions, et la banque où elles sont tirées perdrait sa
    valeur dès la première session. Le détail des réponses reste consultable
    à l'écran par le correcteur, qui en a besoin pour son travail ; il ne
    quitte pas l'application.

    ``pour_agent`` ne commande plus que l'**identité** : l'agent ne voit ni le
    nom du correcteur, ni l'avis signé de son approbateur. La note lui est
    communiquée, pas la personne qui l'a portée.
    """
    contenu = contenu_copie(copie)
    feuille = mise_en_page.styles()
    maintenant = timezone.localtime()
    elements = elements_copie(contenu, feuille, maintenant, pour_agent=pour_agent)

    fichier = mise_en_page.construire(elements, TITRE, feuille=feuille)
    nom = (
        f"copieCorrigee-{(contenu['agent'] or {}).get('matricule', 'agent')}"
        f"-{maintenant:%Y%m%d-%H%M}.pdf"
    )
    return nom, fichier


def elements_copie(contenu, feuille, maintenant, pour_agent: bool = False):
    """
    Les blocs de la copie, avant assemblage en PDF.

    Exposé séparément pour que les tests vérifient **ce que chaque édition
    contient** sans lire un PDF rendu — lire le texte d'un PDF demanderait une
    dépendance de plus, comme le note `core/tests_pdf.py`.
    """
    elements = mise_en_page.en_tete(
        feuille, TITRE,
        sous_titre=f"Édité le {maintenant:%d/%m/%Y à %H:%M}",
        lieu_date=mise_en_page.date_en_toutes_lettres(maintenant),
    )

    # ── Agent ───────────────────────────────────────────────────────────────
    agent = contenu['agent']
    if agent is not None:
        elements += mise_en_page.objet(
            feuille,
            'Copie corrigée '
            + mise_en_page.de_(
                f"{agent['nomComplet']} (matricule {agent['matricule']})"
            ),
        )
        elements += [
            Paragraph('Agent', feuille['TitreSection']),
            mise_en_page.tableau([
                mise_en_page.ligne('Matricule', agent['matricule']),
                mise_en_page.ligne('Nom et prénom', agent['nomComplet']),
                mise_en_page.ligne('Unité', agent['unite']),
            ], feuille),
        ]

    elements += [
        Paragraph('Synthèse', feuille['TitreSection']),
        Paragraph(_synthese(contenu), feuille['Normal']),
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
            mise_en_page.ligne('Seuil de réussite', _note(seuil_reussite())),
            mise_en_page.ligne('Résultat', _resultat(contenu['reussi'])),
            # Le nom du correcteur ne figure que sur l'édition du dossier.
            *([] if pour_agent else [mise_en_page.ligne(
                'Correction validée par',
                (contenu['correcteur'] or {}).get('nomComplet'),
            )]),
        ], feuille),
    ]

    # ── Détail des réponses ─────────────────────────────────────────────────
    reponses = contenu['reponses']
    justes = sum(1 for r in reponses if r['correcte'])
    elements.append(Paragraph(
        f'Détail des réponses — {justes} juste{"s" if justes > 1 else ""} '
        f'sur {len(reponses)}' if reponses else 'Détail des réponses',
        feuille['TitreSection'],
    ))
    if reponses:
        elements.append(_grille_resultats(reponses, feuille))
    else:
        elements.append(Paragraph('Aucune réponse enregistrée.', feuille['Normal']))

    if reponses:
        elements.append(Spacer(1, 2 * mm))
        elements.append(Paragraph(
            '<font color="#0f766e">✓</font> réponse juste&nbsp;&nbsp;·&nbsp;&nbsp;'
            '<font color="#b91c1c">✗</font> réponse fausse',
            feuille['Mention'],
        ))

    # ── Avis portés sur la correction (UC17) ────────────────────────────────
    # Un avis est signé de son approbateur : il ne figure pas sur l'édition
    # remise à l'agent.
    if contenu['avis'] and not pour_agent:
        elements.append(Paragraph('Avis sur la correction', feuille['TitreSection']))
        for avis in contenu['avis']:
            elements.append(Paragraph(
                f"« {avis['commentaire'] } » — {avis['approbateur'] or 'approbateur'}"
                f", le {_horodatage(avis['date'])}",
                feuille['Normal'],
            ))
            elements.append(Spacer(1, 2 * mm))

    # La phrase de clôture et les deux espaces de signature forment un bloc :
    # séparés, ils laissaient une dernière page ne portant que les traits de
    # signature, sans une ligne indiquant ce que l'on signe.
    elements.append(Spacer(1, 3 * mm))
    elements.append(KeepTogether([
        Paragraph(
            "La note portée ci-dessus est définitive : la correction a été "
            "validée par l'évaluateur.",
            feuille['Normal'],
        ),
        *mise_en_page.espace_signature_double(
            feuille, "L'évaluateur", "L'agent (accusé de réception)",
        ),
    ]))

    return elements


#: Nombre de couples (numéro, marque) côte à côte sur la grille.
#: Cinq couples tiennent dans la justification et ramènent cent questions à
#: vingt lignes — une seule page, là où une liste verticale en aurait pris
#: trois.
COLONNES_GRILLE = 5


def _grille_resultats(reponses, feuille):
    """
    Le détail d'une copie : le numéro de chaque question et la marque disant
    si la réponse était juste.

    On doit pouvoir situer les erreurs et recompter la note ; la copie n'a pas
    à emporter le corrigé. Les énoncés et les réponses attendues sortiraient
    sinon de l'application à chaque téléchargement, et la banque où ils sont
    tirés perdrait sa valeur dès la première session.

    Les numéros se lisent **en colonnes** : la première colonne porte 1 à 20,
    la deuxième 21 à 40, et ainsi de suite. Rangés en lignes, il aurait fallu
    lire en zigzag pour suivre l'ordre de l'épreuve.
    """
    marques = [
        (str(rang), _marque(reponse['correcte'], feuille))
        for rang, reponse in enumerate(reponses, start=1)
    ]
    hauteur = -(-len(marques) // COLONNES_GRILLE)    # division par excès

    lignes = []
    for rang in range(hauteur):
        ligne = []
        for colonne in range(COLONNES_GRILLE):
            indice = colonne * hauteur + rang
            ligne.extend(marques[indice] if indice < len(marques) else ('', ''))
        lignes.append(ligne)

    entetes = ['N°', ''] * COLONNES_GRILLE
    cadre = Table(
        [entetes] + lignes,
        colWidths=[14 * mm, 20 * mm] * COLONNES_GRILLE,
        repeatRows=1,
        hAlign='LEFT',
    )
    style = [
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 0), (-1, 0), mise_en_page.FOND_ENTETE),
        ('TEXTCOLOR', (0, 0), (-1, 0), mise_en_page.MARINE),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('GRID', (0, 0), (-1, -1), 0.25, mise_en_page.TRAIT),
    ]
    # Un filet plus marqué sépare les blocs de vingt : sans lui, les dix
    # colonnes se confondaient et l'on perdait la correspondance numéro-marque.
    for colonne in range(1, COLONNES_GRILLE):
        style.append(
            ('LINEBEFORE', (2 * colonne, 0), (2 * colonne, -1), 0.9,
             mise_en_page.ARDOISE)
        )
    cadre.setStyle(TableStyle(style))
    return cadre


def _marque(correcte, feuille):
    """
    Le signe porté devant chaque question : ✓ en vert, ✗ en rouge.

    Une colonne « Juste : Oui / Non » en fin de ligne obligeait à parcourir
    toute la largeur pour savoir ce qu'il en était. Le signe se lit d'un coup
    d'œil, en face du numéro.

    Helvetica rend ces deux caractères ; ZapfDingbats, la police à symboles
    des PDF, ne les rendait qu'en carrés noirs — essayé, écarté.
    """
    couleur = '#0f766e' if correcte else '#b91c1c'
    symbole = '✓' if correcte else '✗'
    style = ParagraphStyle(
        name=f'Marque{correcte}', parent=feuille['Normal'],
        fontSize=11, leading=13, alignment=TA_CENTER,
    )
    return Paragraph(f'<font color="{couleur}"><b>{symbole}</b></font>', style)


def _horodatage(valeur):
    if not valeur:
        return None
    return timezone.localtime(valeur).strftime('%d/%m/%Y à %H:%M')


def _note(valeur):
    """« 82.00 » → « 82 / 100 ». Le formatage vient de la couche partagée."""
    if valeur is None:
        return None
    return f'{mise_en_page.nombre(valeur)} / 100'


def _resultat(valeur):
    if valeur is None:
        return 'Non calculé'
    return 'Réussi' if valeur else 'Non réussi'


__all__ = ['contenu_copie', 'elements_copie', 'engendrer_pdf', 'TITRE']
