/*
 * Componentes Alpine das telas de músicas. Depende de cifra.js.
 */
document.addEventListener("alpine:init", () => {
  const CHAVE_FONTE = "repertorio:tamanho-fonte";

  function lerJson(id) {
    const el = document.getElementById(id);
    return el ? JSON.parse(el.textContent) : "";
  }

  function renderizarSeguro(conteudo, opcoes) {
    try {
      return Cifra.renderizar(conteudo, opcoes);
    } catch (erro) {
      console.error(erro);
      return `<p class="text-red-300">Não foi possível ler a cifra.</p><pre>${Cifra.escaparHtml(conteudo)}</pre>`;
    }
  }

  // Tamanho da fonte da cifra, guardado no aparelho.
  Alpine.store("fonte", {
    tamanho: Number(localStorage.getItem(CHAVE_FONTE)) || 18,
    mudar(delta) {
      this.tamanho = Math.min(40, Math.max(12, this.tamanho + delta));
      localStorage.setItem(CHAVE_FONTE, this.tamanho);
    },
  });

  // Visualização com transposição.
  // tomInicial: abre já transposto (ex.: no tom do show, vindo de um repertório).
  Alpine.data("visualizadorCifra", (idConteudo, tom, tomInicial) => ({
    conteudo: lerJson(idConteudo),
    tom: tom || "",
    semitons: tom && tomInicial ? Cifra.distancia(tom, tomInicial) : 0,

    get tomAtual() {
      return this.tom ? Cifra.transporTom(this.tom, this.semitons) : "";
    },
    get html() {
      return renderizarSeguro(this.conteudo, { tom: this.tom, semitons: this.semitons });
    },
    get rotuloTransposicao() {
      if (!this.semitons) return "original";
      return (this.semitons > 0 ? "+" : "") + this.semitons;
    },
    transpor(delta) {
      this.semitons = ((((this.semitons + delta) % 12) + 18) % 12) - 6 || 0;
    },
    escolherTom(alvo) {
      this.semitons = Cifra.distancia(this.tom, alvo);
    },
  }));

  // Editor com conversão automática e pré-visualização.
  Alpine.data("editorCifra", (idConteudo) => ({
    conteudo: lerJson(idConteudo),
    aba: "editar",
    aviso: "",

    get html() {
      return renderizarSeguro(this.conteudo, {});
    },
    aplicarConversao(texto) {
      const { chordpro, tom } = Cifra.converter(texto);
      this.conteudo = chordpro;
      const campoTom = document.getElementById("id_tom");
      if (tom && campoTom && !campoTom.value) campoTom.value = tom;
      this.aviso = "Cifra convertida para ChordPro. Confira a posição dos acordes.";
    },
    aoColar(evento) {
      const texto = evento.clipboardData.getData("text");
      if (this.conteudo.trim() || Cifra.ehChordPro(texto)) return;
      evento.preventDefault();
      this.aplicarConversao(texto);
    },
    converter() {
      if (Cifra.ehChordPro(this.conteudo)) {
        this.aviso = "A cifra já está em ChordPro.";
        return;
      }
      this.aplicarConversao(this.conteudo);
    },
  }));
});
