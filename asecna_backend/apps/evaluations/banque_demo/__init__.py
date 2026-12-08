"""
Banque de questions de démonstration.

**Pourquoi un paquet, et non une liste dans `donnees_demo`.** La banque
demandée compte plus d'un millier de questions, réparties sur les trois
parties de l'évaluation d'essai (RG4). Écrite en dur dans la commande de
semis, elle en aurait triplé la longueur et noyé les autres étapes du jeu de
démonstration. Chaque partie a donc son module, et la commande ne fait plus
qu'appeler `construire()`.

**Comment les questions sont fabriquées.** Chaque module tient des
*référentiels* — des tables de faits réels du métier : bandes de fréquence de
l'Annexe 10, ports de l'IANA, couches du modèle OSI, unités du service MIRE,
règles de gestion du dossier — et des *moules* qui en tirent les énoncés dans
les deux sens (« quelle bande pour le VOR ? » et « quel équipement sur cette
bande ? »). Les distracteurs viennent du même référentiel que la bonne
réponse : c'est ce qui les rend plausibles.

**Ce qui est garanti :**

- la banque est **déterministe** — même contenu, même ordre, mêmes
  propositions au même rang d'une exécution à l'autre ;
- aucun énoncé n'est répété : `construire()` écarte les doublons ;
- les trois parties sont servies, chacune largement au-delà du tiers
  nécessaire à une évaluation d'essai de cent questions.

**Ce qui n'est pas garanti :** la banque ne prétend pas être un référentiel
d'examen. C'est un jeu de **démonstration**, destiné à remplir les écrans et
à rendre les captures du mémoire crédibles. Les connaissances évaluées sont
réelles ; le niveau et la pondération ne le sont pas.
"""

from . import generalites, technique, unite


def construire() -> list:
    """
    La banque complète, sous la forme attendue par `donnees_demo` :
    une liste de `(type, difficulté, énoncé, [(texte, correcte), …])`.

    Les doublons d'énoncé sont écartés — deux questions actives portant le
    même énoncé se retrouveraient toutes deux dans un tirage, et l'agent
    verrait deux fois la même question.
    """
    banque, vus = [], set()
    for question in (generalites.construire()
                     + technique.construire()
                     + unite.construire()):
        enonce = question[2]
        if enonce in vus:
            continue
        vus.add(enonce)
        banque.append(question)
    return banque


def repartition(banque=None) -> dict:
    """Le nombre de questions par partie — utile aux tests et au semis."""
    compte: dict[str, int] = {}
    for type_question, _difficulte, _enonce, _propositions in (banque or construire()):
        compte[type_question] = compte.get(type_question, 0) + 1
    return compte
