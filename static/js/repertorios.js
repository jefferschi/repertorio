/*
 * Arrastar e soltar para mudar a ordem das músicas do repertório.
 * Depende de SortableJS e htmx.
 */
(function () {
  "use strict";

  function csrf() {
    const cabecalhos = JSON.parse(document.body.getAttribute("hx-headers") || "{}");
    return cabecalhos["X-CSRFToken"] || "";
  }

  async function salvarOrdem(lista) {
    const dados = new URLSearchParams();
    lista.querySelectorAll(":scope > li[data-id]").forEach((li) => dados.append("item", li.dataset.id));

    const resposta = await fetch(lista.dataset.url, {
      method: "POST",
      headers: { "X-CSRFToken": csrf(), "HX-Request": "true" },
      body: dados,
    });
    if (!resposta.ok) {
      alert("Não foi possível salvar a nova ordem. Recarregue a página.");
      return;
    }
    // Troca a lista pela versão do servidor (números atualizados).
    const atual = document.getElementById("itens");
    atual.outerHTML = await resposta.text();
    const nova = document.getElementById("itens");
    htmx.process(nova);
    iniciar(nova);
  }

  function iniciar(raiz) {
    raiz.querySelectorAll("[data-ordenavel]").forEach((lista) => {
      if (lista.dataset.iniciado) return;
      lista.dataset.iniciado = "1";
      Sortable.create(lista, {
        handle: ".alca",
        animation: 150,
        ghostClass: "opacity-40",
        onEnd: (evento) => {
          if (evento.oldIndex !== evento.newIndex) salvarOrdem(lista);
        },
      });
    });
  }

  htmx.onLoad(iniciar);
})();
