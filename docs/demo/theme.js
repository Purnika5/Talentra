"use strict";
/* Dark or light. Loaded before the page is drawn, so that it does not flash. The choice stays in this browser. */
const theme = {
  get dark() { return document.documentElement.dataset.theme === "dark"; },
  set(dark) { document.documentElement.dataset.theme = dark ? "dark" : "light"; try { localStorage.setItem("talentra-theme", dark ? "dark" : "light"); } catch { /* storage is off */ } }
};
try { if (localStorage.getItem("talentra-theme") === "dark") document.documentElement.dataset.theme = "dark"; } catch { /* storage is off */ }
