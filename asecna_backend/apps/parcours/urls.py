"""
Routes de l'application « parcours » — montées sous /api/v1/parcours/.

UC6/UC7 période d'essai · UC8/UC9 mentorat · UC10 formations et stages
UC11 qualification EAMAC · UC12 échéances de maintien · UC26 pièces du dossier
(ces deux derniers écrans sont créés au lot 2).
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    InternshipViewSet,
    MentoringRecordViewSet,
    ProbationPeriodViewSet,
    QualificationMaintenanceViewSet,
    SpecialtyViewSet,
    TrainingViewSet,
)

routeur = DefaultRouter()
routeur.register(r'periodes-essai', ProbationPeriodViewSet, basename='periode-essai')
routeur.register(r'mentorats', MentoringRecordViewSet, basename='mentorat')
routeur.register(r'specialites', SpecialtyViewSet, basename='specialite')
routeur.register(r'formations', TrainingViewSet, basename='formation')
routeur.register(r'stages', InternshipViewSet, basename='stage')
routeur.register(r'maintiens', QualificationMaintenanceViewSet, basename='maintien')

urlpatterns = [path('', include(routeur.urls))]
