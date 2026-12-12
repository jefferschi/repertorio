from django.conf import settings
from django.db import models

from musicas.models import Musica
from musicas.tons import TONS


class Repertorio(models.Model):
    nome = models.CharField("nome", max_length=200)
    data = models.DateField("data", null=True, blank=True)
    local = models.CharField("local", max_length=200, blank=True)
    observacoes = models.TextField("observações", blank=True)
    musicas = models.ManyToManyField(
        Musica, through="ItemRepertorio", related_name="repertorios", verbose_name="músicas"
    )

    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="criado por",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        editable=False,
    )
    criado_em = models.DateTimeField("criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        ordering = ["-data", "nome"]
        verbose_name = "repertório"
        verbose_name_plural = "repertórios"

    def __str__(self) -> str:
        return f"{self.nome} ({self.data:%d/%m/%Y})" if self.data else self.nome


class ItemRepertorio(models.Model):
    repertorio = models.ForeignKey(
        Repertorio, on_delete=models.CASCADE, related_name="itens", verbose_name="repertório"
    )
    # PROTECT: não deixa apagar uma música que está em algum repertório.
    musica = models.ForeignKey(
        Musica, on_delete=models.PROTECT, related_name="itens_repertorio", verbose_name="música"
    )
    ordem = models.PositiveSmallIntegerField("ordem", default=0)
    tom = models.CharField(
        "tom no show",
        max_length=4,
        choices=TONS,
        blank=True,
        help_text="Deixe vazio para usar o tom cadastrado na música.",
    )
    observacoes = models.CharField("observações", max_length=300, blank=True)

    class Meta:
        ordering = ["repertorio", "ordem", "id"]
        verbose_name = "música do repertório"
        verbose_name_plural = "músicas do repertório"

    def __str__(self) -> str:
        return f"{self.ordem}. {self.musica.titulo}"

    @property
    def tom_efetivo(self) -> str:
        """Tom em que a música será tocada neste repertório."""
        return self.tom or self.musica.tom
