"""API JSON usada pelo modo palco (e, na fase 5, guardada para uso offline)."""

from datetime import date, datetime

from django.shortcuts import get_object_or_404
from ninja import Router, Schema

from repertorios.models import Repertorio

router = Router(tags=["palco"])


class MusicaDoPalco(Schema):
    item_id: int
    musica_id: int
    ordem: int
    titulo: str
    artista: str
    tom_original: str
    tom_show: str
    capotraste: int
    bpm: int | None
    observacoes_item: str
    observacoes_musica: str
    conteudo: str


class RepertorioDoPalco(Schema):
    id: int
    nome: str
    data: date | None
    local: str
    observacoes: str
    atualizado_em: datetime
    musicas: list[MusicaDoPalco]


@router.get("/repertorios/{repertorio_id}", response=RepertorioDoPalco)
def repertorio(request, repertorio_id: int):
    repertorio = get_object_or_404(Repertorio, pk=repertorio_id)
    itens = list(repertorio.itens.select_related("musica"))

    # A versão muda quando o repertório ou qualquer música dele é alterada.
    atualizado_em = max([repertorio.atualizado_em, *(item.musica.atualizado_em for item in itens)])
    return {
        "id": repertorio.pk,
        "nome": repertorio.nome,
        "data": repertorio.data,
        "local": repertorio.local,
        "observacoes": repertorio.observacoes,
        "atualizado_em": atualizado_em,
        "musicas": [
            {
                "item_id": item.pk,
                "musica_id": item.musica_id,
                "ordem": posicao,
                "titulo": item.musica.titulo,
                "artista": item.musica.artista,
                "tom_original": item.musica.tom,
                "tom_show": item.tom_efetivo,
                "capotraste": item.musica.capotraste,
                "bpm": item.musica.bpm,
                "observacoes_item": item.observacoes,
                "observacoes_musica": item.musica.observacoes,
                "conteudo": item.musica.conteudo,
            }
            for posicao, item in enumerate(itens, start=1)
        ],
    }
