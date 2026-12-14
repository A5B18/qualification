"""
Freinage des tentatives de connexion répétées.

**Le trou que ce module ferme.** RG12 fait journaliser chaque échec de
connexion, mais journaliser n'est pas freiner : rien n'empêchait un script
d'essayer dix mille mots de passe sur un identifiant connu. Les validateurs de
Django imposent huit caractères ; huit caractères sans limite de débit se
cassent par épuisement.

**Pourquoi le journal plutôt qu'un cache.** Django REST Framework sait limiter
le débit, mais sa limitation s'appuie sur le cache, et le cache par défaut est
local au processus : avec plusieurs ouvriers Gunicorn, chacun compterait de son
côté, et un redémarrage remettrait les compteurs à zéro. `JournalConnexion` est
déjà en base, déjà indexé sur la date, et déjà alimenté par RG12. Compter là où
les échecs sont écrits évite d'inventer un second registre qui pourrait le
contredire.

**Pourquoi le couple identifiant + adresse, et pas l'identifiant seul.**
Verrouiller un identifiant seul offrirait à n'importe qui un moyen de priver un
agent de son compte : cinq essais ratés et le voilà dehors jusqu'au dégel. Le
verrou porte donc sur le couple (identifiant, adresse IP) — la machine qui
s'acharne est arrêtée, le poste de l'agent légitime ne l'est pas. Un second
plafond, plus large, arrête la machine qui balaie beaucoup d'identifiants
depuis une seule adresse.

**Pourquoi un verrou qui expire.** Un verrou définitif transformerait la
protection en panne : l'agent qui s'est trompé cinq fois attendrait
l'administrateur. Un quart d'heure rend l'essai systématique impraticable
— cinq essais par quart d'heure, soit moins de cinq cents par jour — sans
immobiliser personne durablement.

**Pourquoi le verrou se prolonge.** Une tentative refusée par le verrou est
elle-même journalisée : l'administrateur doit voir dans UC5 que quelqu'un a
continué de frapper. Le délai se compte depuis le dernier échec, pas depuis le
premier : s'acharner pendant le verrou le repousse d'autant.
"""

from __future__ import annotations

import datetime

from django.utils import timezone

#: Échecs tolérés pour un même identifiant depuis une même adresse.
TENTATIVES_MAX_PAR_COMPTE = 5

#: Échecs tolérés depuis une même adresse, tous identifiants confondus.
#: Plus haut que le précédent : un poste peut servir à plusieurs agents, et une
#: succession d'erreurs de frappe ne doit pas passer pour une attaque.
TENTATIVES_MAX_PAR_ADRESSE = 20

#: Durée du verrou, et fenêtre sur laquelle les échecs sont comptés.
DUREE_VERROU_MINUTES = 15


def _filtre_adresse(adresseIP: str | None) -> dict:
    """
    Restriction à une machine.

    Sans adresse — cas qui ne se produit qu'en l'absence de `REMOTE_ADDR` — on
    regroupe toutes les requêtes anonymes dans le même seau plutôt que de
    retomber sur l'identifiant seul, qui rouvrirait la porte au blocage de
    compte par un tiers.
    """
    if adresseIP:
        return {'adresseIP': adresseIP}
    return {'adresseIP__isnull': True}


def verrou_connexion(identifiant: str, adresseIP: str | None) -> int:
    """
    Secondes restant à attendre avant une nouvelle tentative ; 0 si elle est
    autorisée.

    Les deux plafonds sont examinés dans l'ordre : le compte d'abord, puis
    l'adresse. Le délai renvoyé court depuis le dernier échec du seau qui a
    déclenché le verrou.
    """
    from .models import JournalConnexion, ResultatConnexion

    maintenant = timezone.now()
    verrou = datetime.timedelta(minutes=DUREE_VERROU_MINUTES)
    depuis = maintenant - verrou

    echecsDeLAdresse = JournalConnexion.objects.filter(
        resultat=ResultatConnexion.ECHEC,
        dateHeure__gte=depuis,
        **_filtre_adresse(adresseIP),
    )

    # Une connexion réussie solde les échecs qui la précèdent : l'agent qui
    # s'est trompé deux fois puis est entré repart de zéro.
    dernierSucces = (
        JournalConnexion.objects
        .filter(
            resultat=ResultatConnexion.SUCCES,
            identifiantSaisi__iexact=identifiant,
            dateHeure__gte=depuis,
        )
        .order_by('-dateHeure')
        .values_list('dateHeure', flat=True)
        .first()
    )

    echecsDuCompte = echecsDeLAdresse.filter(identifiantSaisi__iexact=identifiant)
    if dernierSucces is not None:
        echecsDuCompte = echecsDuCompte.filter(dateHeure__gt=dernierSucces)

    for echecs, plafond in (
        (echecsDuCompte, TENTATIVES_MAX_PAR_COMPTE),
        (echecsDeLAdresse, TENTATIVES_MAX_PAR_ADRESSE),
    ):
        if echecs.count() < plafond:
            continue
        dernier = (
            echecs.order_by('-dateHeure')
            .values_list('dateHeure', flat=True)
            .first()
        )
        reste = (dernier + verrou) - maintenant
        # Au moins une seconde : renvoyer 0 voudrait dire « réessayez », ce
        # qui contredirait la réponse 429 qu'on s'apprête à émettre.
        return max(1, int(reste.total_seconds()))

    return 0


def journaliser_tentative_bloquee(request, identifiant: str) -> None:
    """
    Inscrit au journal une tentative refusée par le verrou (RG12, UC5).

    `authenticate()` n'est pas appelé dans ce cas : aucun signal
    `user_login_failed` n'est émis, l'écriture se fait donc ici.
    """
    import logging

    from .models import JournalConnexion, ResultatConnexion
    from .signals import adresse_ip, navigateur

    try:
        JournalConnexion.objects.create(
            utilisateur=None,
            identifiantSaisi=str(identifiant)[:50],
            resultat=ResultatConnexion.ECHEC,
            adresseIP=adresse_ip(request),
            navigateur=navigateur(request),
        )
    except Exception:
        # Comme pour les signaux : un journal raté ne doit jamais changer la
        # réponse rendue à l'appelant.
        logging.getLogger(__name__).warning(
            "Impossible de journaliser la tentative bloquée.", exc_info=True,
        )


def delai_lisible(secondes: int) -> str:
    """Formule le délai d'attente tel qu'il s'affiche à l'écran de connexion."""
    if secondes < 60:
        return "moins d'une minute"
    minutes = -(-secondes // 60)          # arrondi au supérieur
    return '1 minute' if minutes == 1 else f'{minutes} minutes'


__all__ = [
    'DUREE_VERROU_MINUTES',
    'TENTATIVES_MAX_PAR_ADRESSE',
    'TENTATIVES_MAX_PAR_COMPTE',
    'delai_lisible',
    'journaliser_tentative_bloquee',
    'verrou_connexion',
]
