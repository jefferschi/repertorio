from django.apps import AppConfig
from django.db.models.signals import post_migrate


def _configurar_grupos(sender, **kwargs):
    # Roda depois do migrate do último app do projeto, quando todas as
    # permissões de músicas e repertórios já existem.
    if sender.label == "repertorios":
        from .grupos import configurar_grupos

        configurar_grupos()


class ContasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "contas"
    verbose_name = "contas"

    def ready(self):
        post_migrate.connect(_configurar_grupos, dispatch_uid="contas_configurar_grupos")
