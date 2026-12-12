from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from repertorios.models import Repertorio

from .forms import MusicaForm
from .models import Musica, Tag
from .tons import TONS_MAIORES, TONS_MENORES

TONS_VALIDOS = {valor for valor, _ in TONS_MAIORES + TONS_MENORES}


def buscar_musicas(termo: str = "", tag: str = ""):
    musicas = Musica.objects.prefetch_related("tags")
    termo = termo.strip()
    if termo:
        musicas = musicas.filter(
            Q(titulo__unaccent__icontains=termo)
            | Q(artista__unaccent__icontains=termo)
            | Q(conteudo__unaccent__icontains=termo)
        )
    if tag:
        musicas = musicas.filter(tags__nome=tag)
    return musicas


@login_required
def lista(request):
    termo = request.GET.get("q", "")
    tag = request.GET.get("tag", "")
    contexto = {
        "musicas": buscar_musicas(termo, tag),
        "termo": termo,
        "tag_atual": tag,
    }
    # Na busca dinâmica (HTMX), devolve só a lista de resultados.
    if request.headers.get("HX-Request") and request.headers.get("HX-Target") == "resultados":
        return render(request, "musicas/_resultados.html", contexto)

    contexto["tags"] = Tag.objects.filter(musicas__isnull=False).distinct()
    return render(request, "musicas/lista.html", contexto)


@login_required
def detalhe(request, pk):
    musica = get_object_or_404(Musica.objects.prefetch_related("tags"), pk=pk)
    # Vindo de um repertório: abre no tom do show e mostra o link de volta.
    tom_inicial = request.GET.get("tom", "")
    if tom_inicial not in TONS_VALIDOS:
        tom_inicial = ""
    repertorio = None
    if request.GET.get("repertorio", "").isdigit():
        repertorio = Repertorio.objects.filter(pk=request.GET["repertorio"]).first()
    contexto = {"musica": musica, "tom_inicial": tom_inicial, "repertorio": repertorio}
    return render(request, "musicas/detalhe.html", contexto)


@login_required
@permission_required("musicas.add_musica", raise_exception=True)
def nova(request):
    form = MusicaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        musica = form.save(commit=False)
        musica.criado_por = request.user
        musica.save()
        form.save_m2m()
        messages.success(request, f"“{musica.titulo}” cadastrada.")
        return redirect("musicas:detalhe", pk=musica.pk)
    return render(request, "musicas/form.html", {"form": form})


@login_required
@permission_required("musicas.change_musica", raise_exception=True)
def editar(request, pk):
    musica = get_object_or_404(Musica, pk=pk)
    form = MusicaForm(request.POST or None, instance=musica)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Alterações salvas.")
        return redirect("musicas:detalhe", pk=musica.pk)
    return render(request, "musicas/form.html", {"form": form, "musica": musica})


@login_required
@permission_required("musicas.delete_musica", raise_exception=True)
def confirmar_apagar(request, pk):
    musica = get_object_or_404(Musica, pk=pk)
    repertorios = musica.repertorios.distinct()
    return render(request, "musicas/apagar.html", {"musica": musica, "repertorios": repertorios})


@login_required
@permission_required("musicas.delete_musica", raise_exception=True)
@require_POST
def apagar(request, pk):
    musica = get_object_or_404(Musica, pk=pk)
    try:
        musica.delete()
    except ProtectedError:
        messages.error(request, "Esta música está em repertórios. Tire-a deles antes de apagar.")
        return redirect("musicas:confirmar_apagar", pk=pk)
    messages.success(request, f"“{musica.titulo}” apagada.")
    return redirect("musicas:lista")
