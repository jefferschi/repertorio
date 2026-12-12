import pytest
from django.contrib.auth.models import Group
from django.urls import reverse

from contas.grupos import EDITOR, MUSICO, configurar_grupos, eh_editor

pytestmark = pytest.mark.django_db


def test_grupos_sao_criados_no_migrate():
    editor = Group.objects.get(name=EDITOR)
    musico = Group.objects.get(name=MUSICO)
    assert editor.permissions.filter(codename="change_musica").exists()
    assert musico.permissions.filter(codename="view_musica").exists()
    assert not musico.permissions.filter(codename="change_musica").exists()


def test_configurar_grupos_pode_rodar_de_novo():
    configurar_grupos()
    configurar_grupos()
    assert Group.objects.filter(name__in=[EDITOR, MUSICO]).count() == 2


def test_eh_editor(editor, musico):
    assert eh_editor(editor)
    assert not eh_editor(musico)


def test_inicio_exige_login(client):
    resposta = client.get(reverse("inicio"))
    assert resposta.status_code == 302
    assert reverse("contas:login") in resposta.url


def test_login_e_inicio(client, musico):
    resposta = client.post(
        reverse("contas:login"), {"username": "musico", "password": "senha-forte-123"}, follow=True
    )
    assert resposta.status_code == 200
    assert "Olá, musico!" in resposta.content.decode()


def test_login_com_senha_errada(client, musico):
    resposta = client.post(reverse("contas:login"), {"username": "musico", "password": "errada"})
    assert "Usuário ou senha incorretos" in resposta.content.decode()


def test_logout(client, musico):
    client.force_login(musico)
    resposta = client.post(reverse("contas:logout"))
    assert resposta.status_code == 302
    assert client.get(reverse("inicio")).status_code == 302


def test_editor_pode_cadastrar_musica_no_admin(client, editor):
    client.force_login(editor)
    resposta = client.post(
        reverse("admin:musicas_musica_add"),
        {
            "titulo": "Nova",
            "artista": "",
            "tom": "G",
            "bpm": "",
            "capotraste": "0",
            "conteudo": "[G]Oi",
        },
    )
    assert resposta.status_code == 302
    from musicas.models import Musica

    musica = Musica.objects.get(titulo="Nova")
    assert musica.criado_por == editor
