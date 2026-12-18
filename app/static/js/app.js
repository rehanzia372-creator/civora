/* Civora interface behaviour: theme switch, 3D tilt, login characters, forms. */
(function () {
  "use strict";
  var root = document.documentElement;
  var calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var toggle = document.getElementById("theme-toggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = root.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-bs-theme", next);
      try { localStorage.setItem("civora-theme", next); } catch (e) { /* not saved */ }
    });
  }

  /* 3D tilt: cards lean towards the pointer. */
  if (!calm && window.matchMedia("(pointer: fine)").matches) {
    document.querySelectorAll("[data-tilt]").forEach(function (card) {
      card.addEventListener("pointermove", function (event) {
        var box = card.getBoundingClientRect();
        var x = (event.clientX - box.left) / box.width - 0.5;
        var y = (event.clientY - box.top) / box.height - 0.5;
        card.style.transform = "perspective(900px) rotateX(" + (-y * 7) + "deg) rotateY(" + (x * 9) + "deg)";
      });
      card.addEventListener("pointerleave", function () { card.style.transform = ""; });
    });
  }

  /* Characters follow the pointer and close their eyes while a password is typed. */
  var cast = document.querySelector(".cast");
  if (cast) {
    if (!calm) {
      document.addEventListener("pointermove", function (event) {
        cast.querySelectorAll(".eye").forEach(function (eye) {
          var box = eye.getBoundingClientRect();
          var angle = Math.atan2(event.clientY - box.top, event.clientX - box.left);
          var pupil = eye.firstElementChild;
          pupil.style.transform = "translate(" + Math.cos(angle) * 3 + "px," + Math.sin(angle) * 3 + "px)";
        });
      });
    }
    document.querySelectorAll("input[type=password]").forEach(function (input) {
      input.addEventListener("focus", function () { cast.classList.add("shy"); });
      input.addEventListener("blur", function () { cast.classList.remove("shy"); });
    });
  }

  document.querySelectorAll("[data-show-password]").forEach(function (button) {
    button.addEventListener("click", function () {
      var input = document.getElementById(button.getAttribute("data-show-password"));
      var hidden = input.type === "password";
      input.type = hidden ? "text" : "password";
      button.textContent = hidden ? "Hide" : "Show";
      button.setAttribute("aria-pressed", String(hidden));
    });
  });

  var meter = document.getElementById("strength");
  if (meter) {
    document.getElementById("password").addEventListener("input", function (event) {
      var value = event.target.value;
      var score = [value.length >= 8, /[A-Za-z]/.test(value) && /\d/.test(value),
                   value.length >= 12, /[^A-Za-z0-9]/.test(value)].filter(Boolean).length;
      meter.value = score;
      document.getElementById("strength-text").textContent =
        value ? ["Too weak", "Weak", "Fair", "Good", "Strong"][score] : "";
    });
  }

  /* The Other category asks the user to name the problem type. */
  document.querySelectorAll("[data-other-select]").forEach(function (select) {
    var wrap = document.getElementById(select.getAttribute("data-other-select"));
    var sync = function () { wrap.hidden = select.value !== "Other"; };
    select.addEventListener("change", sync);
    sync();
  });

  document.querySelectorAll("[data-count]").forEach(function (field) {
    var output = document.getElementById(field.getAttribute("data-count"));
    var update = function () { output.textContent = field.value.length + " / " + field.maxLength; };
    field.addEventListener("input", update);
    update();
  });
})();
