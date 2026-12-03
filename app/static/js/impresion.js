// Botón "Imprimir" (TK-09; punto de integración 14): abre el diálogo del navegador. Escucha en
// document para que sirva también con lo que reemplaza HTMX. Sin JavaScript en línea (ADR-0029).
document.addEventListener("click", function (evento) {
  if (evento.target.closest("[data-imprimir]")) {
    window.print();
  }
});
