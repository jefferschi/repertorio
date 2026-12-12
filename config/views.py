from django.contrib.auth.decorators import login_required
from django.db.models import Count, F, Q
from django.shortcuts import render
from django.utils import timezone

from musicas.models import Musica
from repertorios.models import Repertorio


@login_required
def inicio(request):
    contexto = {
        "total_musicas": Musica.objects.count(),
        "total_repertorios": Repertorio.objects.count(),
        "proximos": Repertorio.objects.annotate(total=Count("itens"))
        .filter(Q(data__gte=timezone.localdate()) | Q(data__isnull=True))
        .order_by(F("data").asc(nulls_last=True), "nome")[:5],
    }
    return render(request, "inicio.html", contexto)
