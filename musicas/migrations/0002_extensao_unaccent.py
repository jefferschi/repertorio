# Habilita a extensão "unaccent" do PostgreSQL, usada na busca sem acentos
# (buscar "nao" encontra "não").

from django.contrib.postgres.operations import UnaccentExtension
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("musicas", "0001_initial"),
    ]

    operations = [
        UnaccentExtension(),
    ]
