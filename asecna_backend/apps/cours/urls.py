"""Routes de l'application « cours » — montées sous /api/v1/cours/."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import VueCours

routeur = DefaultRouter()
routeur.register(r'', VueCours, basename='cours')

urlpatterns = [path('', include(routeur.urls))]
