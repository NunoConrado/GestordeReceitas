/* GesRec: pequenos apoios no navegador. Sem bibliotecas; tudo continua a funcionar sem JavaScript,
   só com menos conforto (a confirmação e a verificação imediata dos valores). */
(function () {
  "use strict";

  /* ---- Confirmação de ações que não se desfazem ----------------------------------- */
  var dialogo = document.getElementById("dlg-confirmar");
  var pendente = null;

  function abrirConfirmacao(botao) {
    var texto = botao.getAttribute("data-confirmar");
    document.getElementById("dlg-texto").textContent = texto;
    pendente = botao;
    if (dialogo && typeof dialogo.showModal === "function") {
      dialogo.showModal();
      document.getElementById("dlg-ok").focus();
    } else if (window.confirm(texto)) {
      concluir(botao);
    }
  }

  function concluir(botao) {
    var form = botao.form;
    botao.setAttribute("data-confirmado", "1");
    if (form.requestSubmit) { form.requestSubmit(botao); } else { form.submit(); }
  }

  document.addEventListener("click", function (ev) {
    var botao = ev.target.closest("button[data-confirmar]");
    if (!botao || botao.getAttribute("data-confirmado") === "1") { return; }
    var exige = botao.getAttribute("data-exige");
    if (exige) {
      var campo = document.getElementById(exige);
      if (campo && !campo.value.trim()) {
        ev.preventDefault();
        campo.setCustomValidity("Preencha este campo para continuar.");
        campo.reportValidity();
        campo.addEventListener("input", function () { campo.setCustomValidity(""); }, { once: true });
        return;
      }
    }
    ev.preventDefault();
    abrirConfirmacao(botao);
  });

  if (dialogo) {
    document.getElementById("dlg-ok").addEventListener("click", function () {
      var botao = pendente; pendente = null;
      dialogo.close();
      if (botao) { concluir(botao); }
    });
    document.getElementById("dlg-cancelar").addEventListener("click", function () {
      pendente = null; dialogo.close();
    });
  }

  /* ---- Verificação imediata no editor de versões ---------------------------------- */
  function numero(texto) {
    var t = (texto || "").trim().replace(/\s/g, "").replace(",", ".");
    if (t === "" || !/^-?\d+(\.\d+)?$/.test(t)) { return NaN; }
    return parseFloat(t);
  }

  function mensagemLinha(linha) {
    var campos = {};
    linha.querySelectorAll("input[data-campo]").forEach(function (i) { campos[i.getAttribute("data-campo")] = i; });
    if (!campos.min) { return ""; }
    var v = { min: numero(campos.min.value), nom: numero(campos.nom.value), max: numero(campos.max.value) };
    var vazios = [campos.min, campos.nom, campos.max].every(function (i) { return i.value.trim() === ""; });
    if (vazios) { return ""; }
    if (isNaN(v.min) || isNaN(v.nom) || isNaN(v.max)) { return "Preencha os três valores com números."; }
    if (!(v.min <= v.nom && v.nom <= v.max)) { return "Tem de ser mínimo ≤ nominal ≤ máximo."; }
    var amin = numero(linha.getAttribute("data-abs-min")), amax = numero(linha.getAttribute("data-abs-max"));
    if (!isNaN(amin) && v.min < amin) { return "O mínimo não pode ser inferior a " + amin.toString().replace(".", ",") + "."; }
    if (!isNaN(amax) && v.max > amax) { return "O máximo não pode ser superior a " + amax.toString().replace(".", ",") + "."; }
    return "";
  }

  function verificar(linha) {
    var aviso = linha.querySelector(".erro-linha");
    var msg = mensagemLinha(linha);
    linha.querySelectorAll("input[data-campo]").forEach(function (i) {
      if (msg) { i.setAttribute("aria-invalid", "true"); } else { i.removeAttribute("aria-invalid"); }
    });
    linha.classList.toggle("linha-erro", !!msg);
    if (aviso) { aviso.textContent = msg; aviso.hidden = !msg; }
  }

  document.querySelectorAll("tr.linha-param").forEach(function (linha) {
    linha.addEventListener("input", function () { verificar(linha); });
  });

  /* ---- Foco no campo do lote, sem fazer a página saltar -------------------------------
     O campo fica no fim da receita. Com o atributo «autofocus» o navegador levava a página até lá
     e o operador deixava de ver os valores a usar; assim o leitor de códigos de barras escreve logo
     no campo e o ecrã fica no topo. */
  var foco = document.querySelector("[data-foco='sem-saltar']");
  if (foco) {
    try { foco.focus({ preventScroll: true }); } catch (e) { foco.focus(); }
  }
})();
