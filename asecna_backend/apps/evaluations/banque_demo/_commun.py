"""
Outils communs aux trois parties de la banque de démonstration.

Une question est décrite par le quadruplet
`(type, difficulté, énoncé, propositions)`, où `propositions` est une liste de
couples `(texte, correcte)` : exactement la forme que `donnees_demo` attend
déjà pour semer la banque.

**Les distracteurs sont tirés du même référentiel que la bonne réponse.** Une
question sur la bande de fréquence du VOR propose donc les bandes des autres
équipements, qui sont toutes plausibles. C'est ce qui sépare un QCM utilisable
d'un QCM dont la bonne réponse saute aux yeux parce qu'elle est la seule à
être formulée sérieusement.

**Le tirage est déterministe.** La graine est fixe : deux exécutions du semis
engendrent la même banque, dans le même ordre, avec les mêmes propositions au
même rang. Sans cela, une capture d'écran du mémoire ne serait pas
reproductible, et la relecture d'une question d'un jour sur l'autre
montrerait un énoncé différent.
"""

import random

# La date de constitution de la banque. Toute valeur ferait l'affaire : ce qui
# compte est qu'elle ne change plus.
GRAINE = 20261207


def melanger(valeurs, cle: str) -> list:
    """
    Mélange stable : la même clé rend toujours le même ordre.

    La clé est l'énoncé de la question, ce qui garantit que deux questions
    voisines ne reçoivent pas le même ordre de propositions — sinon la bonne
    réponse se retrouverait toujours au même rang, et l'écran de composition
    se laisserait deviner sans rien connaître du sujet.
    """
    alea = random.Random(f'{GRAINE}-{cle}')
    copie = list(valeurs)
    alea.shuffle(copie)
    return copie


def qcm(type_question: str, difficulte: int, enonce: str,
        bonne: str, distracteurs, maximum: int = 3) -> tuple:
    """
    Une question à choix unique.

    `distracteurs` est la **réserve** : on en retient au plus `maximum`, en
    écartant ceux qui répètent la bonne réponse. Deux propositions identiques
    rendraient la question incorrigible — l'agent aurait raison en cochant
    l'une ou l'autre, et le barème n'en reconnaîtrait qu'une.
    """
    retenus: list[str] = []
    for texte in melanger(distracteurs, enonce):
        if texte != bonne and texte not in retenus:
            retenus.append(texte)
        if len(retenus) == maximum:
            break

    if not retenus:
        raise ValueError(
            f"Aucun distracteur utilisable pour l'énoncé : {enonce!r}"
        )

    propositions = melanger(
        [(bonne, True)] + [(texte, False) for texte in retenus],
        enonce + '|ordre',
    )
    return (type_question, difficulte, enonce, propositions)


def vrai_faux(type_question: str, difficulte: int, enonce: str,
              vrai: bool = True) -> tuple:
    """
    Une question vrai/faux.

    L'ordre « Vrai puis Faux » est volontairement fixe : c'est la convention
    de lecture, et la mélanger n'apporterait rien — l'agent lit les deux
    propositions de toute façon.
    """
    return (type_question, difficulte, enonce, [('Vrai', vrai), ('Faux', not vrai)])


def colonne(referentiel, indice: int) -> list:
    """La colonne `indice` d'un référentiel, pour servir de réserve de distracteurs."""
    return [ligne[indice] for ligne in referentiel]


# =============================================================================
# Outils de langue
#
# Les énoncés sont assemblés à partir de morceaux : sans ces fonctions, les
# moules produisent « de le routeur », « Le mtbf » ou « Lorsque une liaison ».
# Une banque de mille questions ne se relit pas une à une — mieux vaut que les
# règles d'accord soient tenues par le code.
# =============================================================================

VOYELLES = 'aàâeéèêëiîïoôuùûühAÀÂEÉÈÊËIÎÏOÔUÙÛÜH'


def majuscule(texte: str) -> str:
    """
    Met la première lettre en capitale **sans toucher au reste**.

    `str.capitalize()` abaisse tout ce qui suit : « le MTBF » y devient
    « Le mtbf », et « le RSFTA (AFTN) » « Le rsfta (aftn) ». Les sigles sont
    partout dans cette banque ; la méthode de la bibliothèque standard n'est
    donc pas utilisable ici.
    """
    return texte[:1].upper() + texte[1:]


def de_(texte: str) -> str:
    """« de » élidé devant une voyelle : de_('attribuer') → « d'attribuer »."""
    return f"d'{texte}" if texte[:1] in VOYELLES else f"de {texte}"


def du(texte: str) -> str:
    """
    « de » contracté avec l'article du groupe : du('le routeur') → « du
    routeur », du('les moyens') → « des moyens », du('l'onduleur') → « de
    l'onduleur ».
    """
    if texte.startswith('le '):
        return f"du {texte[3:]}"
    if texte.startswith('les '):
        return f"des {texte[4:]}"
    if texte.startswith('la '):
        return f"de la {texte[3:]}"
    if texte.startswith("l'"):
        return f"de l'{texte[2:]}"
    return de_(texte)


def lorsque(texte: str) -> str:
    """« lorsque » élidé : lorsque('une liaison…') → « lorsqu'une liaison… »."""
    return f"lorsqu'{texte}" if texte[:1] in VOYELLES else f"lorsque {texte}"


def que(texte: str) -> str:
    """« que » élidé : que('un agent…') → « qu'un agent… »."""
    return f"qu'{texte}" if texte[:1] in VOYELLES else f"que {texte}"


def au(texte: str) -> str:
    """
    « à » contracté avec l'article du groupe : au('le DME') → « au DME »,
    au('les feux') → « aux feux », au("l'ADS-B") → « à l'ADS-B ».
    """
    if texte.startswith('le '):
        return f"au {texte[3:]}"
    if texte.startswith('les '):
        return f"aux {texte[4:]}"
    return f"à {texte}"
