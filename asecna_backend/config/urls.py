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

# Fichiers déposés, en développement uniquement.
# ENF : en exploitation, ils sont servis après contrôle d'accès (lot 6).
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
