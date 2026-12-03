from django.contrib import admin

from .models import Cours


@admin.register(Cours)
class CoursAdmin(admin.ModelAdmin):
    list_display = ['titre', 'theme', 'instructeur', 'publie', 'datePublication']
    list_filter = ['theme', 'publie']
    search_fields = ['titre', 'theme', 'contenu']
    readonly_fields = ['datePublication', 'dateModification']
