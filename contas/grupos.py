"""Grupos de permissão da banda.

- Editor: cria, edita e apaga músicas e repertórios.
- Músico: apenas visualiza.
"""

from django.contrib.auth.models import Group, Permission

EDITOR = "Editor"
MUSICO = "Músico"

MODELOS = [
    ("musicas", "musica"),
    ("musicas", "tag"),
    ("repertorios", "repertorio"),
    ("repertorios", "itemrepertorio"),
]


def _permissoes(acoes: list[str]) -> list[Permission]:
    codenames = [f"{acao}_{modelo}" for _, modelo in MODELOS for acao in acoes]
    apps = {app for app, _ in MODELOS}
    return list(Permission.objects.filter(content_type__app_label__in=apps, codename__in=codenames))


def configurar_grupos() -> None:
    """Cria ou atualiza os grupos. Pode rodar quantas vezes quiser."""
    editor, _ = Group.objects.get_or_create(name=EDITOR)
    editor.permissions.set(_permissoes(["add", "change", "delete", "view"]))

    musico, _ = Group.objects.get_or_create(name=MUSICO)
    musico.permissions.set(_permissoes(["view"]))


def eh_editor(usuario) -> bool:
    return usuario.is_superuser or usuario.groups.filter(name=EDITOR).exists()
