import pytest
from django.urls import reverse

from musicas.models import Musica
from repertorios import servicos
from repertorios.models import Repertorio

pytestmark = pytest.mark.django_db


@pytest.fixture
def show():
    repertorio = Repertorio.objects.create(nome="Show", local="Praça", observacoes="chegar 18h")
    a = Musica.objects.create(
        titulo="Primeira",
        artista="Banda",
        tom="G",
        capotraste=2,
        bpm=90,
        conteudo="[G]Oi",
        observacoes="voz dobrada no refrão",
    )
    b = Musica.objects.create(titulo="Segunda", tom="Am", conteudo="[Am]Tchau")
    servicos.adicionar_musica(repertorio, a)
    item_b = servicos.adicionar_musica(repertorio, b)
    item_b.tom, item_b.observacoes = "Bm", "mais lenta"
    item_b.save()
    return repertorio


def url_api(repertorio_id):
    return f"/api/repertorios/{repertorio_id}"


def test_api_exige_login(client, show):
    assert client.get(url_api(show.pk)).status_code == 401


def test_api_devolve_repertorio_completo_em_ordem(client, musico, show):
    client.force_login(musico)
    dados = client.get(url_api(show.pk)).json()

    assert (dados["nome"], dados["local"], dados["observacoes"]) == ("Show", "Praça", "chegar 18h")
    assert [m["titulo"] for m in dados["musicas"]] == ["Primeira", "Segunda"]
    assert [m["ordem"] for m in dados["musicas"]] == [1, 2]

    primeira, segunda = dados["musicas"]
    assert primeira["tom_original"] == primeira["tom_show"] == "G"
    assert (primeira["capotraste"], primeira["bpm"]) == (2, 90)
    assert primeira["observacoes_musica"] == "voz dobrada no refrão"
    assert primeira["conteudo"] == "[G]Oi"
    assert (segunda["tom_original"], segunda["tom_show"]) == ("Am", "Bm")
    assert segunda["observacoes_item"] == "mais lenta"


def test_api_segue_a_ordem_do_repertorio(client, musico, show):
    ids = list(show.itens.values_list("pk", flat=True))
    servicos.reordenar(show, list(reversed(ids)))
    client.force_login(musico)
    dados = client.get(url_api(show.pk)).json()
    assert [m["titulo"] for m in dados["musicas"]] == ["Segunda", "Primeira"]


def test_api_versao_muda_quando_uma_musica_muda(client, musico, show):
    client.force_login(musico)
    antes = client.get(url_api(show.pk)).json()["atualizado_em"]
    musica = Musica.objects.get(titulo="Segunda")
    musica.conteudo = "[Am]Mudou"
    musica.save()
    depois = client.get(url_api(show.pk)).json()["atualizado_em"]
    assert depois > antes


def test_api_repertorio_inexistente(client, musico):
    client.force_login(musico)
    assert client.get(url_api(9999)).status_code == 404


def test_pagina_do_palco(client, musico, show):
    assert client.get(reverse("palco:palco")).status_code == 302  # exige login
    client.force_login(musico)
    html = client.get(reverse("palco:palco")).content.decode()
    assert "palco('/api/', '/repertorios/0/')" in html
    assert "js/palco.js" in html


def test_repertorio_tem_botao_do_palco(client, musico, show):
    client.force_login(musico)
    html = client.get(reverse("repertorios:detalhe", args=[show.pk])).content.decode()
    assert f'href="/palco/#{show.pk}/1"' in html


def test_repertorio_vazio_nao_mostra_botao_do_palco(client, musico):
    vazio = Repertorio.objects.create(nome="Vazio")
    client.force_login(musico)
    html = client.get(reverse("repertorios:detalhe", args=[vazio.pk])).content.decode()
    assert "Modo palco" not in html


@pytest.mark.parametrize("acao", ["adicionar", "remover", "reordenar", "tom"])
def test_versao_muda_quando_os_itens_mudam(client, editor, show, acao):
    client.force_login(editor)
    antes = client.get(url_api(show.pk)).json()["atualizado_em"]
    item = show.itens.first()
    if acao == "adicionar":
        servicos.adicionar_musica(show, Musica.objects.create(titulo="Bis"))
    elif acao == "remover":
        servicos.remover_item(item)
    elif acao == "reordenar":
        servicos.reordenar(show, list(reversed(show.itens.values_list("pk", flat=True))))
    else:
        client.post(reverse("repertorios:atualizar_item", args=[show.pk, item.pk]), {"tom": "A"})
    depois = client.get(url_api(show.pk)).json()["atualizado_em"]
    assert depois > antes
