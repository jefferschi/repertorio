from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from contas.grupos import eh_editor
from musicas.models import Musica
from repertorios.models import Repertorio


@login_required
def inicio(request):
    contexto = {
        "total_musicas": Musica.objects.count(),
        "total_repertorios": Repertorio.objects.count(),
        "repertorios_recentes": Repertorio.objects.order_by("-data", "nome")[:5],
        "pode_editar": eh_editor(request.user),
    }
    return render(request, "inicio.html", contexto)
