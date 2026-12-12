import pytest
from django.urls import reverse

from musicas.models import Musica, Tag
from repertorios.models import ItemRepertorio, Repertorio

pytestmark = pytest.mark.django_db


@pytest.fixture
def musicas():
    louvor = Tag.objects.create(nome="louvor")
    a = Musica.objects.create(titulo="Não Desista", artista="Banda A", tom="G")
    a.tags.add(louvor)
    b = Musica.objects.create(
        titulo="Asa Branca", artista="Luiz Gonzaga", conteudo="[G]Quando olhei"
    )
    return a, b


def dados_form(**extra):
    dados = {
        "titulo": "Nova",
        "artista": "Alguém",
        "tom": "G",
        "bpm": "",
        "capotraste": "0",
        "tags_texto": "",
        "conteudo": "[G]Letra",
        "observacoes": "",
    }
    dados.update(extra)
    return dados


# ------------------------------------------------------------------ lista


def test_lista_exige_login(client):
    assert client.get(reverse("musicas:lista")).status_code == 302


def test_lista_mostra_musicas(client, musico, musicas):
    client.force_login(musico)
    html = client.get(reverse("musicas:lista")).content.decode()
    assert "Não Desista" in html and "Asa Branca" in html
    assert "Nova música" not in html  # músico não cadastra


@pytest.mark.parametrize(
    "termo,esperado",
    [("nao", "Não Desista"), ("GONZAGA", "Asa Branca"), ("olhei", "Asa Branca")],
)
def test_busca_ignora_acento_e_maiusculas_e_procura_na_letra(
    client, musico, musicas, termo, esperado
):
    client.force_login(musico)
    resposta = client.get(reverse("musicas:lista"), {"q": termo})
    nomes = [m.titulo for m in resposta.context["musicas"]]
    assert nomes == [esperado]


def test_filtro_por_tag(client, musico, musicas):
    client.force_login(musico)
    resposta = client.get(reverse("musicas:lista"), {"tag": "louvor"})
    assert [m.titulo for m in resposta.context["musicas"]] == ["Não Desista"]


def test_busca_htmx_devolve_so_os_resultados(client, musico, musicas):
    client.force_login(musico)
    resposta = client.get(
        reverse("musicas:lista"),
        {"q": "asa"},
        headers={"HX-Request": "true", "HX-Target": "resultados"},
    )
    html = resposta.content.decode()
    assert "Asa Branca" in html
    assert "<html" not in html


# ---------------------------------------------------------------- detalhe


def test_detalhe_entrega_a_cifra_como_json(client, musico, musicas):
    client.force_login(musico)
    _, asa_branca = musicas
    html = client.get(reverse("musicas:detalhe", args=[asa_branca.pk])).content.decode()
    assert '<script id="cifra-conteudo" type="application/json">"[G]Quando olhei"</script>' in html
    assert "Editar" not in html


def test_detalhe_escapa_conteudo_no_json(client, editor):
    musica = Musica.objects.create(titulo="X", conteudo="</script><script>alert(1)</script>")
    client.force_login(editor)
    html = client.get(reverse("musicas:detalhe", args=[musica.pk])).content.decode()
    assert "<script>alert(1)" not in html


# ------------------------------------------------------- criar e editar


def test_musico_nao_pode_criar_editar_ou_apagar(client, musico, musicas):
    client.force_login(musico)
    pk = musicas[0].pk
    assert client.get(reverse("musicas:nova")).status_code == 403
    assert client.post(reverse("musicas:nova"), dados_form()).status_code == 403
    assert client.get(reverse("musicas:editar", args=[pk])).status_code == 403
    assert client.post(reverse("musicas:apagar", args=[pk])).status_code == 403
    assert Musica.objects.count() == 2


def test_editor_cria_musica_com_tags(client, editor):
    client.force_login(editor)
    resposta = client.post(
        reverse("musicas:nova"), dados_form(tags_texto="Louvor,  rápida , louvor,")
    )
    musica = Musica.objects.get(titulo="Nova")
    assert resposta.status_code == 302
    assert resposta.url == reverse("musicas:detalhe", args=[musica.pk])
    assert musica.criado_por == editor
    assert sorted(t.nome for t in musica.tags.all()) == ["louvor", "rápida"]


def test_formulario_invalido_mostra_erro(client, editor):
    client.force_login(editor)
    resposta = client.post(reverse("musicas:nova"), dados_form(titulo="", bpm="999"))
    assert resposta.status_code == 200
    assert resposta.context["form"].errors.keys() == {"titulo", "bpm"}


def test_editor_edita_musica_e_troca_tags(client, editor, musicas):
    musica = musicas[0]
    client.force_login(editor)
    resposta = client.get(reverse("musicas:editar", args=[musica.pk]))
    assert resposta.context["form"]["tags_texto"].initial == "louvor"

    client.post(
        reverse("musicas:editar", args=[musica.pk]),
        dados_form(titulo="Não Desista (ao vivo)", tags_texto="ao vivo"),
    )
    musica.refresh_from_db()
    assert musica.titulo == "Não Desista (ao vivo)"
    assert [t.nome for t in musica.tags.all()] == ["ao vivo"]


# ------------------------------------------------------------------ apagar


def test_editor_apaga_musica(client, editor, musicas):
    client.force_login(editor)
    pk = musicas[1].pk
    resposta = client.post(reverse("musicas:apagar", args=[pk]))
    assert resposta.url == reverse("musicas:lista")
    assert not Musica.objects.filter(pk=pk).exists()


def test_apagar_so_aceita_post(client, editor, musicas):
    client.force_login(editor)
    assert client.get(reverse("musicas:apagar", args=[musicas[1].pk])).status_code == 405


def test_nao_apaga_musica_em_repertorio(client, editor, musicas):
    musica = musicas[0]
    repertorio = Repertorio.objects.create(nome="Show de sábado")
    ItemRepertorio.objects.create(repertorio=repertorio, musica=musica)
    client.force_login(editor)

    confirmacao = client.get(reverse("musicas:confirmar_apagar", args=[musica.pk]))
    assert "Show de sábado" in confirmacao.content.decode()

    resposta = client.post(reverse("musicas:apagar", args=[musica.pk]), follow=True)
    assert Musica.objects.filter(pk=musica.pk).exists()
    assert "está em repertórios" in resposta.content.decode()
