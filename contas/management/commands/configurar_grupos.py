from django.core.management.base import BaseCommand

from contas.grupos import configurar_grupos


class Command(BaseCommand):
    help = "Cria ou atualiza os grupos Editor e Músico com suas permissões."

    def handle(self, *args, **options):
        configurar_grupos()
        self.stdout.write(self.style.SUCCESS("Grupos configurados."))
