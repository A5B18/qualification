"""
Paramétrage de l'application : les valeurs métier réglables sans redéploiement.

**Pourquoi ce module.** Les règles de gestion fixent des nombres — un seuil de
réussite, une durée de période d'essai, une périodicité de maintien. Écrits en
dur dans `core/constantes.py`, ils obligeaient à reprendre le code et à
redéployer pour la moindre révision du règlement de l'unité. Ils vivent
désormais en base, et `core/constantes.py` n'en donne plus que la **valeur par
défaut** : tant qu'aucun administrateur n'y a touché, rien ne change.

**Ce qui n'est pas réglable, et pourquoi.** `RENOUVELLEMENTS_MAX` reste une
constante : elle est inscrite dans une contrainte de base (`CheckConstraint`)
et dans un validateur de champ, donc dans une migration. La changer en base
laisserait la contrainte PostgreSQL inchangée, et l'application refuserait des
valeurs que son propre écran de réglage vient d'autoriser. Un paramètre qui
ment est pire qu'une constante.

**Bornes.** Chaque paramètre porte un minimum et un maximum. Sans eux, un
seuil de réussite à 0 viderait RG5 de son sens sans qu'aucun contrôle ne s'y
oppose. Les bornes ne sont pas des règles du dossier : ce sont des garde-fous
contre la faute de frappe.

**Pas de cache.** La lecture fait une requête sur une table de quelques
lignes, indexée sur sa clé. Un cache mémoire aurait rendu la valeur
incohérente entre deux processus après un réglage — le genre de défaut qui ne
se voit qu'en production.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from core import constantes


@dataclass(frozen=True)
class Parametrable:
    """Description d'un paramètre : ce que l'écran affiche et ce qu'il accepte."""

    libelle: str
    aide: str
    defaut: Decimal | int
    minimum: Decimal | int
    maximum: Decimal | int
    unite: str = ''
    decimal: bool = False

    def convertir(self, brute):
        """Transforme la saisie en nombre, ou lève une erreur lisible."""
        try:
            valeur = Decimal(str(brute).strip().replace(',', '.'))
        except (InvalidOperation, AttributeError, TypeError):
            raise ValidationError(
                _("« %(valeur)s » n'est pas un nombre.") % {'valeur': brute}
            )
        if not self.decimal and valeur != valeur.to_integral_value():
            raise ValidationError(
                _('%(libelle)s doit être un nombre entier.')
                % {'libelle': self.libelle}
            )
        if not (Decimal(self.minimum) <= valeur <= Decimal(self.maximum)):
            raise ValidationError(
                _('%(libelle)s doit être comprise entre %(min)s et %(max)s.')
                % {'libelle': self.libelle, 'min': self.minimum, 'max': self.maximum}
            )
        return valeur if self.decimal else int(valeur)


#: Les paramètres réglables depuis l'écran d'administration.
#:
#: La clé est stable : elle sert de colonne en base et de champ dans l'API.
#: Le libellé et l'aide sont ce que l'administrateur lit — ils ne citent
#: aucun repère interne du dossier.
CATALOGUE: dict[str, Parametrable] = {
    'seuilReussite': Parametrable(
        libelle='Seuil de réussite',
        aide="Note minimale, sur 100, à partir de laquelle un résultat est "
             "réussi. S'applique à l'évaluation de fin de période d'essai, au "
             "mentorat, aux copies et au maintien de qualification.",
        defaut=constantes.SEUIL_REUSSITE,
        minimum=Decimal('1'), maximum=Decimal('100'),
        unite='/ 100', decimal=True,
    ),
    'dureePeriodeEssaiMois': Parametrable(
        libelle="Durée de la période d'essai",
        aide="Nombre de mois entre le début de la période d'essai et son "
             "terme. Un renouvellement ajoute la même durée.",
        defaut=constantes.DUREE_PERIODE_ESSAI_MOIS,
        minimum=1, maximum=24, unite='mois',
    ),
    'delaiEvaluationEssaiJours': Parametrable(
        libelle="Délai d'évaluation avant la fin d'essai",
        aide="Nombre de jours avant le terme de la période d'essai à partir "
             "duquel l'évaluation de fin d'essai est signalée comme due.",
        defaut=constantes.DELAI_EVALUATION_ESSAI_JOURS,
        minimum=1, maximum=180, unite='jours',
    ),
    'periodiciteMaintienAnnees': Parametrable(
        libelle='Périodicité du maintien de qualification',
        aide="Nombre d'années entre l'obtention d'une qualification — ou le "
             "dernier maintien réussi — et l'échéance suivante.",
        defaut=constantes.PERIODICITE_MAINTIEN_ANNEES,
        minimum=1, maximum=10, unite='ans',
    ),
    'alerteMaintienMois': Parametrable(
        libelle='Alerte avant échéance de maintien',
        aide="Nombre de mois avant l'échéance à partir duquel l'agent et son "
             "encadrement sont alertés.",
        defaut=constantes.ALERTE_MAINTIEN_MOIS,
        minimum=1, maximum=24, unite='mois',
    ),
    'tailleMaxFichierMo': Parametrable(
        libelle='Taille maximale des fichiers déposés',
        aide="Limite, en mégaoctets, de tout fichier déposé dans "
             "l'application : pièce de dossier, support de cours, photo.",
        defaut=constantes.TAILLE_MAX_FICHIER_OCTETS // (1024 * 1024),
        minimum=1, maximum=100, unite='Mo',
    ),
}


class CleInconnue(ValidationError):
    """Clé absente du catalogue : l'écran ne peut pas en inventer."""


def _description(cle: str) -> Parametrable:
    try:
        return CATALOGUE[cle]
    except KeyError:
        raise CleInconnue(
            _('Le paramètre « %(cle)s » n\'existe pas.') % {'cle': cle}
        )


def valeur(cle: str):
    """
    La valeur courante d'un paramètre : celle réglée en base, sinon le défaut.

    L'import du modèle est local : `core` est la couche technique et ne doit
    pas dépendre d'une application au chargement.
    """
    description = _description(cle)
    from apps.comptes.models import Parametre

    ligne = Parametre.objects.filter(cle=cle).first()
    if ligne is None:
        return description.defaut
    try:
        return description.convertir(ligne.valeur)
    except ValidationError:
        # Une valeur devenue hors bornes — catalogue resserré depuis — ne doit
        # pas faire tomber l'application : on retombe sur le défaut.
        return description.defaut


def definir(cle: str, brute, utilisateur=None):
    """Règle un paramètre et renvoie sa nouvelle valeur, contrôlée."""
    description = _description(cle)
    convertie = description.convertir(brute)

    from apps.comptes.models import Parametre

    Parametre.objects.update_or_create(
        cle=cle,
        defaults={'valeur': str(convertie), 'modifiePar': utilisateur},
    )
    return convertie


def reinitialiser(cle: str):
    """Rend un paramètre à sa valeur par défaut, en effaçant son réglage."""
    _description(cle)
    from apps.comptes.models import Parametre

    Parametre.objects.filter(cle=cle).delete()
    return CATALOGUE[cle].defaut


def tous() -> list[dict]:
    """
    L'état complet du paramétrage, tel que l'écran l'affiche.

    Une seule requête sert toutes les clés : une par paramètre aurait suffi
    ici, mais la liste est lue à chaque ouverture de l'écran.
    """
    from apps.comptes.models import Parametre

    reglages = {
        ligne.cle: ligne
        for ligne in Parametre.objects.select_related('modifiePar')
    }

    etat = []
    for cle, description in CATALOGUE.items():
        ligne = reglages.get(cle)
        courante = valeur(cle)
        etat.append({
            'cle': cle,
            'libelle': description.libelle,
            'aide': description.aide,
            'unite': description.unite,
            'valeur': str(courante),
            'defaut': str(description.defaut),
            'minimum': str(description.minimum),
            'maximum': str(description.maximum),
            'decimal': description.decimal,
            'personnalise': ligne is not None,
            'dateModification': ligne.dateModification if ligne else None,
            'modifiePar': (
                ligne.modifiePar.nomComplet
                if ligne and ligne.modifiePar_id else None
            ),
        })
    return etat


__all__ = [
    'CATALOGUE', 'CleInconnue', 'Parametrable',
    'definir', 'reinitialiser', 'tous', 'valeur',
]
