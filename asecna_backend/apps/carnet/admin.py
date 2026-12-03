"""Administration Django du module « carnet »."""

from django.contrib import admin

from .models import CarnetARCEP, ElementCarnet


class ElementCarnetInline(admin.TabularInline):
    model = ElementCarnet
    extra = 0
    fields = ['date', 'nature', 'description', 'dureeHeures']


@admin.register(CarnetARCEP)
class CarnetARCEPAdmin(admin.ModelAdmin):
    list_display = [
        'agent', 'dateOuverture', 'nombreElements', 'valide',
        'dateValidation', 'chefUnite',
    ]
    list_filter = ['valide', 'actif']
    search_fields = ['agent__matricule', 'agent__nom', 'agent__prenom']
    # RG10 — la validation passe par valider() : jamais par une saisie directe.
    readonly_fields = [
        'valide', 'dateValidation', 'chefUnite', 'archiveSignatures',
        'dateModification',
    ]
    inlines = [ElementCarnetInline]


@admin.register(ElementCarnet)
class ElementCarnetAdmin(admin.ModelAdmin):
    list_display = ['carnet', 'date', 'nature', 'dureeHeures']
    list_filter = ['date']
    search_fields = ['carnet__agent__matricule', 'nature']
