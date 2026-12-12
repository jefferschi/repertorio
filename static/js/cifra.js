/*
 * Cifra: conversão, transposição e exibição de cifras em ChordPro.
 *
 * Usa a biblioteca ChordSheetJS (variável global `ChordSheetJS`) para interpretar
 * o ChordPro e transpor. O reconhecimento de acordes no formato "acorde em cima
 * da letra" é próprio, mais rígido que o da biblioteca, para não confundir
 * palavras como "Intro" ou "Do" com acordes.
 *
 * Funciona no navegador (window.Cifra) e no Node, para os testes (module.exports).
 */
(function (raiz) {
  "use strict";

  // ---------------------------------------------------------------- acordes

  // Ex.: G, Em7, C/E, F#m7(b5), A7M(9), Bb7+, Dsus4, C9/E, Gº, D/F#
  const RE_ACORDE =
    /^[A-G][#b]?(?:maj|min|dim|aug|sus|add|m|M|º|°|\+|-|#|b|\d)*(?:\([0-9#b+\-,/ M]*\))?(?:\/[A-G][#b]?)?$/;

  // Símbolos que podem aparecer na linha de acordes sem serem acordes.
  const RE_SIMBOLO = /^(?:\||\|\||\|:|:\||\/|x|-|%|\(?\d+x\)?|N\.?C\.?|N\/C|\.+)$/i;

  // Linha de tablatura: "e|---3---|", "E|-0-2-|"
  const RE_TAB = /^\s*[eBGDAEbgda]\s*\|[-0-9|hpbr/\\~x.() ]*$/;

  // Cabeçalho de seção: "[Intro]", "[Refrão]", "[Primeira Parte] G D Em"
  const RE_SECAO = /^\s*\[([^\]]+)\]\s*(.*)$/;

  // "Tom: G" (comum em cifras copiadas de sites)
  const RE_TOM = /^\s*tom\s*:\s*([A-G][#b]?m?)\b.*$/i;

  function ehAcorde(token) {
    return RE_ACORDE.test(token);
  }

  function ehLinhaDeAcordes(linha) {
    const tokens = linha.trim().split(/\s+/).filter(Boolean);
    if (!tokens.length) return false;
    let acordes = 0;
    for (const token of tokens) {
      if (ehAcorde(token)) acordes++;
      else if (!RE_SIMBOLO.test(token)) return false;
    }
    return acordes > 0;
  }

  // -------------------------------------------------------- formato ChordPro

  /** Diz se o texto já está em ChordPro (acordes entre colchetes ou diretivas). */
  function ehChordPro(texto) {
    if (/^\s*\{[^}]*\}\s*$/m.test(texto)) return true;
    const re = /\[([^\]]+)\]/g;
    let m;
    while ((m = re.exec(texto))) {
      if (ehAcorde(m[1].trim())) return true;
    }
    return false;
  }

  function acordesEmLinha(linha) {
    // "G   D  Em" → "[G]   [D]  [Em]" (mantém o espaçamento)
    return linha.trim().replace(/\S+/g, (token) => `[${token}]`);
  }

  function juntarAcordesELetra(linhaAcordes, letra) {
    const posicoes = [];
    const re = /\S+/g;
    let m;
    while ((m = re.exec(linhaAcordes))) posicoes.push([m.index, m[0]]);

    let resultado = letra.replace(/\s+$/, "");
    const ultima = posicoes.length ? posicoes[posicoes.length - 1][0] : 0;
    if (resultado.length < ultima) resultado = resultado.padEnd(ultima, " ");

    // Insere da direita para a esquerda para não deslocar as posições.
    for (let i = posicoes.length - 1; i >= 0; i--) {
      const [pos, acorde] = posicoes[i];
      resultado = `${resultado.slice(0, pos)}[${acorde}]${resultado.slice(pos)}`;
    }
    return resultado.replace(/\s+$/, "");
  }

  /**
   * Converte uma cifra no formato "acorde em cima da letra" para ChordPro.
   * Se o texto já estiver em ChordPro, devolve como está.
   * Retorna { chordpro, tom } — `tom` vem de uma linha "Tom: X", se houver.
   */
  function converter(texto) {
    const normalizado = (texto || "").replace(/\r\n?/g, "\n").replace(/\t/g, "    ");
    if (ehChordPro(normalizado)) return { chordpro: normalizado.trim(), tom: null };

    const linhas = normalizado.split("\n");
    const saida = [];
    let tom = null;
    let emTab = false;

    const fecharTab = () => {
      if (emTab) saida.push("{end_of_tab}");
      emTab = false;
    };

    for (let i = 0; i < linhas.length; i++) {
      const linha = linhas[i];

      if (RE_TAB.test(linha)) {
        if (!emTab) saida.push("{start_of_tab}");
        emTab = true;
        saida.push(linha.replace(/\s+$/, ""));
        continue;
      }
      fecharTab();

      const tomMatch = !tom && linha.match(RE_TOM);
      if (tomMatch) {
        tom = tomMatch[1];
        continue;
      }

      const secao = linha.match(RE_SECAO);
      if (secao && !ehAcorde(secao[1].trim())) {
        saida.push(`{comment: ${secao[1].trim()}}`);
        const resto = secao[2];
        if (resto && ehLinhaDeAcordes(resto)) saida.push(acordesEmLinha(resto));
        else if (resto) saida.push(resto);
        continue;
      }

      if (ehLinhaDeAcordes(linha)) {
        const proxima = linhas[i + 1];
        const proximaEhLetra =
          proxima !== undefined &&
          proxima.trim() !== "" &&
          !ehLinhaDeAcordes(proxima) &&
          !RE_TAB.test(proxima) &&
          !RE_SECAO.test(proxima);
        if (proximaEhLetra) {
          saida.push(juntarAcordesELetra(linha, proxima));
          i++;
        } else {
          saida.push(acordesEmLinha(linha));
        }
        continue;
      }

      saida.push(linha.replace(/\s+$/, ""));
    }
    fecharTab();

    // Junta linhas em branco repetidas e tira as das pontas.
    const chordpro = saida
      .join("\n")
      .replace(/\n{3,}/g, "\n\n")
      .trim();
    return { chordpro, tom };
  }

  // ------------------------------------------------------------- transposição

  const SEMITOM = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
  // Nomes de tom mais usados para cada semitom (evita D#, A# etc. como tom).
  const MAIORES = ["C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"];
  const MENORES = ["Cm", "C#m", "Dm", "Ebm", "Em", "Fm", "F#m", "Gm", "G#m", "Am", "Bbm", "Bm"];

  function semitomDoTom(tom) {
    const m = /^([A-G])([#b]?)(m?)$/.exec(tom || "");
    if (!m) return null;
    let valor = SEMITOM[m[1]];
    if (m[2] === "#") valor += 1;
    if (m[2] === "b") valor -= 1;
    return { valor: (valor + 12) % 12, menor: m[3] === "m" };
  }

  /** Tom resultante de transpor `tom` em `semitons`. Ex.: transporTom("G", 2) → "A". */
  function transporTom(tom, semitons) {
    const info = semitomDoTom(tom);
    if (!info) return null;
    const indice = (((info.valor + semitons) % 12) + 12) % 12;
    return (info.menor ? MENORES : MAIORES)[indice];
  }

  /** Semitons entre dois tons, entre -5 e +6. Ex.: distancia("G", "A") → 2. */
  function distancia(de, para) {
    const a = semitomDoTom(de);
    const b = semitomDoTom(para);
    if (!a || !b) return 0;
    let d = (((b.valor - a.valor) % 12) + 12) % 12;
    if (d > 6) d -= 12;
    return d;
  }

  // ----------------------------------------------------------------- exibição

  function escaparHtml(texto) {
    return texto.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  /**
   * Gera o HTML da cifra.
   * opcoes.tom: tom cadastrado; opcoes.semitons: quanto transpor.
   */
  function renderizar(chordpro, opcoes = {}) {
    const CSJ = raiz.ChordSheetJS;
    const semitons = opcoes.semitons || 0;
    // A biblioteca não escapa HTML: escapamos antes de interpretar.
    let song = new CSJ.ChordProParser().parse(escaparHtml(chordpro || ""));

    if (semitons) {
      const tomAlvo = transporTom(opcoes.tom, semitons);
      song = tomAlvo ? song.setKey(opcoes.tom).changeKey(tomAlvo) : song.transpose(semitons);
    }
    // normalizeChords: false mantém a notação escrita (D4, A7M, C7+), sem trocar por "Dsus".
    return new CSJ.HtmlDivFormatter({ normalizeChords: false }).format(song);
  }

  const Cifra = {
    ehAcorde,
    ehLinhaDeAcordes,
    ehChordPro,
    converter,
    transporTom,
    distancia,
    renderizar,
    escaparHtml,
  };

  if (typeof module !== "undefined" && module.exports) module.exports = Cifra;
  raiz.Cifra = Cifra;
})(typeof window !== "undefined" ? window : globalThis);
