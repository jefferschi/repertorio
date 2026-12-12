from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from musicas.models import Musica
from repertorios.models import Repertorio


@login_required
def inicio(request):
    contexto = {
        "total_musicas": Musica.objects.count(),
        "total_repertorios": Repertorio.objects.count(),
        "repertorios_recentes": Repertorio.objects.order_by("-data", "nome")[:5],
    }
    return render(request, "inicio.html", contexto)
