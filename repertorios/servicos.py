"""Operações sobre repertórios, usadas pelas views (e no futuro pela API)."""

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from musicas.models import Musica

from .models import ItemRepertorio, Repertorio


def marcar_alterado(repertorio: Repertorio) -> None:
    """Atualiza a data de alteração do repertório quando só os itens mudam.
    O modo palco usa essa data para saber se a cópia guardada está desatualizada."""
    agora = timezone.now()
    Repertorio.objects.filter(pk=repertorio.pk).update(atualizado_em=agora)
    repertorio.atualizado_em = agora


def adicionar_musica(repertorio: Repertorio, musica: Musica) -> ItemRepertorio:
    """Adiciona a música no fim do repertório."""
    ultima = repertorio.itens.aggregate(maior=Max("ordem"))["maior"] or 0
    item = ItemRepertorio.objects.create(repertorio=repertorio, musica=musica, ordem=ultima + 1)
    marcar_alterado(repertorio)
    return item


def atualizar_item(item: ItemRepertorio) -> None:
    item.save()
    marcar_alterado(item.repertorio)


@transaction.atomic
def renumerar(repertorio: Repertorio) -> None:
    """Deixa a ordem como 1, 2, 3... sem buracos."""
    for posicao, item in enumerate(repertorio.itens.select_for_update(), start=1):
        if item.ordem != posicao:
            item.ordem = posicao
            item.save(update_fields=["ordem"])


@transaction.atomic
def remover_item(item: ItemRepertorio) -> None:
    repertorio = item.repertorio
    item.delete()
    renumerar(repertorio)
    marcar_alterado(repertorio)


@transaction.atomic
def reordenar(repertorio: Repertorio, ids_em_ordem: list[int]) -> bool:
    """Aplica a nova ordem. Recusa (retorna False) se a lista não bate com os itens atuais."""
    itens = {item.pk: item for item in repertorio.itens.select_for_update()}
    if sorted(ids_em_ordem) != sorted(itens):
        return False
    for posicao, pk in enumerate(ids_em_ordem, start=1):
        item = itens[pk]
        if item.ordem != posicao:
            item.ordem = posicao
            item.save(update_fields=["ordem"])
    marcar_alterado(repertorio)
    return True


@transaction.atomic
def duplicar(repertorio: Repertorio, usuario=None) -> Repertorio:
    """Cria uma cópia sem data, com as mesmas músicas, tons e observações."""
    copia = Repertorio.objects.create(
        nome=f"Cópia de {repertorio.nome}"[:200],
        local=repertorio.local,
        observacoes=repertorio.observacoes,
        criado_por=usuario,
    )
    ItemRepertorio.objects.bulk_create(
        ItemRepertorio(
            repertorio=copia,
            musica_id=item.musica_id,
            ordem=item.ordem,
            tom=item.tom,
            observacoes=item.observacoes,
        )
        for item in repertorio.itens.all()
    )
    return copia
