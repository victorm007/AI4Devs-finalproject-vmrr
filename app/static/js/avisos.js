// Aviso cuando una captura del conteo no se guarda (TK-07; revisiones de f064942, m4, y de
// 5e7d800, m3). HTMX 2 no reemplaza nada con un 4xx o un 5xx ni con la red caída: sin esto,
// una captura que no se guardó se vería igual que una que sí. Solo escucha los
// <form class="captura">; el aviso nombra los renglones que fallaron y se queda hasta que
// cada uno se guarda. Archivo propio, sin JavaScript en línea (ADR-0002).
(function () {
  "use strict";
  var fallidos = {}; // id del <form> ("captura-2") -> nombre del Medicamento

  function captura(evento) {
    // requestConfig.elt es el elemento que hizo la petición, aunque la respuesta ya lo haya
    // reemplazado: entonces HTMX emite afterRequest desde un ancestro y detail.elt es ese
    // ancestro, no el <form> (revisión de 77be9b3, menor 2)
    var config = evento.detail.requestConfig;
    var elemento = (config && config.elt) || evento.detail.elt;
    return elemento && elemento.closest ? elemento.closest("form.captura") : null;
  }

  function mostrar() {
    var aviso = document.getElementById("aviso-conexion");
    if (!aviso) {
      return;
    }
    var nombres = Object.keys(fallidos).map(function (id) {
      return fallidos[id];
    });
    aviso.textContent = nombres.length
      ? "No se guardó: " + nombres.join(", ") +
        ". Revisa la conexión a la red del hogar y pulsa «Guardar» en cada uno."
      : "";
    aviso.classList.toggle("d-none", nombres.length === 0);
  }

  function fallo(evento) {
    var form = captura(evento);
    if (form) {
      fallidos[form.id] = form.dataset.medicamento;
      mostrar();
    }
  }

  document.addEventListener("htmx:sendError", fallo);
  document.addEventListener("htmx:responseError", fallo);
  document.addEventListener("htmx:afterRequest", function (evento) {
    // Un 200 con el error de la cantidad también cuenta: la petición llegó y el campo lo dice
    var form = captura(evento);
    if (form && evento.detail.successful && fallidos[form.id]) {
      delete fallidos[form.id];
      mostrar();
    }
  });
})();
