"""
Constantes métier partagées.

RG5 — « Réussite à 70/100 au moins », avec le seuil dans une **constante
unique**. Toute évaluation chiffrée du projet s'y réfère : évaluation de fin de
période d'essai, mentorat, copies d'évaluation, maintien de qualification.
"""

from decimal import Decimal

#: RG5 — note minimale, sur 100, pour qu'un résultat soit réussi.
SEUIL_REUSSITE = Decimal('70')

#: RG1 / RG2 — durée de la période d'essai, et de son unique renouvellement.
DUREE_PERIODE_ESSAI_MOIS = 3

#: RG2 — nombre maximal de renouvellements d'une période d'essai.
RENOUVELLEMENTS_MAX = 1

#: RG3 — l'évaluation de fin d'essai a lieu deux semaines avant la fin.
DELAI_EVALUATION_ESSAI_JOURS = 14

#: RG20 — le maintien de qualification est dû deux ans après l'obtention
#: de la qualification ou après le dernier maintien réussi.
PERIODICITE_MAINTIEN_ANNEES = 2

#: RG20 — une alerte est émise trois mois avant l'échéance de maintien.
ALERTE_MAINTIEN_MOIS = 3

#: RG24 — taille maximale d'un fichier déposé.
TAILLE_MAX_FICHIER_OCTETS = 5 * 1024 * 1024


def est_reussi(note) -> bool:
    """RG5 — vrai si la note atteint le seuil de réussite."""
    if note is None:
        return False
    return Decimal(str(note)) >= SEUIL_REUSSITE
