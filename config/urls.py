from django.contrib import admin
from django.urls import include, path

from . import views
from .api import api

admin.site.site_header = "Repertório"
admin.site.site_title = "Repertório"
admin.site.index_title = "Administração"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("contas/", include("contas.urls")),
    path("musicas/", include("musicas.urls")),
    path("repertorios/", include("repertorios.urls")),
    path("palco/", include("palco.urls")),
    path("api/", api.urls),
    path("admin/", admin.site.urls),
]
