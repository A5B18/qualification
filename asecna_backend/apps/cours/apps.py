from django.apps import AppConfig


class CoursConfig(AppConfig):
    """Application « cours » : dépôt et consultation des supports de cours."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.cours'
    label = 'cours'
    verbose_name = 'Cours'
