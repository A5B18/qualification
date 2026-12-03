"""
Routes de l'application « documents » — montées sous /api/v1/documents/.

UC21 produire · UC22 valider ou rejeter · UC25 télécharger (RG17).
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import VueDocument, VueEnumerationsDocuments

routeur = DefaultRouter()
routeur.register(r'', VueDocument, basename='document')

urlpatterns = [
    path('enumerations/', VueEnumerationsDocuments.as_view(), name='documents-enumerations'),
    path('', include(routeur.urls)),
]
