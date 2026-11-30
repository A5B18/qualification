from django.apps import AppConfig


class CarnetConfig(AppConfig):
    """Application « carnet » : carnet ARCEP de l'agent."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.carnet'
    label = 'carnet'
    verbose_name = 'Carnet ARCEP'
