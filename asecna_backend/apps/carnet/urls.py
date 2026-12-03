"""
Routes de l'application « carnet » — une route par écran de la conception.

  UC23 Consigner une activité ..... POST /api/v1/carnet/carnets/elements/
  UC24 Valider le carnet .......... POST /api/v1/carnet/carnets/{id}/valider/
       Télécharger .............. GET  /api/v1/carnet/carnets/{id}/telecharger/
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import VueCarnet, VueElementCarnet

routeur = DefaultRouter()
routeur.register(r'carnets', VueCarnet, basename='carnet')
routeur.register(r'elements', VueElementCarnet, basename='element-carnet')

urlpatterns = [path('', include(routeur.urls))]
