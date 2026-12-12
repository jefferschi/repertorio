from django.contrib import admin

from .models import Musica, Tag


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ["nome"]


@admin.register(Musica)
class MusicaAdmin(admin.ModelAdmin):
    list_display = ["titulo", "artista", "tom", "bpm", "capotraste", "atualizado_em"]
    list_filter = ["tags", "tom"]
    search_fields = ["titulo", "artista", "conteudo"]
    filter_horizontal = ["tags"]
    readonly_fields = ["criado_por", "criado_em", "atualizado_em"]
    fieldsets = [
        (None, {"fields": ["titulo", "artista", ("tom", "bpm", "capotraste"), "tags"]}),
        ("Cifra", {"fields": ["conteudo"]}),
        ("Outros", {"fields": ["observacoes", "criado_por", "criado_em", "atualizado_em"]}),
    ]

    def save_model(self, request, obj, form, change):
        if not change and obj.criado_por_id is None:
            obj.criado_por = request.user
        super().save_model(request, obj, form, change)
