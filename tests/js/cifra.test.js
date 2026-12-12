// Testes do static/js/cifra.js. Rodar com: node --test tests/js/
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const raiz = path.join(__dirname, "..", "..");
vm.runInThisContext(
  fs.readFileSync(path.join(raiz, "static/vendor/chordsheetjs-18.0.0.min.js"), "utf8") +
    ";globalThis.ChordSheetJS = ChordSheetJS;",
);
const Cifra = require(path.join(raiz, "static/js/cifra.js"));

test("reconhece acordes comuns e rejeita palavras", () => {
  for (const acorde of ["G", "Em7", "C/E", "F#m7(b5)", "A7M(9)", "Bb7+", "Dsus4", "D/F#", "Gº", "C9/E", "Am(9)"]) {
    assert.ok(Cifra.ehAcorde(acorde), acorde);
  }
  for (const palavra of ["Intro", "Do", "Ela", "Bem", "Agora", "Refrão", "E|---", "Cada"]) {
    assert.ok(!Cifra.ehAcorde(palavra), palavra);
  }
});

test("linha de acordes aceita símbolos de ritmo e repetição", () => {
  assert.ok(Cifra.ehLinhaDeAcordes("G  D  Em  C"));
  assert.ok(Cifra.ehLinhaDeAcordes("| G / / / | D | (2x)"));
  assert.ok(!Cifra.ehLinhaDeAcordes("E o sol desperta o mar"));
  assert.ok(!Cifra.ehLinhaDeAcordes(""));
  assert.ok(!Cifra.ehLinhaDeAcordes("| / x"));
});

test("converte acorde em cima da letra para ChordPro", () => {
  const texto = [
    "Tom: G",
    "",
    "[Intro] G  D  Em  C",
    "",
    "[Primeira Parte]",
    "G" + " ".repeat(14) + "D",
    "Quando a manhã chega devagar",
    "Em" + " ".repeat(17) + "C",
    "E o sol desperta o mar",
  ].join("\n");

  const { chordpro, tom } = Cifra.converter(texto);
  assert.equal(tom, "G");
  assert.equal(
    chordpro,
    [
      "{comment: Intro}",
      "[G]  [D]  [Em]  [C]",
      "",
      "{comment: Primeira Parte}",
      "[G]Quando a manhã [D]chega devagar",
      "[Em]E o sol desperta o [C]mar",
    ].join("\n"),
  );
});

test("acorde depois do fim da letra fica no fim da linha", () => {
  const { chordpro } = Cifra.converter("G         D\nOi");
  assert.equal(chordpro, "[G]Oi        [D]");
});

test("linhas de tablatura viram bloco de tab", () => {
  const { chordpro } = Cifra.converter("e|---3---|\nB|---0---|\nLetra");
  assert.equal(chordpro, "{start_of_tab}\ne|---3---|\nB|---0---|\n{end_of_tab}\nLetra");
});

test("texto que já está em ChordPro não é alterado", () => {
  const texto = "{comment: Refrão}\n[G]Letra [D]aqui";
  assert.equal(Cifra.converter(texto).chordpro, texto);
  assert.ok(Cifra.ehChordPro("[Am]Letra"));
  assert.ok(!Cifra.ehChordPro("[Intro] G D"));
});

test("transporta tons preferindo os nomes mais usados", () => {
  assert.equal(Cifra.transporTom("G", 2), "A");
  assert.equal(Cifra.transporTom("G", 1), "Ab");
  assert.equal(Cifra.transporTom("C", -1), "B");
  assert.equal(Cifra.transporTom("Am", 1), "Bbm");
  assert.equal(Cifra.transporTom("Em", 2), "F#m");
  assert.equal(Cifra.transporTom("", 2), null);
  assert.equal(Cifra.distancia("G", "A"), 2);
  assert.equal(Cifra.distancia("G", "F"), -2);
  assert.equal(Cifra.distancia("C", "F#"), 6);
});

test("renderiza HTML transposto", () => {
  const html = Cifra.renderizar("[G]Letra [D/F#]aqui", { tom: "G", semitons: 2 });
  assert.match(html, /<div class="chord">A<\/div>/);
  assert.match(html, /<div class="chord">E\/G#<\/div>/);
});

test("mantém a notação brasileira dos acordes", () => {
  const acordes = (html) => [...html.matchAll(/<div class="chord">([^<]+)<\/div>/g)].map((m) => m[1]);
  const fonte = "[D4]a [A7M]b [C7+]c [Bbm7(b5)]d [G7M(9)]e";
  assert.deepEqual(acordes(Cifra.renderizar(fonte)), ["D4", "A7M", "C7+", "Bbm7(b5)", "G7M(9)"]);
  assert.deepEqual(acordes(Cifra.renderizar(fonte, { tom: "G", semitons: 2 })), [
    "E4",
    "B7M",
    "D7+",
    "Cm7(b5)",
    "A7M(9)",
  ]);
});

test("transpõe sem tom cadastrado", () => {
  const html = Cifra.renderizar("[C]Oi", { semitons: 2 });
  assert.match(html, /<div class="chord">D<\/div>/);
});

test("escapa HTML da letra", () => {
  const html = Cifra.renderizar('[G]<img src=x onerror="alert(1)">');
  assert.ok(!html.includes("<img"));
  assert.ok(html.includes("&lt;img"));
});
