(function () {
  var theme = localStorage.getItem("theme") === "light" ? "light" : "dark";
  document.documentElement.dataset.theme = theme;
  var meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute("content", theme === "light" ? "#EAECF0" : "#090B0E");
})();
