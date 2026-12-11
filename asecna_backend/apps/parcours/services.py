"""
Services du module « parcours ».

RG14 — **l'étape du parcours et le rôle sont deux choses distinctes.**
L'étape ne se déduit jamais d'un rôle, et elle n'est pas stockée : elle se
calcule à partir des données du parcours (période d'essai, mentorat,
formations, qualification).

Ce calcul vit dans `parcours` et non dans `comptes` : le diagramme de
paquetages (figure D1) veut que `comptes` ne dépende d'aucune autre
application.
"""

from __future__ import annotations

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import (
    EtatPeriodeEssai,
    Formation,
    Mentorat,
    PeriodeEssai,
    Qualification,
    TypeFormation,
)


class EtapeParcours(models.TextChoices):
    """Étapes du parcours, déduites des données (RG14, figure D37)."""

    RECRUTE = 'recrute', _('Recruté')
    ESSAI = 'essai', _("En période d'essai")
    ESSAI_NON_CONCLUANT = 'essaiNonConcluant', _("Période d'essai non concluante")
    CONTRAT_ROMPU = 'contratRompu', _('Contrat rompu')
    MENTORAT = 'mentorat', _('En mentorat')
    FORMATION = 'formation', _('En formation')
    QUALIFIE = 'qualifie', _('Qualifié')
    MAINTIEN_ECHU = 'maintienEchu', _('Maintien échu')


def etape_parcours(agent) -> str:
    """
    Déduit l'étape du parcours d'un agent à partir de ses données (RG14).

    L'ordre d'examen suit le diagramme d'activité AD0 : on part de l'étape la
    plus avancée atteinte.
    """
    # 1. Qualification obtenue — l'étape la plus avancée.
    qualification = (
        Qualification.objects
        .filter(formation__agent=agent)
        .order_by('-dateEcheanceMaintien')
        .first()
    )
    if qualification is not None:
        return EtapeParcours.MAINTIEN_ECHU if qualification.echue else EtapeParcours.QUALIFIE

    # 2. Formation en cours ou terminée.
    if Formation.objects.filter(agent=agent).exists():
        return EtapeParcours.FORMATION

    # 3. Mentorat en cours.
    if Mentorat.objects.filter(mentore=agent).exists():
        return EtapeParcours.MENTORAT

    # 4. Période d'essai : on regarde la plus récente.
    periode = PeriodeEssai.objects.filter(agent=agent).order_by('-dateDebut').first()
    if periode is not None:
        if periode.etat == EtatPeriodeEssai.CONTRAT_ROMPU:
            return EtapeParcours.CONTRAT_ROMPU
        if periode.etat == EtatPeriodeEssai.CONCLUANTE:
            # Essai concluant mais aucun mentor encore affecté (RG8).
            return EtapeParcours.MENTORAT
        if periode.etat == EtatPeriodeEssai.NON_CONCLUANTE:
            return EtapeParcours.ESSAI_NON_CONCLUANT
        return EtapeParcours.ESSAI

    # 5. Aucune donnée de parcours : l'agent vient d'être recruté.
    return EtapeParcours.RECRUTE


def libelle_etape(agent) -> str:
    """Intitulé lisible de l'étape du parcours."""
    return EtapeParcours(etape_parcours(agent)).label


def resume_parcours(agent) -> dict:
    """
    Vue d'ensemble du parcours d'un agent, pour la fiche et le tableau de bord.
    """
    periode = PeriodeEssai.objects.filter(agent=agent).order_by('-dateDebut').first()
    mentorat = Mentorat.mentoratEnCours(agent)
    qualification = (
        Qualification.objects
        .filter(formation__agent=agent)
        .order_by('-dateEcheanceMaintien')
        .first()
    )
    return {
        'etape': etape_parcours(agent),
        'libelleEtape': libelle_etape(agent),
        'periodeEssai': periode.getDonnees() if periode else None,
        'mentoratEnCours': mentorat.getDetails() if mentorat else None,
        'nombreFormations': Formation.objects.filter(agent=agent).count(),
        'qualification': None if qualification is None else {
            'id': qualification.pk,
            'dateObtention': qualification.dateObtention,
            'dateEcheanceMaintien': qualification.dateEcheanceMaintien,
            'enAlerte': qualification.enAlerte,
            'echue': qualification.echue,
            'joursAvantEcheance': qualification.joursAvantEcheance,
        },
    }


# =============================================================================
# Indicateurs du tableau de bord (RG3, RG20)
# =============================================================================

def essais_a_evaluer(unite=None):
    """
    RG3 — périodes d'essai dont l'évaluation est due (à J-14 ou moins).

    Alimente le bloc « Chef d'unité » du tableau de bord.
    """
    from core.parametres import valeur as parametre
    import datetime

    limite = timezone.localdate() + datetime.timedelta(
        days=int(parametre('delaiEvaluationEssaiJours')),
    )
    qs = PeriodeEssai.objects.select_related('agent', 'agent__unite').filter(
        concluante__isnull=True,
        contratRompu=False,
        dateFin__lte=limite,
    )
    if unite is not None:
        qs = qs.filter(agent__unite=unite)
    return qs.order_by('dateFin')


def maintiens_a_prevoir(unite=None):
    """RG20 — qualifications dont l'échéance de maintien est à moins de 3 mois."""
    return Qualification.echeancesProches(unite)


def formations_de_maintien(agent):
    """RG9 — formations de type « maintien » suivies par un agent."""
    return Formation.objects.filter(agent=agent, type=TypeFormation.MAINTIEN)
