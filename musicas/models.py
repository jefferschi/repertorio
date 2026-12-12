from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .tons import TONS


class Tag(models.Model):
    nome = models.CharField("nome", max_length=50, unique=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "tag"
        verbose_name_plural = "tags"

    def __str__(self) -> str:
        return self.nome


class Musica(models.Model):
    titulo = models.CharField("título", max_length=200)
    artista = models.CharField("artista", max_length=200, blank=True)
    tom = models.CharField("tom", max_length=4, choices=TONS, blank=True)
    bpm = models.PositiveSmallIntegerField(
        "BPM",
        null=True,
        blank=True,
        validators=[MinValueValidator(20), MaxValueValidator(300)],
    )
    capotraste = models.PositiveSmallIntegerField(
        "capotraste",
        default=0,
        validators=[MaxValueValidator(12)],
        help_text="Casa do capotraste (0 = sem capotraste).",
    )
    conteudo = models.TextField(
        "cifra",
        blank=True,
        help_text="Letra e acordes no formato ChordPro, por exemplo: [G]Letra da [D]música.",
    )
    tags = models.ManyToManyField(Tag, verbose_name="tags", blank=True, related_name="musicas")
    observacoes = models.TextField("observações", blank=True)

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
        ordering = ["titulo", "artista"]
        verbose_name = "música"
        verbose_name_plural = "músicas"
        indexes = [models.Index(fields=["titulo"]), models.Index(fields=["artista"])]

    def __str__(self) -> str:
        return f"{self.titulo} — {self.artista}" if self.artista else self.titulo
