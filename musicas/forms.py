from django import forms

from .models import Musica, Tag

CLASSE_CAMPO = (
    "w-full rounded-lg border border-slate-600 bg-slate-900 px-3 py-2 "
    "focus:border-sky-500 focus:outline-none"
)


class MusicaForm(forms.ModelForm):
    tags_texto = forms.CharField(
        label="Tags",
        required=False,
        help_text="Separadas por vírgula. Ex.: louvor, rápida, abertura",
        max_length=500,
    )

    class Meta:
        model = Musica
        fields = ["titulo", "artista", "tom", "bpm", "capotraste", "conteudo", "observacoes"]
        widgets = {
            "conteudo": forms.Textarea(
                attrs={"rows": 20, "spellcheck": "false", "autocapitalize": "off"}
            ),
            "observacoes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["tags_texto"].initial = ", ".join(t.nome for t in self.instance.tags.all())
        for campo in self.fields.values():
            campo.widget.attrs.setdefault("class", CLASSE_CAMPO)
        self.fields["conteudo"].widget.attrs["class"] = CLASSE_CAMPO + " font-mono text-sm"

    def clean_tags_texto(self) -> list[str]:
        nomes = []
        for nome in self.cleaned_data["tags_texto"].split(","):
            nome = " ".join(nome.split()).lower()
            if nome and nome not in nomes:
                if len(nome) > Tag._meta.get_field("nome").max_length:
                    raise forms.ValidationError(f"Tag muito longa: “{nome}”.")
                nomes.append(nome)
        return nomes

    def _save_m2m(self):
        super()._save_m2m()
        tags = [Tag.objects.get_or_create(nome=nome)[0] for nome in self.cleaned_data["tags_texto"]]
        self.instance.tags.set(tags)
