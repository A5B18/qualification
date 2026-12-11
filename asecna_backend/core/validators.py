"""
Validateurs métier partagés.
"""

import re
from django.core.exceptions import ValidationError


# =============================================================================
# Format du matricule ASECNA
# =============================================================================

MATRICULE_PATTERN = re.compile(r'^ASE-\d{4}-\d{4}$')


def validate_matricule(value: str):
    """
    Valide le format du matricule ASECNA : ASE-YYYY-NNNN.

    Format confirme par l'unite QIP (question 2 de l'audit, tranchee) :
    il est conserve tel quel.
    Exemples valides : ASE-2024-0001, ASE-1998-9999
    """
    if not MATRICULE_PATTERN.match(value):
        raise ValidationError(
            f"Le matricule '{value}' est invalide. "
            "Format attendu : ASE-YYYY-NNNN (ex: ASE-2024-0001)"
        )


# =============================================================================
# Score (0-100)
# =============================================================================

def validate_score(value):
    """Valide qu'un score est compris entre 0 et 100."""
    if not (0 <= value <= 100):
        raise ValidationError(f"Le score {value} doit être compris entre 0 et 100.")


# =============================================================================
# Numéro de téléphone (format international simplifié)
# =============================================================================

PHONE_PATTERN = re.compile(r'^\+?[1-9]\d{7,14}$')


def validate_phone(value: str):
    """Valide un numéro de téléphone au format international."""
    if value and not PHONE_PATTERN.match(value.replace(' ', '')):
        raise ValidationError(
            f"Le numéro de téléphone '{value}' est invalide. "
            "Format attendu : +221771234567"
        )


# =============================================================================
# Taille des fichiers déposés (RG24)
# =============================================================================

def valider_taille_fichier(fichier):
    """
    RG24 — un fichier déposé ne doit pas dépasser la taille autorisée.

    Appliqué sur PieceDossier.fichier (UC26) et Cours.fichier (UC19). La
    limite est réglable depuis l'écran de paramétrage ; 5 Mo par défaut.
    """
    from core.parametres import valeur

    taille = getattr(fichier, 'size', None)
    if taille is None:
        return
    limite_octets = int(valeur('tailleMaxFichierMo')) * 1024 * 1024
    if taille > limite_octets:
        limite_mo = limite_octets / (1024 * 1024)
        taille_mo = taille / (1024 * 1024)
        raise ValidationError(
            f"Le fichier fait {taille_mo:.1f} Mo : la taille maximale autorisée "
            f"est de {limite_mo:.0f} Mo."
        )


# =============================================================================
# Arithmétique de dates (RG1, RG2, RG20)
# =============================================================================

def ajouter_mois(depart, nombre_de_mois: int):
    """
    Ajoute un nombre de mois à une date, en calant sur la fin de mois.

    Le 31 janvier + 1 mois donne le 28 (ou 29) février : c'est le comportement
    attendu pour une période d'essai de 3 mois (RG1) ou une échéance de
    maintien (RG20), et il évite d'ajouter une dépendance à dateutil.
    """
    import calendar

    if depart is None:
        return None
    total = depart.month - 1 + nombre_de_mois
    annee = depart.year + total // 12
    mois = total % 12 + 1
    jour = min(depart.day, calendar.monthrange(annee, mois)[1])
    return depart.replace(year=annee, month=mois, day=jour)


def ajouter_annees(depart, nombre_d_annees: int):
    """Ajoute un nombre d'années à une date (RG20 : échéance à +2 ans)."""
    return ajouter_mois(depart, nombre_d_annees * 12)
