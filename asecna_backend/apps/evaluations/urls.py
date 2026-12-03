"""
Routes du module « evaluations » — montées sous /api/v1/evaluations/.

UC13 banque de questions · UC14 génération · UC15 composition
UC16 validation de la correction · UC17 avis · UC18 consultation des notes.
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    VueComposition,
    VueCopie,
    VueEnumerationsEvaluations,
    VueEvaluation,
    VueQuestion,
)

routeur = DefaultRouter()
routeur.register(r'questions', VueQuestion, basename='question')
routeur.register(r'evaluations', VueEvaluation, basename='evaluation')
routeur.register(r'copies', VueCopie, basename='copie')

urlpatterns = [
    path('enumerations/', VueEnumerationsEvaluations.as_view(), name='evaluations-enumerations'),
    # UC15 — composition : GET ouvre le sujet, POST sauvegarde, PUT soumet.
    path(
        'composition/<int:evaluation_id>/',
        VueComposition.as_view(), name='composition',
    ),
    path('', include(routeur.urls)),
]
