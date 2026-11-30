from django.apps import AppConfig


class ParcoursConfig(AppConfig):
    """Application « parcours » : période d'essai, mentorat, formations, qualification."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.parcours'
    label = 'parcours'
    verbose_name = "Parcours de l'agent"
