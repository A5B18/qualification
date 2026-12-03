"""
Routes du module « parcours » — montées sous /api/v1/parcours/.

UC6/UC7 période d'essai · UC8/UC9 mentorat · UC10 formations et stages
UC11 résultat EAMAC · UC12 échéances de maintien · UC26 pièces du dossier
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    VueEnumerationsParcours,
    VueFormation,
    VueMentorat,
    VuePeriodeEssai,
    VuePieceDossier,
    VueQualification,
    VueResumeParcours,
    VueSpecialite,
)

routeur = DefaultRouter()
routeur.register(r'periodes-essai', VuePeriodeEssai, basename='periode-essai')
routeur.register(r'mentorats', VueMentorat, basename='mentorat')
routeur.register(r'formations', VueFormation, basename='formation')
routeur.register(r'qualifications', VueQualification, basename='qualification')
routeur.register(r'pieces-dossier', VuePieceDossier, basename='piece-dossier')
# Modèle hors spécification, conservé (décision en attente)
routeur.register(r'specialites', VueSpecialite, basename='specialite')

urlpatterns = [
    path('enumerations/', VueEnumerationsParcours.as_view(), name='parcours-enumerations'),
    path('resume/', VueResumeParcours.as_view(), name='parcours-resume'),
    path('resume/<int:agent_id>/', VueResumeParcours.as_view(), name='parcours-resume-agent'),
    path('', include(routeur.urls)),
]
