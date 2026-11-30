from django.apps import AppConfig


class EvaluationsConfig(AppConfig):
    """Application « evaluations » : questions, évaluations, copies et corrections."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.evaluations'
    label = 'evaluations'
    verbose_name = 'Évaluations'
