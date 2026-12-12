import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from musicas.models import Musica
from repertorios import servicos
from repertorios.models import ItemRepertorio, Repertorio

pytestmark = pytest.mark.django_db

HTMX = {"HX-Request": "true"}


@pytest.fixture
def show():
    repertorio = Repertorio.objects.create(
        nome="Show de sábado", data=timezone.localdate() + datetime.timedelta(days=3)
    )
    for titulo, tom in [("Abertura", "G"), ("Balada", "Am"), ("Final", "D")]:
        servicos.adicionar_musica(repertorio, Musica.objects.create(titulo=titulo, tom=tom))
    return repertorio


def titulos(repertorio):
    return [item.musica.titulo for item in repertorio.itens.all()]


def ordens(repertorio):
    return list(repertorio.itens.values_list("ordem", flat=True))


# ---------------------------------------------------------------- serviços


def test_adicionar_coloca_no_fim(show):
    servicos.adicionar_musica(show, Musica.objects.create(titulo="Bis"))
    assert titulos(show) == ["Abertura", "Balada", "Final", "Bis"]
    assert ordens(show) == [1, 2, 3, 4]


def test_remover_renumera(show):
    servicos.remover_item(show.itens.get(musica__titulo="Balada"))
    assert titulos(show) == ["Abertura", "Final"]
    assert ordens(show) == [1, 2]


def test_reordenar(show):
    ids = list(show.itens.values_list("pk", flat=True))
    assert servicos.reordenar(show, [ids[2], ids[0], ids[1]])
    assert titulos(show) == ["Final", "Abertura", "Balada"]
    assert ordens(show) == [1, 2, 3]


def test_reordenar_recusa_lista_desatualizada(show):
    ids = list(show.itens.values_list("pk", flat=True))
    assert not servicos.reordenar(show, ids[:2])
    assert not servicos.reordenar(show, [*ids, 9999])
    assert titulos(show) == ["Abertura", "Balada", "Final"]


def test_duplicar_copia_musicas_tons_e_observacoes(show, editor):
    item = show.itens.first()
    item.tom, item.observacoes = "A", "começa só no violão"
    item.save()

    copia = servicos.duplicar(show, editor)
    assert copia.nome == "Cópia de Show de sábado"
    assert copia.data is None
    assert copia.criado_por == editor
    assert titulos(copia) == titulos(show)
    primeiro = copia.itens.first()
    assert (primeiro.tom, primeiro.observacoes) == ("A", "começa só no violão")


# ------------------------------------------------------------------ telas


def test_lista_separa_proximos_e_anteriores(client, musico, show):
    Repertorio.objects.create(nome="Ensaio antigo", data=datetime.date(2020, 1, 1))
    Repertorio.objects.create(nome="Sem data")
    client.force_login(musico)
    resposta = client.get(reverse("repertorios:lista"))
    assert [r.nome for r in resposta.context["proximos"]] == ["Show de sábado", "Sem data"]
    assert [r.nome for r in resposta.context["anteriores"]] == ["Ensaio antigo"]
    assert resposta.context["proximos"][0].total == 3


def test_musico_ve_repertorio_mas_nao_edita(client, musico, show):
    client.force_login(musico)
    html = client.get(reverse("repertorios:detalhe", args=[show.pk])).content.decode()
    assert "Abertura" in html
    assert "Adicionar músicas" not in html
    assert "data-ordenavel" not in html

    item = show.itens.first()
    musica = Musica.objects.create(titulo="Outra")
    proibidas = [
        (reverse("repertorios:novo"), {"nome": "X"}),
        (reverse("repertorios:editar", args=[show.pk]), {"nome": "X"}),
        (reverse("repertorios:apagar", args=[show.pk]), {}),
        (reverse("repertorios:duplicar", args=[show.pk]), {}),
        (reverse("repertorios:adicionar", args=[show.pk]), {"musica": musica.pk}),
        (reverse("repertorios:remover", args=[show.pk, item.pk]), {}),
        (reverse("repertorios:reordenar", args=[show.pk]), {"item": [item.pk]}),
        (reverse("repertorios:atualizar_item", args=[show.pk, item.pk]), {"tom": "A"}),
    ]
    for url, dados in proibidas:
        assert client.post(url, dados).status_code == 403, url
    assert client.get(reverse("repertorios:buscar", args=[show.pk]), {"q": "a"}).status_code == 403
    assert titulos(show) == ["Abertura", "Balada", "Final"]


def test_editor_cria_edita_e_apaga_repertorio(client, editor):
    client.force_login(editor)
    resposta = client.post(
        reverse("repertorios:novo"), {"nome": "Casamento", "data": "2027-03-20", "local": "Sítio"}
    )
    repertorio = Repertorio.objects.get(nome="Casamento")
    assert resposta.url == reverse("repertorios:detalhe", args=[repertorio.pk])
    assert repertorio.criado_por == editor

    client.post(
        reverse("repertorios:editar", args=[repertorio.pk]),
        {"nome": "Casamento Ana e Leo", "data": "2027-03-21", "local": "Sítio"},
    )
    repertorio.refresh_from_db()
    assert (repertorio.nome, repertorio.data) == ("Casamento Ana e Leo", datetime.date(2027, 3, 21))

    assert client.get(reverse("repertorios:apagar", args=[repertorio.pk])).status_code == 200
    client.post(reverse("repertorios:apagar", args=[repertorio.pk]))
    assert not Repertorio.objects.filter(pk=repertorio.pk).exists()


def test_apagar_repertorio_mantem_musicas(client, editor, show):
    client.force_login(editor)
    client.post(reverse("repertorios:apagar", args=[show.pk]))
    assert Musica.objects.count() == 3


def test_busca_para_adicionar_marca_as_que_ja_estao(client, editor, show):
    Musica.objects.create(titulo="Balada Nova")
    client.force_login(editor)
    resposta = client.get(reverse("repertorios:buscar", args=[show.pk]), {"q": "balada"})
    html = resposta.content.decode()
    assert {m.titulo for m in resposta.context["musicas"]} == {"Balada", "Balada Nova"}
    assert html.count("já está no repertório") == 1


def test_adicionar_via_htmx_devolve_lista(client, editor, show):
    musica = Musica.objects.create(titulo="Bis")
    client.force_login(editor)
    resposta = client.post(
        reverse("repertorios:adicionar", args=[show.pk]), {"musica": musica.pk}, headers=HTMX
    )
    html = resposta.content.decode()
    assert html.startswith('<div id="itens">')
    assert "Bis" in html
    assert titulos(show)[-1] == "Bis"


def test_adicionar_sem_htmx_redireciona(client, editor, show):
    musica = Musica.objects.create(titulo="Bis")
    client.force_login(editor)
    resposta = client.post(reverse("repertorios:adicionar", args=[show.pk]), {"musica": musica.pk})
    assert resposta.url == reverse("repertorios:detalhe", args=[show.pk])


def test_remover_e_reordenar_via_htmx(client, editor, show):
    client.force_login(editor)
    ids = list(show.itens.values_list("pk", flat=True))
    client.post(reverse("repertorios:remover", args=[show.pk, ids[0]]), headers=HTMX)
    assert titulos(show) == ["Balada", "Final"]

    resposta = client.post(
        reverse("repertorios:reordenar", args=[show.pk]), {"item": [ids[2], ids[1]]}, headers=HTMX
    )
    assert resposta.status_code == 200
    assert titulos(show) == ["Final", "Balada"]


def test_reordenar_desatualizado_avisa(client, editor, show):
    client.force_login(editor)
    primeiro = show.itens.first().pk
    resposta = client.post(
        reverse("repertorios:reordenar", args=[show.pk]), {"item": [primeiro]}, headers=HTMX
    )
    assert "alterado em outro lugar" in resposta.content.decode()
    assert titulos(show) == ["Abertura", "Balada", "Final"]


def test_reordenar_com_lixo_da_erro(client, editor, show):
    client.force_login(editor)
    resposta = client.post(reverse("repertorios:reordenar", args=[show.pk]), {"item": ["abc"]})
    assert resposta.status_code == 400


def test_atualizar_tom_e_observacao_do_item(client, editor, show):
    item = show.itens.first()
    client.force_login(editor)
    url = reverse("repertorios:atualizar_item", args=[show.pk, item.pk])
    resposta = client.post(url, {"tom": "A", "observacoes": "mais lenta"}, headers=HTMX)
    assert resposta.status_code == 204
    item.refresh_from_db()
    assert (item.tom, item.observacoes, item.tom_efetivo) == ("A", "mais lenta", "A")

    assert client.post(url, {"tom": "H"}, headers=HTMX).status_code == 400


def test_item_de_outro_repertorio_da_404(client, editor, show):
    outro = Repertorio.objects.create(nome="Outro")
    item_alheio = ItemRepertorio.objects.create(
        repertorio=outro, musica=Musica.objects.create(titulo="X")
    )
    client.force_login(editor)
    url = reverse("repertorios:remover", args=[show.pk, item_alheio.pk])
    assert client.post(url).status_code == 404
    assert ItemRepertorio.objects.filter(pk=item_alheio.pk).exists()


def test_duplicar_redireciona_para_edicao(client, editor, show):
    client.force_login(editor)
    resposta = client.post(reverse("repertorios:duplicar", args=[show.pk]))
    copia = Repertorio.objects.get(nome="Cópia de Show de sábado")
    assert resposta.url == reverse("repertorios:editar", args=[copia.pk])


# ------------------------------------------ música aberta a partir do repertório


def test_link_da_musica_leva_o_tom_do_show(client, musico, show):
    item = show.itens.first()
    item.tom = "A"
    item.save()
    client.force_login(musico)
    html = client.get(reverse("repertorios:detalhe", args=[show.pk])).content.decode()
    esperado = reverse("musicas:detalhe", args=[item.musica.pk]) + f"?repertorio={show.pk}&tom=A"
    assert esperado in html


def test_musica_abre_no_tom_do_show(client, musico, show):
    musica = show.itens.first().musica
    client.force_login(musico)
    url = reverse("musicas:detalhe", args=[musica.pk])
    resposta = client.get(url, {"tom": "A", "repertorio": show.pk})
    html = resposta.content.decode()
    assert resposta.context["tom_inicial"] == "A"
    assert "Tom no show:" in html
    assert "← Show de sábado" in html


def test_tom_invalido_na_url_e_ignorado(client, musico, show):
    musica = show.itens.first().musica
    client.force_login(musico)
    url = reverse("musicas:detalhe", args=[musica.pk])
    resposta = client.get(url, {"tom": "');alert(1);//", "repertorio": "x"})
    assert resposta.context["tom_inicial"] == ""
    assert resposta.context["repertorio"] is None
