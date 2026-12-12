from django.contrib import admin

from .models import ItemRepertorio, Repertorio


class ItemRepertorioInline(admin.TabularInline):
    model = ItemRepertorio
    extra = 1
    autocomplete_fields = ["musica"]
    fields = ["ordem", "musica", "tom", "observacoes"]


@admin.register(Repertorio)
class RepertorioAdmin(admin.ModelAdmin):
    list_display = ["nome", "data", "local", "quantidade_musicas"]
    search_fields = ["nome", "local"]
    date_hierarchy = "data"
    inlines = [ItemRepertorioInline]
    readonly_fields = ["criado_por", "criado_em", "atualizado_em"]

    @admin.display(description="músicas")
    def quantidade_musicas(self, obj):
        return obj.itens.count()

    def save_model(self, request, obj, form, change):
        if not change and obj.criado_por_id is None:
            obj.criado_por = request.user
        super().save_model(request, obj, form, change)
