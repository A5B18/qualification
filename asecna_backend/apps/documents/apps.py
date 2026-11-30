from django.apps import AppConfig


class DocumentsConfig(AppConfig):
    """Application « documents » : production et validation des documents PDF."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.documents'
    label = 'documents'
    verbose_name = 'Documents'
