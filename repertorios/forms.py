from django import forms

from musicas.forms import CLASSE_CAMPO

from .models import ItemRepertorio, Repertorio


class RepertorioForm(forms.ModelForm):
    class Meta:
        model = Repertorio
        fields = ["nome", "data", "local", "observacoes"]
        widgets = {
            "data": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "observacoes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs.setdefault("class", CLASSE_CAMPO)


class ItemForm(forms.ModelForm):
    class Meta:
        model = ItemRepertorio
        fields = ["tom", "observacoes"]
