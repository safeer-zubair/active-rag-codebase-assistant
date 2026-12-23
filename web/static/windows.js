/* Windows, menus and dialogs. Nothing here knows about the assistant. */

const byId = (id) => document.getElementById(id);
let topLayer = 1;

// ---------- Windows ----------

function focusWindow(win) {
  document.querySelectorAll(".window").forEach((other) =>
    other.classList.toggle("active", other === win));
  win.style.zIndex = ++topLayer;
}

function openWindow(id) {
  const win = byId(id);
  win.hidden = false;
  win.classList.remove("shaded");
  focusWindow(win);
}

function closeWindow(win) {
  win.hidden = true;

  // The next window down becomes the active one.
  const open = [...document.querySelectorAll(".window:not([hidden])")];
  open.sort((a, b) => b.style.zIndex - a.style.zIndex);
  if (open.length) focusWindow(open[0]);
}

function tidyUpWindows() {
  document.querySelectorAll(".window").forEach((win) => {
    win.classList.remove("shaded");
    ["left", "top", "width", "height"].forEach((side) =>
      win.style.removeProperty(side));
  });
}

// Drag a window by its title bar.
document.querySelectorAll(".window").forEach((win) => {
  const bar = win.querySelector(".title-bar");

  win.addEventListener("pointerdown", () => focusWindow(win));

  bar.addEventListener("dblclick", (event) => {
    if (!event.target.closest("button")) win.classList.toggle("shaded");
  });

  bar.addEventListener("pointerdown", (event) => {
    if (event.target.closest("button")) return;

    const startX = event.clientX - win.offsetLeft;
    const startY = event.clientY - win.offsetTop;
    bar.setPointerCapture(event.pointerId);

    bar.onpointermove = (move) => {
      // Keep part of the title bar on the screen, so it can be dragged back.
      const x = Math.min(Math.max(move.clientX - startX, 80 - win.offsetWidth), innerWidth - 80);
      const y = Math.min(Math.max(move.clientY - startY, 0), innerHeight - 60);
      win.style.left = `${x}px`;
      win.style.top = `${y}px`;
    };
    bar.onpointerup = bar.onpointercancel = () => { bar.onpointermove = null; };
  });
});

// ---------- Menus ----------

const menus = [...document.querySelectorAll(".menu")];

function closeMenus() {
  menus.forEach((menu) => { menu.open = false; });
}

document.addEventListener("click", (event) => {
  if (!event.target.closest(".menu summary")) closeMenus();
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeMenus();
});

// With one menu open, pointing at another opens that one instead.
menus.forEach((menu) => menu.addEventListener("pointerenter", () => {
  if (menus.some((other) => other.open && other !== menu)) {
    closeMenus();
    menu.open = true;
  }
}));

// ---------- Alert box ----------

function showAlert({ title, text, details = "", ok = "OK", onOk = null }) {
  byId("alert-title").textContent = title;
  byId("alert-text").textContent = text;
  byId("alert-details").hidden = !details;
  byId("alert-details").open = false;
  byId("alert-details").querySelector("pre").textContent = details;
  byId("alert-ok").textContent = ok;
  byId("alert-ok").onclick = onOk;
  byId("alert-cancel").hidden = !onOk;
  byId("alert").showModal();
  byId("alert-ok").focus();
}

// ---------- Clock ----------

function showTime() {
  byId("clock").textContent = new Date().toLocaleTimeString([], {
    hour: "numeric", minute: "2-digit",
  });
}

showTime();
setInterval(showTime, 5000);
