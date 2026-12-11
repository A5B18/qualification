"""
Routes de l'application « comptes » — montées sous /api/v1/comptes/.

UC1 S'authentifier · UC2 Gérer les comptes · UC3 Attribuer les rôles
UC4 Gérer les unités · UC5 Consulter le journal
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    VueAuthentification,
    VueChangementMotDePasse,
    VueComptes,
    VueDeconnexion,
    VueJetonCsrf,
    VueJournalConnexion,
    VueMoi,
    VueParametres,
    VueRoles,
    VueTableauDeBord,
    VueUnites,
)

routeur = DefaultRouter()
routeur.register(r'utilisateurs', VueComptes, basename='utilisateur')
routeur.register(r'unites', VueUnites, basename='unite')
routeur.register(r'roles', VueRoles, basename='role')
routeur.register(r'journal-connexions', VueJournalConnexion, basename='journal-connexion')

urlpatterns = [
    # UC1 — authentification par session + CSRF
    path('csrf/', VueJetonCsrf.as_view(), name='csrf'),
    path('connexion/', VueAuthentification.as_view(), name='connexion'),
    path('deconnexion/', VueDeconnexion.as_view(), name='deconnexion'),
    path('moi/', VueMoi.as_view(), name='moi'),
    path('moi/mot-de-passe/', VueChangementMotDePasse.as_view(), name='changer-mot-de-passe'),
    path('tableau-de-bord/', VueTableauDeBord.as_view(), name='tableau-de-bord'),

    # Paramétrage de l'application, réservé à l'administrateur
    path('parametres/', VueParametres.as_view(), name='parametres'),

    # UC2 à UC5
    path('', include(routeur.urls)),
]
