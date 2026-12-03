"""Administration Django du module « evaluations »."""

from django.contrib import admin

from .models import (
    AvisCorrection, Copie, Evaluation, Proposition, Question, Reponse,
)


class PropositionInline(admin.TabularInline):
    model = Proposition
    extra = 2
    fields = ['texte', 'estCorrecte']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    """RG11 — la version et l'état actif sont en lecture seule."""

    list_display = ['enonce_court', 'type', 'difficulte', 'version', 'active']
    list_filter = ['type', 'difficulte', 'active']
    search_fields = ['enonce']
    inlines = [PropositionInline]
    readonly_fields = ['version', 'archiveOrigine', 'dateCreation']

    @admin.display(description='Énoncé')
    def enonce_court(self, obj):
        return obj.enonce[:70]


@admin.register(Evaluation)
class EvaluationAdmin(admin.ModelAdmin):
    list_display = ['type', 'intitule', 'dateHeureDebut', 'dateHeureFin', 'nombreQuestions']
    list_filter = ['type']
    filter_horizontal = ['questions']
    readonly_fields = ['nombreQuestions', 'statutHerite', 'dateCreation']


@admin.register(Copie)
class CopieAdmin(admin.ModelAdmin):
    """ENF4 — une copie validée ne se modifie pas depuis l'administration."""

    list_display = [
        'agent', 'evaluation', 'statut', 'noteProvisoire', 'noteFinale', 'reussi',
    ]
    list_filter = ['statut', 'reussi']
    search_fields = ['agent__matricule']
    readonly_fields = [
        'noteProvisoire', 'noteFinale', 'reussi', 'statut',
        'dateSoumission', 'dateCorrection', 'dateDebut', 'dateModification',
    ]

    def has_change_permission(self, request, obj=None):
        if obj is not None and not obj.estModifiable:
            return False
        return super().has_change_permission(request, obj)


@admin.register(Reponse)
class ReponseAdmin(admin.ModelAdmin):
    list_display = ['copie', 'question', 'correcte']
    filter_horizontal = ['propositions']

    @admin.display(boolean=True, description='Correcte')
    def correcte(self, obj):
        return obj.estCorrecte


@admin.register(AvisCorrection)
class AvisCorrectionAdmin(admin.ModelAdmin):
    list_display = ['copie', 'approbateur', 'date']
    search_fields = ['commentaire']
