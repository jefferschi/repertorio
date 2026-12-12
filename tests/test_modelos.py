import pytest
from django.db.models import ProtectedError

from musicas.models import Musica
from repertorios.models import ItemRepertorio, Repertorio

pytestmark = pytest.mark.django_db


def test_str_da_musica_inclui_artista():
    assert str(Musica(titulo="Asa Branca", artista="Luiz Gonzaga")) == "Asa Branca — Luiz Gonzaga"
    assert str(Musica(titulo="Sem artista")) == "Sem artista"


def test_tom_efetivo_usa_o_tom_do_show_ou_o_da_musica():
    musica = Musica.objects.create(titulo="Asa Branca", tom="G")
    repertorio = Repertorio.objects.create(nome="Ensaio")
    item_original = ItemRepertorio.objects.create(repertorio=repertorio, musica=musica, ordem=1)
    item_transposto = ItemRepertorio.objects.create(
        repertorio=repertorio, musica=musica, ordem=2, tom="A"
    )

    assert item_original.tom_efetivo == "G"
    assert item_transposto.tom_efetivo == "A"


def test_itens_seguem_a_ordem():
    repertorio = Repertorio.objects.create(nome="Show")
    for ordem, titulo in [(2, "B"), (1, "A"), (3, "C")]:
        ItemRepertorio.objects.create(
            repertorio=repertorio, musica=Musica.objects.create(titulo=titulo), ordem=ordem
        )
    assert [item.musica.titulo for item in repertorio.itens.all()] == ["A", "B", "C"]


def test_nao_apaga_musica_que_esta_em_repertorio():
    musica = Musica.objects.create(titulo="Protegida")
    ItemRepertorio.objects.create(repertorio=Repertorio.objects.create(nome="Show"), musica=musica)
    with pytest.raises(ProtectedError):
        musica.delete()


def test_apagar_repertorio_remove_os_itens_mas_nao_as_musicas():
    musica = Musica.objects.create(titulo="Fica")
    repertorio = Repertorio.objects.create(nome="Show")
    ItemRepertorio.objects.create(repertorio=repertorio, musica=musica)
    repertorio.delete()
    assert ItemRepertorio.objects.count() == 0
    assert Musica.objects.filter(pk=musica.pk).exists()
