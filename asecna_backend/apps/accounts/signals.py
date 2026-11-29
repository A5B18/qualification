"""
Signaux Django pour l'app accounts.

Signal principal :
  - Quand AgentProfile passe au statut QUALIFIED,
    créer automatiquement un ARCEPBook pour l'agent
    (règle métier : carnet ARCEP créé automatiquement à la qualification)

Les deux récepteurs se retirent quand `raw` est vrai, c'est-à-dire pendant
le chargement d'un fichier de données (`loaddata`). La documentation de
Django le demande explicitement : à ce moment, la base est remplie à partir
d'un instantané sérialisé, elle n'est pas dans un état cohérent, et un
récepteur ne doit ni interroger ni modifier d'autres enregistrements.

Sans ce garde-fou, charger un fichier contenant à la fois des profils
d'agents et leurs carnets échouait : le signal créait un carnet pour chaque
profil qualifié, puis le carnet du fichier arrivait sur la contrainte
d'unicité « un carnet par agent ». La règle métier n'est pas touchée — un
carnet présent dans le fichier est déjà le carnet que le signal aurait créé.
"""

import logging

from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver

logger = logging.getLogger(__name__)


@receiver(pre_save, sender='accounts.AgentProfile')
def track_status_change(sender, instance, raw=False, **kwargs):
    """
    Mémorise l'ancien statut avant la sauvegarde pour détecter
    les transitions et déclencher les effets de bord.
    """
    if raw:
        return

    if instance.pk:
        try:
            old = sender.objects.get(pk=instance.pk)
            instance._previous_status = old.status
        except sender.DoesNotExist:
            instance._previous_status = None
    else:
        instance._previous_status = None


@receiver(post_save, sender='accounts.AgentProfile')
def on_agent_qualified(sender, instance, created, raw=False, **kwargs):
    """
    Règle métier : le carnet ARCEP est créé automatiquement
    quand le statut de l'agent passe à QUALIFIED.

    On n'importe ici (import local) pour éviter les imports circulaires
    entre apps accounts et arcep.
    """
    if raw:
        return

    from apps.accounts.models import AgentStatus

    previous = getattr(instance, '_previous_status', None)
    current  = instance.status

    # Transition vers QUALIFIED — nouvelle ou première création
    if current == AgentStatus.QUALIFIED and previous != AgentStatus.QUALIFIED:
        from apps.arcep.models import ARCEPBook
        book, created_book = ARCEPBook.objects.get_or_create(agent=instance.user)
        if created_book:
            # Log de création pour traçabilité
            logger.info(
                "ARCEPBook créé automatiquement pour %s suite au passage au statut QUALIFIED",
                instance.user.matricule,
            )
