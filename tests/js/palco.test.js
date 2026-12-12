// Testes das regras do modo palco (static/js/palco.js). Rodar com: node --test "tests/js/*.test.js"
const { test } = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");

const Palco = require(path.join(__dirname, "..", "..", "static/js/palco.js"));

test("lê o endereço do palco", () => {
  assert.deepEqual(Palco.interpretarHash("#5/3"), { repertorio: 5, posicao: 3 });
  assert.deepEqual(Palco.interpretarHash("#5"), { repertorio: 5, posicao: 1 });
  assert.deepEqual(Palco.interpretarHash("#5/0"), { repertorio: 5, posicao: 1 });
  assert.equal(Palco.interpretarHash(""), null);
  assert.equal(Palco.interpretarHash("#abc"), null);
  assert.equal(Palco.montarHash(5, 2), "#5/2");
});

test("setas trocam de música", () => {
  const meio = { noTopo: false, noFim: false };
  assert.equal(Palco.acaoDaTecla("ArrowRight", meio), "proxima");
  assert.equal(Palco.acaoDaTecla("ArrowLeft", meio), "anterior");
});

test("pedal desce a tela e, no fim da música, vai para a próxima", () => {
  for (const tecla of ["PageDown", "ArrowDown", " "]) {
    assert.equal(Palco.acaoDaTecla(tecla, { noTopo: true, noFim: false }), "descer");
    assert.equal(Palco.acaoDaTecla(tecla, { noTopo: false, noFim: true }), "proxima");
  }
});

test("pedal sobe a tela e, no começo, volta para a anterior", () => {
  for (const tecla of ["PageUp", "ArrowUp"]) {
    assert.equal(Palco.acaoDaTecla(tecla, { noTopo: false, noFim: true }), "subir");
    assert.equal(Palco.acaoDaTecla(tecla, { noTopo: true, noFim: false }), "anterior");
  }
});

test("outras teclas não fazem nada", () => {
  assert.equal(Palco.acaoDaTecla("a", { noTopo: true, noFim: true }), null);
  assert.equal(Palco.acaoDaTecla("Enter", { noTopo: true, noFim: true }), null);
});

test("deslizar para os lados troca de música; para cima e para baixo, não", () => {
  assert.equal(Palco.acaoDoDeslize(-150, 10), "proxima");
  assert.equal(Palco.acaoDoDeslize(150, -20), "anterior");
  assert.equal(Palco.acaoDoDeslize(-40, 0), null); // curto demais
  assert.equal(Palco.acaoDoDeslize(-120, 200), null); // rolagem vertical
});
