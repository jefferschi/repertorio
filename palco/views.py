from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def palco(request):
    """Página do modo palco. É a mesma para todos os repertórios: os dados vêm da API
    (o repertório e a música ficam no endereço depois do #, ex.: /palco/#5/2)."""
    return render(request, "palco/palco.html")
