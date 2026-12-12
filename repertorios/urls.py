from django.urls import path

from . import views

app_name = "repertorios"

urlpatterns = [
    path("", views.lista, name="lista"),
    path("novo/", views.novo, name="novo"),
    path("<int:pk>/", views.detalhe, name="detalhe"),
    path("<int:pk>/editar/", views.editar, name="editar"),
    path("<int:pk>/apagar/", views.apagar, name="apagar"),
    path("<int:pk>/duplicar/", views.duplicar, name="duplicar"),
    path("<int:pk>/buscar/", views.buscar, name="buscar"),
    path("<int:pk>/adicionar/", views.adicionar, name="adicionar"),
    path("<int:pk>/reordenar/", views.reordenar, name="reordenar"),
    path("<int:pk>/itens/<int:item_pk>/", views.atualizar_item, name="atualizar_item"),
    path("<int:pk>/itens/<int:item_pk>/remover/", views.remover, name="remover"),
]
