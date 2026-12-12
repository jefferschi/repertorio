from django.urls import path

from . import views

app_name = "musicas"

urlpatterns = [
    path("", views.lista, name="lista"),
    path("nova/", views.nova, name="nova"),
    path("<int:pk>/", views.detalhe, name="detalhe"),
    path("<int:pk>/editar/", views.editar, name="editar"),
    path("<int:pk>/apagar/", views.confirmar_apagar, name="confirmar_apagar"),
    path("<int:pk>/apagar/confirmar/", views.apagar, name="apagar"),
]
