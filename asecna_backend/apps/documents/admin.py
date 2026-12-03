from django.contrib import admin

from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    """Le statut ne change que par valider() et rejeter() (figure D7)."""

    list_display = ['type', 'statut', 'dateGeneration', 'approbateur', 'dateDecision']
    list_filter = ['type', 'statut']
    readonly_fields = [
        'statut', 'dateGeneration', 'fichier', 'motifRejet',
        'approbateur', 'dateDecision', 'dateModification',
    ]
