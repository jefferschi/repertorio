from django.urls import path

from . import views

app_name = "palco"

urlpatterns = [
    path("", views.palco, name="palco"),
]
