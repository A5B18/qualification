"""
Canevas des documents PDF (RG6, EF27).

Le dossier de développement est formel : « le rapport de période d'essai, le
bordereau d'envoi et le rapport de mentorat suivent les canevas de l'unité
QIP. Il faut fournir ces canevas à l'assistant, sinon il inventera une mise
en page. » Ces canevas n'ont pas été communiqués.

La mise en page ne les invente pas pour autant : elle reprend les
**conventions de la rédaction administrative** — timbre, lieu et date,
référence, objet, suscription, signature, ampliations, pagination — que
`core/pdf.py` fournit en briques. Le bordereau d'envoi suit en outre sa forme
réglementaire : un tableau « Nombre de pièces / Désignation des pièces /
Observations ».

Ce qu'exige la spécification est tenu :
  - les trois types de documents sont produits ;
  - chaque document se termine par un **espace de signature** (EF27) ;
  - le contenu provient des méthodes des modèles (getDonnees, getDetails).

Dès que les canevas officiels seront communiqués, seuls ce module et
`core/pdf.py` sont à reprendre : ni le modèle `Document`, ni les vues n'en
dépendent autrement que par `contenu_document()` et `engendrer_pdf()`.

Les briques communes sont dans `core/pdf.py`, afin que le carnet ARCEP
(lot 7) les réutilise sans que `carnet` dépende de `documents`.
"""

from __future__ import annotations

from django.utils import timezone
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, Spacer

from core import pdf as mise_en_page
from core.pdf import ORGANISME, PAYS, SERVICE  # noqa: F401 — API publique du module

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
        # L'aperçu à l'écran affiche ces deux lignes telles quelles : on y
        # met les formes longues, le timbre du PDF ayant sa propre mise en
        # page sur plusieurs lignes.
        'organisme': f'{ORGANISME} — {mise_en_page.ORGANISME_LONG}',
        'service': f'{SERVICE} — {mise_en_page.UNITE}',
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


def _jour(valeur) -> str:
    """Une date au format français, ou « … » si elle manque."""
    return valeur.strftime('%d/%m/%Y') if valeur else '…'


def _synthese_essai(donnees, agent) -> str:
    """
    Le commentaire de synthèse sur l'agent, en tête du rapport d'essai.

    Un rapport n'est pas un formulaire : après les tableaux, il doit dire en
    clair ce qu'il en est de l'agent. Le texte est **tiré des données**, non
    rédigé : l'appréciation personnelle reste à l'avis du chef d'unité et à
    celui du mentor, qui suivent.

    Aucune formulation ne s'accorde en genre — l'application n'enregistre pas
    le genre de l'agent, et « affecté(e) » n'a pas sa place sur une pièce
    officielle.
    """
    qui = f"{agent['nomComplet']} (matricule {agent['matricule']})" if agent else "L'agent"
    phrases = [
        f"L'agent {qui} relève de l'unité {(agent or {}).get('unite') or '—'}.",
        f"Sa période d'essai s'est déroulée du {_jour(donnees['dateDebut'])} "
        f"au {_jour(donnees['dateFin'])}",
    ]
    renouvellements = donnees.get('nombreRenouvellements') or 0
    phrases[-1] += (
        ', après un renouvellement.' if renouvellements
        else ", sans renouvellement."
    )

    if donnees.get('note') is not None:
        phrases.append(
            f"L'évaluation de fin de période lui attribue la note de "
            f"{mise_en_page.nombre(donnees['note'])} sur 100."
        )

    if donnees.get('contratRompu'):
        phrases.append("Le contrat a été rompu avant le terme de la période.")
    elif donnees.get('concluante') is True:
        phrases.append("La période d'essai est déclarée concluante.")
    elif donnees.get('concluante') is False:
        phrases.append("La période d'essai est déclarée non concluante.")
    else:
        phrases.append(
            "La période d'essai n'est pas close à la date du présent rapport."
        )
    return ' '.join(phrases)


def _synthese_mentorat(details, agent) -> str:
    """Le même commentaire, pour le rapport de fin de mentorat."""
    qui = f"{agent['nomComplet']} (matricule {agent['matricule']})" if agent else "L'agent"
    mentor = (details.get('mentor') or {}).get('nomComplet') or '—'
    phrases = [
        f"L'agent {qui} a bénéficié d'un accompagnement assuré par {mentor}, "
        f"du {_jour(details['dateDebut'])} au {_jour(details['dateFin'])}."
    ]
    if details.get('note') is not None:
        reussi = details.get('reussi')
        verdict = (
            'le mentorat est donc réussi' if reussi
            else "le mentorat n'est donc pas réussi" if reussi is False
            else 'le résultat reste à prononcer'
        )
        phrases.append(
            f"Le mentorat est évalué à {mise_en_page.nombre(details['note'])} "
            f"sur 100 ; le seuil de réussite étant fixé à 70 sur 100, "
            f"{verdict}."
        )
    else:
        phrases.append("Le mentorat n'a pas encore été noté.")
    return ' '.join(phrases)


def _sections_rapport_essai(periode) -> list:
    """Rapport de période d'essai, à partir de PeriodeEssai.getDonnees()."""
    donnees = periode.getDonnees()
    return [
        {
            # Le commentaire sur l'agent, avant les tableaux : c'est ce qu'un
            # lecteur pressé doit trouver en premier sur un rapport.
            'titre': 'Synthèse',
            'paragraphes': [('', _synthese_essai(donnees, donnees.get('agent')))],
        },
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
                       f"{mise_en_page.nombre(donnees['note'])} / 100" if donnees['note'] is not None else None),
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
    agent = mentorat.mentore.getInformations() if mentorat.mentore_id else None
    return [
        {
            'titre': 'Synthèse',
            'paragraphes': [('', _synthese_mentorat(details, agent))],
        },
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
                       f"{mise_en_page.nombre(details['note'])} / 100" if details['note'] is not None else None),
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
            # « Objet » redisait la ligne « Objet : » du haut du bordereau :
            # cette section décrit la formation, elle le dit.
            'titre': 'Formation concernée',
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


def _pieces_du_bordereau(formation) -> list:
    """
    Les lignes du tableau réglementaire : une par pièce transmise.

    Le bordereau énumère **ce qui est envoyé**, pas ce que contient le
    dossier : le destinataire doit pouvoir cocher ce qu'il a reçu. La colonne
    d'observations porte la mention d'acheminement.
    """
    agent = formation.agent
    pieces = list(agent.piecesDossier.all()) if agent is not None else []

    lignes = [[
        '1',
        f"Fiche de transmission — {formation.intitule}",
        'Pour attribution',
    ]]
    for piece in pieces:
        lignes.append([
            '1',
            piece.get_typePiece_display(),
            f"Déposée le {piece.dateDepot:%d/%m/%Y}",
        ])
    if not pieces:
        lignes.append(['—', 'Aucune pièce justificative au dossier', '—'])
    return lignes


# =============================================================================
# Génération du PDF
# =============================================================================

#: Qui signe quoi. La qualité est annoncée au-dessus du trait de signature ;
#: le nom, lui, est porté à la main au moment de signer.
SIGNATAIRE = {
    'rapportPeriodeEssai': "Le Chef de l'unité QIP",
    'rapportMentorat': 'Le Mentor',
    'bordereauEnvoi': "Le Chef de l'unité QIP",
}

#: Destinataire du bordereau d'envoi. Le représentant de l'ASECNA n'utilise
#: pas l'application (section 2 du dossier) : le dossier lui est transmis sur
#: papier, accompagné de ce bordereau.
DESTINATAIRE_BORDEREAU = (
    "Monsieur le Représentant de l'ASECNA<br/>au Burkina Faso"
)


def _objet_du_document(document, contenu) -> str:
    """La ligne « Objet : » — ce dont il est question, en une phrase."""
    agent = contenu['agent']
    qui = f"{agent['nomComplet']} (matricule {agent['matricule']})" if agent else "—"
    if document.type == 'rapportPeriodeEssai':
        return f"Rapport de fin de période d'essai {mise_en_page.de_(qui)}"
    if document.type == 'rapportMentorat':
        return f"Rapport de fin de mentorat {mise_en_page.de_(qui)}"
    if document.type == 'bordereauEnvoi':
        intitule = document.formation.intitule if document.formation_id else 'formation'
        return f"Transmission du dossier {mise_en_page.de_(qui)} — {intitule}"
    return contenu['libelleType']


def _rappel_formation(formation) -> str:
    """
    Le détail de la formation, en une phrase.

    Sur un bordereau, ce rappel tenait dans une section à quatre lignes qui
    poussait la signature sur une deuxième page presque vide. Un bordereau
    d'envoi est une feuille unique : le détail est donc résumé.
    """
    debut = formation.dateDebut.strftime('%d/%m/%Y') if formation.dateDebut else None
    fin = formation.dateFin.strftime('%d/%m/%Y') if formation.dateFin else None

    # Une formation encore en cours n'a pas de date de fin : « du 31/10 au … »
    # se lisait mal, et la phrase se terminait par « au …. ».
    if debut and fin:
        plage = f'du {debut} au {fin}'
    elif debut:
        plage = f'depuis le {debut}, non close'
    else:
        plage = 'dates non renseignées'

    return (
        f"<b>Formation :</b> {formation.intitule} "
        f"({formation.get_type_display().lower()}), {plage}. "
        f"<b>Résultat :</b> {mise_en_page.oui_non(formation.resultat)}."
    )


def engendrer_pdf(document):
    """
    Produit le PDF du document et le renvoie sous forme (nom, contenu).

    RG6 — la mise en page suit les conventions de la rédaction administrative,
    décrites en tête de module.
    EF27 — le document se termine par un espace de signature.
    """
    contenu = contenu_document(document)
    feuille = _styles()
    etabli_le = timezone.localtime(contenu['dateGeneration'])

    elements = mise_en_page.en_tete(
        feuille,
        contenu['libelleType'],
        sous_titre=f"Établi le {etabli_le:%d/%m/%Y à %H:%M}",
        lieu_date=mise_en_page.date_en_toutes_lettres(etabli_le),
    )

    # Le bordereau est une pièce **adressée** : il porte une suscription. Un
    # rapport, lui, est versé au dossier de l'agent et n'en porte pas.
    if document.type == 'bordereauEnvoi':
        elements += mise_en_page.suscription(feuille, DESTINATAIRE_BORDEREAU)

    elements += mise_en_page.objet(feuille, _objet_du_document(document, contenu))

    agent = contenu['agent']
    if agent is not None:
        elements += [
            Paragraph('Agent concerné', feuille['TitreSection']),
            _tableau([
                _ligne('Matricule', agent['matricule']),
                _ligne('Nom et prénom', agent['nomComplet']),
                _ligne('Unité', agent['unite']),
                _ligne('Date de recrutement', agent['dateRecrutement']),
            ], feuille),
        ]

    if document.type == 'bordereauEnvoi' and document.formation_id:
        elements += [
            Spacer(1, 4 * mm),
            Paragraph('Pièces transmises', feuille['TitreSection']),
            mise_en_page.tableau_bordereau(
                _pieces_du_bordereau(document.formation), feuille,
            ),
        ]

    # Le bordereau ne reprend pas les sections : ses pièces figurent déjà dans
    # le tableau réglementaire, et le détail de la formation tient en une
    # ligne. Les rapports, eux, sont faits de ces sections.
    sections = [] if document.type == 'bordereauEnvoi' else contenu['sections']
    for section in sections:
        elements.append(Paragraph(section['titre'], feuille['TitreSection']))
        if section.get('lignes'):
            elements.append(_tableau(section['lignes'], feuille))
        for intitule, texte in section.get('paragraphes', []):
            bloc = [Spacer(1, 3 * mm)]
            # Un paragraphe sans intitulé — la synthèse — se passe de sa ligne
            # en gras : le titre de section suffit.
            if intitule:
                bloc.append(Paragraph(f'<b>{intitule}</b>', feuille['Normal']))
            bloc.append(Paragraph(str(texte).replace(chr(10), '<br/>'),
                                  feuille['Normal']))
            # Insécable : « Avis du mentor » restait seul en bas d'une page,
            # son texte renvoyé à la suivante.
            elements.append(KeepTogether(bloc))

    if document.type == 'bordereauEnvoi' and document.formation_id:
        elements += [
            Spacer(1, 3 * mm),
            Paragraph(_rappel_formation(document.formation), feuille['Mention']),
        ]

    elements += _espace_signature(
        feuille, qualite=SIGNATAIRE.get(document.type, 'Le Chef de service'),
    )

    if document.type == 'bordereauEnvoi':
        elements += mise_en_page.ampliations(feuille, [
            "Dossier de l'agent",
            "Chrono de l'unité QIP",
        ])

    fichier = mise_en_page.construire(
        elements, contenu['libelleType'], feuille=feuille,
    )

    horodatage = etabli_le.strftime('%Y%m%d-%H%M')
    matricule = (agent or {}).get('matricule', 'document')
    nom = f"{document.type}-{matricule}-{horodatage}.pdf"
    return nom, fichier


__all__ = ['contenu_document', 'engendrer_pdf', 'PageBreak']
