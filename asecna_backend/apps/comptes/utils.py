"""
Utilitaires de l'application « comptes ».

Construction de l'identifiant de connexion (Question 1 de l'audit, tranchée) :
l'identifiant est **le prénom, un point, le nom**, en minuscules et sans
accents. Il reste distinct du matricule professionnel, comme le prévoit le
diagramme de classes.

    Alassane ZONGO        → alassane.zongo
    Fatoumata KABORÉ      → fatoumata.kabore
    Jean-Pierre DA SILVA  → jean-pierre.da-silva
"""

from __future__ import annotations

import re
import unicodedata


def normaliser(texte: str) -> str:
    """
    Réduit un nom ou un prénom à sa forme utilisable dans un identifiant.

    Retire les accents, passe en minuscules, remplace les espaces et les
    apostrophes par un tiret, et supprime tout autre caractère.
    """
    if not texte:
        return ''
    # Décompose les caractères accentués puis retire les diacritiques.
    sans_accents = ''.join(
        caractere
        for caractere in unicodedata.normalize('NFD', texte)
        if unicodedata.category(caractere) != 'Mn'
    )
    minuscules = sans_accents.lower().strip()
    # Les séparateurs internes (espace, apostrophe, tiret bas) deviennent un tiret.
    avec_tirets = re.sub(r"[\s'’_]+", '-', minuscules)
    # On ne garde que les lettres, les chiffres et le tiret.
    nettoye = re.sub(r'[^a-z0-9-]', '', avec_tirets)
    # Pas de tirets en double ni en bordure.
    return re.sub(r'-{2,}', '-', nettoye).strip('-')


def construire_identifiant(prenom: str, nom: str, exclure_pk=None) -> str:
    """
    Construit un identifiant « prenom.nom » unique.

    En cas d'homonymie, un numéro est ajouté : `issa.sawadogo`,
    `issa.sawadogo2`, `issa.sawadogo3`…

    :param exclure_pk: clé primaire à ignorer dans le contrôle d'unicité
                       (utile lors de la modification d'un utilisateur).
    """
    from .models import Utilisateur

    base = f'{normaliser(prenom)}.{normaliser(nom)}'.strip('.')
    if not base or base == '.':
        raise ValueError(
            "Impossible de construire un identifiant : prénom et nom sont vides."
        )

    candidat = base
    compteur = 1
    while True:
        occupants = Utilisateur.objects.filter(identifiant=candidat)
        if exclure_pk is not None:
            occupants = occupants.exclude(pk=exclure_pk)
        if not occupants.exists():
            return candidat
        compteur += 1
        candidat = f'{base}{compteur}'
