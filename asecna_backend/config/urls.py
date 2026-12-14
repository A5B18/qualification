"""
Routage principal — API JSON sous /api/.

Le back-end ne produit aucune page HTML : l'interface est l'application React,
servie par le même serveur (Nginx en exploitation, le relais Vite en
développement).
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

admin.site.site_header = "Suivi des agents — unité QIP"
admin.site.site_title = "Administration QIP"
admin.site.index_title = "Administration"

urlpatterns = [
    # Interface d'administration Django (secours technique, hors cas d'utilisation)
    path('admin/', admin.site.urls),

    # -------------------------------------------------------------------------
    # API v1 — une route par application de la conception
    # -------------------------------------------------------------------------
    path('api/v1/comptes/', include('apps.comptes.urls')),
    path('api/v1/parcours/', include('apps.parcours.urls')),
    path('api/v1/evaluations/', include('apps.evaluations.urls')),
    path('api/v1/cours/', include('apps.cours.urls')),
    path('api/v1/documents/', include('apps.documents.urls')),
    path('api/v1/carnet/', include('apps.carnet.urls')),

    # -------------------------------------------------------------------------
    # Documentation de l'API
    # -------------------------------------------------------------------------
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

# Fichiers déposés : seules les photos de profil sont servies en direct, et
# seulement en développement.
#
# Servir tout `/media/` revenait à ouvrir les pièces du dossier, les supports
# de cours et les rapports à qui connaît — ou devine — le nom d'un fichier,
# sans aucune session : les noms suivent l'identifiant de l'agent. En
# exploitation, Nginx ne sert déjà aucune `location /media/` générale
# (README §9.4) ; le développement se règle désormais pareil, ce qui évite
# aussi le défaut sournois du lien qui marche ici et tombe en 404 là-bas.
#
# Tout le reste passe par une action `telecharger` qui vérifie le droit :
# pièces du dossier (RG15), supports de cours (UC20), documents (RG17) et
# copies corrigées. Les photos restent en direct : elles s'affichent sur
# presque tous les écrans et ne révèlent qu'un portrait.
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL + 'utilisateurs/photos/',
        document_root=settings.MEDIA_ROOT / 'utilisateurs' / 'photos',
    )
