/* Apply the saved or system colour theme before the page is painted. */
(function () {
  var theme = null;
  try { theme = localStorage.getItem("civora-theme"); } catch (e) { theme = null; }
  if (theme !== "light" && theme !== "dark") {
    theme = window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  document.documentElement.setAttribute("data-bs-theme", theme);
})();
