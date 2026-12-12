/*
 * Modo palco: mostra as músicas de um repertório, uma por vez, em tela cheia.
 *
 * Endereço: /palco/#<repertório>/<posição da música>, ex.: /palco/#5/2
 *
 * Navegação:
 *   - botões ‹ ›, lista de músicas ou deslizar o dedo para os lados;
 *   - teclado ou pedal Bluetooth:
 *       → / ←                      próxima / anterior
 *       PageDown, ↓, espaço         desce a tela; no fim da música, vai para a próxima
 *       PageUp, ↑                   sobe a tela; no começo, volta para a anterior
 *
 * Depende de cifra.js (e ChordSheetJS) e Alpine.js.
 */
(function (raiz) {
  "use strict";

  // ------------------------------------------------- regras (testáveis no Node)

  /** "#5/3" → { repertorio: 5, posicao: 3 }. Posição começa em 1. */
  function interpretarHash(hash) {
    const m = /^#?(\d+)(?:\/(\d+))?$/.exec(hash || "");
    if (!m) return null;
    return { repertorio: Number(m[1]), posicao: Math.max(1, Number(m[2] || 1)) };
  }

  function montarHash(repertorio, posicao) {
    return `#${repertorio}/${posicao}`;
  }

  const TECLAS_PROXIMA = ["ArrowRight", "MediaTrackNext"];
  const TECLAS_ANTERIOR = ["ArrowLeft", "MediaTrackPrevious"];
  const TECLAS_DESCER = ["PageDown", "ArrowDown", " ", "Spacebar"];
  const TECLAS_SUBIR = ["PageUp", "ArrowUp"];

  /**
   * O que fazer com uma tecla (ou pedal).
   * posicao: { noTopo, noFim } da rolagem da música atual.
   * Retorna "proxima", "anterior", "descer", "subir" ou null.
   */
  function acaoDaTecla(tecla, posicao) {
    if (TECLAS_PROXIMA.includes(tecla)) return "proxima";
    if (TECLAS_ANTERIOR.includes(tecla)) return "anterior";
    if (TECLAS_DESCER.includes(tecla)) return posicao.noFim ? "proxima" : "descer";
    if (TECLAS_SUBIR.includes(tecla)) return posicao.noTopo ? "anterior" : "subir";
    return null;
  }

  /** Gesto de deslizar: dedo para a esquerda = próxima; para a direita = anterior. */
  function acaoDoDeslize(dx, dy, limite = 80) {
    if (Math.abs(dx) < limite || Math.abs(dx) < Math.abs(dy) * 1.5) return null;
    return dx < 0 ? "proxima" : "anterior";
  }

  const PalcoRegras = { interpretarHash, montarHash, acaoDaTecla, acaoDoDeslize };
  if (typeof module !== "undefined" && module.exports) module.exports = PalcoRegras;
  raiz.PalcoRegras = PalcoRegras;

  if (typeof document === "undefined") return;

  // ------------------------------------------------------------- componente

  const CHAVE_FONTE = "repertorio:palco:fonte";
  const CHAVE_VELOCIDADE = "repertorio:palco:velocidade";
  const CHAVE_CONTROLES = "repertorio:palco:controles";

  function noTopo() {
    return window.scrollY <= 4;
  }
  function noFim() {
    return window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4;
  }

  document.addEventListener("alpine:init", () => {
    Alpine.data("palco", (urlApi, urlRepertorio) => ({
      carregando: true,
      erro: "",
      precisaLogin: false,
      repertorio: null,
      indice: 0,
      ajuste: 0, // transposição extra, só nesta tela
      fonte: Number(localStorage.getItem(CHAVE_FONTE)) || 24,
      velocidade: Number(localStorage.getItem(CHAVE_VELOCIDADE)) || 30, // pixels por segundo
      rolando: false,
      listaAberta: false,
      controlesAbertos: localStorage.getItem(CHAVE_CONTROLES) !== "fechados",
      telaCheia: false,
      _trava: null,
      _toque: null,

      init() {
        window.addEventListener("hashchange", () => this.aplicarHash());
        window.addEventListener("keydown", (e) => this.aoTeclar(e));
        window.addEventListener("touchstart", (e) => this.aoTocar(e), { passive: true });
        window.addEventListener("touchend", (e) => this.aoSoltar(e), { passive: true });
        document.addEventListener("fullscreenchange", () => {
          this.telaCheia = Boolean(document.fullscreenElement);
        });
        document.addEventListener("visibilitychange", () => {
          if (document.visibilityState === "visible") this.manterTelaLigada();
        });
        this.manterTelaLigada();
        this.aplicarHash();
      },

      // ------------------------------------------------------------ dados

      async carregar(id) {
        this.carregando = true;
        this.erro = "";
        this.precisaLogin = false;
        try {
          const resposta = await fetch(`${urlApi}repertorios/${id}`, {
            headers: { Accept: "application/json" },
            credentials: "same-origin",
          });
          if (resposta.status === 401 || resposta.status === 403) {
            this.precisaLogin = true;
            throw new Error("Sua sessão expirou. Entre de novo para abrir o repertório.");
          }
          if (resposta.status === 404) throw new Error("Repertório não encontrado.");
          if (!resposta.ok) throw new Error("Não foi possível carregar o repertório.");
          this.repertorio = await resposta.json();
          document.title = `${this.repertorio.nome} · Palco`;
        } catch (erro) {
          this.repertorio = null;
          this.erro =
            erro instanceof TypeError ? "Sem conexão com o servidor." : erro.message;
        } finally {
          this.carregando = false;
        }
      },

      async aplicarHash() {
        const destino = interpretarHash(location.hash);
        if (!destino) {
          this.carregando = false;
          this.erro = "Abra o modo palco a partir de um repertório.";
          return;
        }
        if (!this.repertorio || this.repertorio.id !== destino.repertorio) {
          await this.carregar(destino.repertorio);
          if (!this.repertorio) return;
        }
        const total = this.repertorio.musicas.length;
        const indice = Math.min(destino.posicao, Math.max(total, 1)) - 1;
        if (indice !== this.indice || !this._mostrou) {
          this.indice = indice;
          this.ajuste = 0;
          this.pararRolagem();
          window.scrollTo(0, 0);
        }
        this._mostrou = true;
      },

      // ---------------------------------------------------------- música atual

      get total() {
        return this.repertorio ? this.repertorio.musicas.length : 0;
      },
      get musica() {
        return this.repertorio ? this.repertorio.musicas[this.indice] || null : null;
      },
      get proximaMusica() {
        return this.repertorio ? this.repertorio.musicas[this.indice + 1] || null : null;
      },
      get semitons() {
        const m = this.musica;
        if (!m) return 0;
        return Cifra.distancia(m.tom_original, m.tom_show) + this.ajuste;
      },
      get tomAtual() {
        const m = this.musica;
        if (!m) return "";
        return m.tom_original ? Cifra.transporTom(m.tom_original, this.semitons) : m.tom_show;
      },
      get html() {
        const m = this.musica;
        if (!m || !m.conteudo) return "";
        try {
          return Cifra.renderizar(m.conteudo, { tom: m.tom_original, semitons: this.semitons });
        } catch (erro) {
          console.error(erro);
          return `<pre>${Cifra.escaparHtml(m.conteudo)}</pre>`;
        }
      },
      get linkRepertorio() {
        return this.repertorio ? urlRepertorio.replace("0", this.repertorio.id) : "/";
      },
      tomDe(m) {
        return m.tom_show || "";
      },

      // ------------------------------------------------------------ navegação

      ir(indice) {
        if (!this.repertorio || indice < 0 || indice >= this.total) return;
        this.listaAberta = false;
        // replace: o botão "voltar" do aparelho sai do palco em vez de passar música por música.
        location.replace(montarHash(this.repertorio.id, indice + 1));
      },
      proxima() {
        this.ir(this.indice + 1);
      },
      anterior() {
        this.ir(this.indice - 1);
      },
      executar(acao) {
        if (acao === "proxima") this.proxima();
        else if (acao === "anterior") this.anterior();
        else if (acao === "descer") window.scrollBy({ top: window.innerHeight * 0.75, behavior: "smooth" });
        else if (acao === "subir") window.scrollBy({ top: -window.innerHeight * 0.75, behavior: "smooth" });
      },

      aoTeclar(evento) {
        if (evento.target.closest("input, select, textarea, button")) {
          if (evento.key === " " || evento.key === "Enter") return;
        }
        if (evento.altKey || evento.ctrlKey || evento.metaKey) return;
        if (evento.key === "Escape" && this.listaAberta) {
          this.listaAberta = false;
          return;
        }
        const acao = acaoDaTecla(evento.key, { noTopo: noTopo(), noFim: noFim() });
        if (!acao) return;
        evento.preventDefault();
        this.executar(acao);
      },

      aoTocar(evento) {
        if (this.listaAberta || evento.touches.length !== 1) {
          this._toque = null;
          return;
        }
        const t = evento.touches[0];
        this._toque = { x: t.clientX, y: t.clientY };
      },
      aoSoltar(evento) {
        if (!this._toque) return;
        const t = evento.changedTouches[0];
        const acao = acaoDoDeslize(t.clientX - this._toque.x, t.clientY - this._toque.y);
        this._toque = null;
        if (acao) this.executar(acao);
      },

      alternarControles() {
        this.controlesAbertos = !this.controlesAbertos;
        localStorage.setItem(CHAVE_CONTROLES, this.controlesAbertos ? "abertos" : "fechados");
      },

      // -------------------------------------------------------- tom e fonte

      transpor(delta) {
        this.ajuste += delta;
      },
      mudarFonte(delta) {
        this.fonte = Math.min(56, Math.max(14, this.fonte + delta));
        localStorage.setItem(CHAVE_FONTE, this.fonte);
      },

      // ------------------------------------------------------ rolagem automática

      alternarRolagem() {
        if (this.rolando) this.pararRolagem();
        else this.iniciarRolagem();
      },
      iniciarRolagem() {
        if (noFim()) return;
        this.rolando = true;
        let anterior = performance.now();
        let acumulado = 0;
        const passo = (agora) => {
          if (!this.rolando) return;
          acumulado += (this.velocidade * (agora - anterior)) / 1000;
          anterior = agora;
          const pixels = Math.floor(acumulado);
          if (pixels >= 1) {
            window.scrollBy(0, pixels);
            acumulado -= pixels;
          }
          if (noFim()) {
            this.rolando = false;
            return;
          }
          requestAnimationFrame(passo);
        };
        requestAnimationFrame(passo);
      },
      pararRolagem() {
        this.rolando = false;
      },
      mudarVelocidade(delta) {
        this.velocidade = Math.min(200, Math.max(5, this.velocidade + delta));
        localStorage.setItem(CHAVE_VELOCIDADE, this.velocidade);
      },

      // --------------------------------------------------- tela cheia e tela ligada

      async alternarTelaCheia() {
        try {
          if (document.fullscreenElement) await document.exitFullscreen();
          else await document.documentElement.requestFullscreen();
        } catch (erro) {
          console.warn("Tela cheia indisponível", erro);
        }
        this.manterTelaLigada();
      },
      async manterTelaLigada() {
        if (!("wakeLock" in navigator) || this._trava) return;
        try {
          this._trava = await navigator.wakeLock.request("screen");
          this._trava.addEventListener("release", () => {
            this._trava = null;
          });
        } catch (erro) {
          // Sem permissão (ex.: página sem HTTPS). A tela pode apagar sozinha.
          this._trava = null;
        }
      },
    }));
  });
})(typeof window !== "undefined" ? window : globalThis);
