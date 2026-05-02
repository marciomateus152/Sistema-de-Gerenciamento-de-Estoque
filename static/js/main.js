/**
 * SGE — JavaScript global
 * Funcionalidades: confirmação de exclusão, auto-dismiss de alertas.
 */

document.addEventListener("DOMContentLoaded", function () {

  // ----- Confirmação antes de submit destrutivo -----
  // Qualquer <form> com data-confirm="mensagem" exige confirmação do usuário.
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      const msg = form.dataset.confirm || "Tem certeza?";
      if (!window.confirm(msg)) {
        e.preventDefault();
      }
    });
  });

  // ----- Auto-dismiss de alertas após 5 segundos -----
  document.querySelectorAll(".alert.alert-dismissible").forEach(function (alert) {
    setTimeout(function () {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      if (bsAlert) bsAlert.close();
    }, 5000);
  });

  // ----- Ativa tooltips Bootstrap (atributo title) -----
  document.querySelectorAll('[title]').forEach(function (el) {
    new bootstrap.Tooltip(el, { trigger: "hover" });
  });

});
