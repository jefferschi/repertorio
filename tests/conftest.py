import pytest
from django.contrib.auth.models import Group

from contas.grupos import EDITOR, MUSICO


@pytest.fixture
def editor(django_user_model):
    usuario = django_user_model.objects.create_user(
        "editor", password="senha-forte-123", is_staff=True
    )
    usuario.groups.add(Group.objects.get(name=EDITOR))
    return usuario


@pytest.fixture
def musico(django_user_model):
    usuario = django_user_model.objects.create_user("musico", password="senha-forte-123")
    usuario.groups.add(Group.objects.get(name=MUSICO))
    return usuario
