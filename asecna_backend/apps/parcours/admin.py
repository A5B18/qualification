"""Administration Django du module « parcours »."""

from django.contrib import admin

from .models import (
    Formation,
    Mentorat,
    PeriodeEssai,
    PieceDossier,
    ProfilAgent,
    Qualification,
    Specialite,
)


@admin.register(PeriodeEssai)
class PeriodeEssaiAdmin(admin.ModelAdmin):
    list_display = [
        'agent', 'dateDebut', 'dateFin', 'nombreRenouvellements',
        'concluante', 'contratRompu',
    ]
    list_filter = ['concluante', 'contratRompu', 'nombreRenouvellements']
    search_fields = ['agent__matricule', 'agent__nom', 'agent__prenom']
    # RG1 — la date de fin est calculée, jamais saisie.
    readonly_fields = ['dateFin', 'dateCreation', 'dateModification']


@admin.register(Mentorat)
class MentoratAdmin(admin.ModelAdmin):
    list_display = ['mentore', 'mentor', 'dateDebut', 'dateFin', 'note', 'reussi']
    list_filter = ['reussi']
    search_fields = ['mentore__matricule', 'mentor__matricule']
    readonly_fields = ['reussi', 'dateCreation', 'dateModification']


@admin.register(Formation)
class FormationAdmin(admin.ModelAdmin):
    list_display = ['agent', 'type', 'intitule', 'dateDebut', 'dateFin', 'resultat']
    list_filter = ['type', 'resultat']
    search_fields = ['intitule', 'agent__matricule']


@admin.register(Qualification)
class QualificationAdmin(admin.ModelAdmin):
    list_display = ['formation', 'dateObtention', 'dateEcheanceMaintien']
    search_fields = ['formation__agent__matricule']
    readonly_fields = ['dateEcheanceMaintien', 'dateCreation', 'dateModification']


@admin.register(PieceDossier)
class PieceDossierAdmin(admin.ModelAdmin):
    list_display = ['agent', 'typePiece', 'fichier', 'dateDepot']
    list_filter = ['typePiece']
    search_fields = ['agent__matricule']


@admin.register(Specialite)
class SpecialiteAdmin(admin.ModelAdmin):
    list_display = ['code', 'libelle', 'active']
    search_fields = ['code', 'libelle']




@admin.register(ProfilAgent)
class ProfilAgentAdmin(admin.ModelAdmin):
    """Modèle transitoire : l'étape du parcours se déduit des données (RG14)."""

    list_display = ['utilisateur', 'specialite', 'statutArchive']
    search_fields = ['utilisateur__matricule']
