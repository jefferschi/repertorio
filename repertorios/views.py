from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Count, F, Q
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from musicas.models import Musica
from musicas.tons import TONS
from musicas.views import buscar_musicas

from . import servicos
from .forms import ItemForm, RepertorioForm
from .models import ItemRepertorio, Repertorio

PODE_EDITAR = "repertorios.change_repertorio"


def eh_htmx(request) -> bool:
    return bool(request.headers.get("HX-Request"))


def contexto_itens(repertorio: Repertorio, request) -> dict:
    return {
        "repertorio": repertorio,
        "itens": repertorio.itens.select_related("musica"),
        "pode_editar": request.user.has_perm(PODE_EDITAR),
        "tons": TONS,
    }


def responder_itens(request, repertorio: Repertorio):
    """Para HTMX, devolve a lista de músicas atualizada; sem HTMX, volta para a página."""
    if eh_htmx(request):
        contexto = contexto_itens(repertorio, request) | {"parcial": True}
        return render(request, "repertorios/_itens.html", contexto)
    return redirect("repertorios:detalhe", pk=repertorio.pk)


# ---------------------------------------------------------------- repertórios


@login_required
def lista(request):
    hoje = timezone.localdate()
    repertorios = Repertorio.objects.annotate(total=Count("itens"))
    contexto = {
        "proximos": repertorios.filter(Q(data__gte=hoje) | Q(data__isnull=True)).order_by(
            F("data").asc(nulls_last=True), "nome"
        ),
        "anteriores": repertorios.filter(data__lt=hoje).order_by("-data", "nome"),
    }
    return render(request, "repertorios/lista.html", contexto)


@login_required
def detalhe(request, pk):
    repertorio = get_object_or_404(Repertorio, pk=pk)
    return render(request, "repertorios/detalhe.html", contexto_itens(repertorio, request))


@login_required
@permission_required("repertorios.add_repertorio", raise_exception=True)
def novo(request):
    form = RepertorioForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        repertorio = form.save(commit=False)
        repertorio.criado_por = request.user
        repertorio.save()
        messages.success(request, "Repertório criado. Agora adicione as músicas.")
        return redirect("repertorios:detalhe", pk=repertorio.pk)
    return render(request, "repertorios/form.html", {"form": form})


@login_required
@permission_required(PODE_EDITAR, raise_exception=True)
def editar(request, pk):
    repertorio = get_object_or_404(Repertorio, pk=pk)
    form = RepertorioForm(request.POST or None, instance=repertorio)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Alterações salvas.")
        return redirect("repertorios:detalhe", pk=repertorio.pk)
    return render(request, "repertorios/form.html", {"form": form, "repertorio": repertorio})


@login_required
@permission_required("repertorios.delete_repertorio", raise_exception=True)
def apagar(request, pk):
    repertorio = get_object_or_404(Repertorio, pk=pk)
    if request.method == "POST":
        repertorio.delete()
        messages.success(request, f"Repertório “{repertorio.nome}” apagado.")
        return redirect("repertorios:lista")
    return render(request, "repertorios/apagar.html", {"repertorio": repertorio})


@login_required
@permission_required("repertorios.add_repertorio", raise_exception=True)
@require_POST
def duplicar(request, pk):
    original = get_object_or_404(Repertorio, pk=pk)
    copia = servicos.duplicar(original, request.user)
    messages.success(request, "Cópia criada. Ajuste o nome e a data.")
    return redirect("repertorios:editar", pk=copia.pk)


# ------------------------------------------------------- músicas do repertório


@login_required
@permission_required(PODE_EDITAR, raise_exception=True)
def buscar(request, pk):
    """Resultados da busca para adicionar músicas (HTMX)."""
    repertorio = get_object_or_404(Repertorio, pk=pk)
    termo = request.GET.get("q", "").strip()
    musicas = buscar_musicas(termo)[:20] if termo else Musica.objects.none()
    contexto = {
        "repertorio": repertorio,
        "musicas": musicas,
        "termo": termo,
        "ja_incluidas": set(repertorio.itens.values_list("musica_id", flat=True)),
    }
    return render(request, "repertorios/_busca.html", contexto)


@login_required
@permission_required(PODE_EDITAR, raise_exception=True)
@require_POST
def adicionar(request, pk):
    repertorio = get_object_or_404(Repertorio, pk=pk)
    musica = get_object_or_404(Musica, pk=request.POST.get("musica"))
    servicos.adicionar_musica(repertorio, musica)
    return responder_itens(request, repertorio)


@login_required
@permission_required(PODE_EDITAR, raise_exception=True)
@require_POST
def remover(request, pk, item_pk):
    item = get_object_or_404(ItemRepertorio, pk=item_pk, repertorio_id=pk)
    repertorio = item.repertorio
    servicos.remover_item(item)
    return responder_itens(request, repertorio)


@login_required
@permission_required(PODE_EDITAR, raise_exception=True)
@require_POST
def reordenar(request, pk):
    repertorio = get_object_or_404(Repertorio, pk=pk)
    try:
        ids = [int(valor) for valor in request.POST.getlist("item")]
    except ValueError:
        return HttpResponseBadRequest("Lista de músicas inválida.")
    if not servicos.reordenar(repertorio, ids):
        # A lista mudou em outro aparelho: devolve a versão atual.
        messages.error(request, "O repertório foi alterado em outro lugar. A lista foi atualizada.")
    return responder_itens(request, repertorio)


@login_required
@permission_required(PODE_EDITAR, raise_exception=True)
@require_POST
def atualizar_item(request, pk, item_pk):
    """Salva o tom do show e a observação de uma música (enviado ao mudar o campo)."""
    item = get_object_or_404(ItemRepertorio, pk=item_pk, repertorio_id=pk)
    form = ItemForm(request.POST, instance=item)
    if not form.is_valid():
        return HttpResponseBadRequest("Dados inválidos.")
    servicos.atualizar_item(form.save(commit=False))
    if eh_htmx(request):
        return HttpResponse(status=204)
    return redirect("repertorios:detalhe", pk=pk)
