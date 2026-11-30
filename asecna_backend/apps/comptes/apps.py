from django.apps import AppConfig


class ComptesConfig(AppConfig):
    """Application « comptes » : utilisateurs, rôles, unités, journal."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.comptes'
    label = 'comptes'
    verbose_name = 'Comptes et authentification'

    def ready(self):
        """Connecte les signaux de journalisation des connexions (RG12)."""
        import apps.comptes.signals  # noqa: F401
