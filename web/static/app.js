/* The assistant: asks the server, and shows what comes back. */

const HISTORY_LIMIT = 12;

let status = null;                 // what GET /api/status returned
let working = false;               // a question or an indexing run is going on
let shown = null;                  // the history entry on the screen
let history = load("history", []); // newest first

// ---------- Small helpers ----------

function load(key, fallback) {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? fallback;
  } catch {
    return fallback;
  }
}

function save(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Storage is full or switched off. The page still works without it.
  }
}

// make("p", { className: "x" }, "text", anotherElement)
function make(tag, properties = {}, ...children) {
  const element = Object.assign(document.createElement(tag), properties);
  element.append(...children);
  return element;
}

function plural(count, word, ending = "s") {
  return `${count.toLocaleString()} ${word}${count === 1 ? "" : ending}`;
}

// Sends a request and calls onProgress for every step the server reports.
// Returns the "done" event, or throws the "error" event.
async function send(address, data, onProgress) {
  const problem = {
    title: "The server did not answer",
    advice: "Check that web/server.py is still running, then try again.",
  };
  let text = "";

  try {
    const response = await fetch(address, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();

    while (response.ok) {
      const { value, done } = await reader.read();
      if (done) break;

      const lines = (text + value).split("\n");
      text = lines.pop(); // the last line may not be complete yet

      for (const event of lines.map((line) => JSON.parse(line))) {
        if (event.event === "done") return event;
        if (event.event === "error") throw event;
        onProgress(event);
      }
    }
  } catch (error) {
    throw error.event ? error : problem;
  }
  throw problem;
}

// ---------- Status ----------

async function refreshStatus() {
  try {
    status = await (await fetch("/api/status")).json();
  } catch {
    byId("repo-info").textContent = "The server is not running";
    return;
  }

  const { repo, model, repos } = status;

  byId("repo-info").textContent = repo
    ? `${repo.name}  ·  ${plural(repo.chunks, "chunk")}  ·  commit ${repo.commit}  ·  ${model}`
    : "No repository is open";
  byId("disk-name").textContent = repo ? repo.name.split("/")[1] : "Open Repository";
  byId("about-model").textContent = `Model: ${model}`;

  byId("saved-repositories").hidden = !repos.length;
  byId("repository-list").replaceChildren(...repos.map((name) =>
    make("button", { type: "button", onclick: () => openRepository(name) },
      make("span", {}, name),
      make("span", {}, repo?.name === name ? "open now" : ""))));

  setWorking(false);
}

function setWorking(value) {
  working = value;
  byId("ask-button").disabled = working || !status?.repo;
  document.querySelectorAll("#repository button, #repository input").forEach((control) => {
    control.disabled = working;
  });
}

// ---------- Asking ----------

async function ask(question) {
  if (working || !status?.repo) return;

  setWorking(true);
  shown = null;
  openWindow("ask");
  byId("question").value = question;

  const log = make("ul", { className: "log" });
  byId("answer").replaceChildren(
    make("h2", {}, "Looking through the code"),
    make("div", { className: "bar waiting" }, make("i")),
    log);

  try {
    const { repo, result } = await send("/api/ask", {
      question,
      top_k: Number(byId("top-k").value),
      max_retries: Number(byId("retries").value),
    }, (event) => {
      // Repeated "Gemini is busy" messages replace each other.
      if (event.busy && log.lastChild?.busy) log.lastChild.remove();
      log.append(make("li", { busy: event.busy }, event.text));
      log.lastChild.scrollIntoView({ block: "nearest" });
    });

    history = [{ repo, ...result }, ...history].slice(0, HISTORY_LIMIT);
    save("history", history);
    show(history[0]);
  } catch (error) {
    showStart();
    showAlert({
      title: error.title, text: error.advice, details: error.details,
      ok: "Ask Again", onOk: () => ask(question),
    });
  } finally {
    setWorking(false);
    showHistory();
  }
}

// ---------- The answer window ----------

function showStart() {
  shown = null;
  document.body.classList.remove("has-result");
  byId("menu-save").disabled = true;
  closeWindow(byId("evidence"));
  showEvidence(null);

  byId("answer").replaceChildren(
    make("h2", {}, "Not sure where to start?"),
    make("div", { className: "examples" }, ...(status?.examples ?? []).map((example) =>
      make("button", { onclick: () => ask(example) }, example))));
  openWindow("ask");
}

function show(entry) {
  shown = entry;
  document.body.classList.add("has-result");
  byId("question").value = entry.question;
  byId("menu-save").disabled = !entry.answered;

  const cited = entry.sources.filter((source) => source.cited).length;
  const about = [
    entry.repo,
    plural(entry.steps.length, "search", "es"),
    entry.answered ? plural(cited, "cited source") : plural(entry.sources.length, "chunk") + " read",
    `${entry.seconds} seconds`,
  ].join("  ·  ");

  const content = [make("div", { className: "asked" },
    make("h2", {}, entry.question), make("small", {}, about))];

  if (entry.answered) {
    // The server escapes everything in the answer before it adds HTML.
    content.push(
      make("div", { className: "prose", innerHTML: entry.answer_html }),
      make("button", { className: "button", onclick: saveAnswer }, "Save Answer"));
  } else {
    content.push(make("div", { className: "prose" },
      make("h2", {}, "Not enough evidence to answer"),
      make("p", {}, entry.reason),
      make("ul", {}, ...entry.missing.map((item) => make("li", {}, item))),
      make("p", {}, "Try naming a function or class, or allow more searches in Search Settings.")));
  }

  byId("answer").replaceChildren(...content);
  byId("answer").scrollTop = 0;

  showEvidence(entry);
  showHistory();
  openWindow("evidence");
  openWindow("ask");
}

function saveAnswer() {
  const file = new Blob([shown.markdown], { type: "text/markdown" });
  const link = make("a", { href: URL.createObjectURL(file), download: "answer.md" });
  link.click();
  URL.revokeObjectURL(link.href);
}

// ---------- The evidence window ----------

function showEvidence(entry) {
  const nothing = () => make("p", {}, "Ask a question to see the evidence behind the answer.");

  byId("code-title").replaceChildren();
  byId("code").textContent = "";

  if (!entry) {
    ["source-list", "requirements", "steps"].forEach((id) =>
      byId(id).replaceChildren(nothing()));
    return;
  }

  byId("source-list").replaceChildren(...entry.sources.map((source) => {
    const button = make("button", { title: source.location },
      make("span", {}, make("span", { className: "number" }, String(source.number)), source.name),
      make("span", {}, source.cited ? "cited" : "not cited"));
    button.dataset.action = "show-source";
    button.dataset.number = source.number;
    return button;
  }));

  byId("requirements").replaceChildren(...entry.requirements.map((item) =>
    make("div", { className: "entry" },
      make("span", { className: `badge ${item.coverage}` }, item.label),
      make("h3", {}, item.aspect),
      make("p", {}, item.explanation),
      make("small", {}, item.sources.length
        ? `Shown in ${item.sources.join(", ")}` : "No supporting source"))));

  byId("steps").replaceChildren(...entry.steps.map((step, index) =>
    make("div", { className: "entry" },
      make("h3", {}, `Search ${index + 1}`),
      make("p", {}, step.query),
      make("small", {}, `${plural(step.found, "chunk")} found, ${step.total} different ones so far`),
      make("small", {}, step.note))));

  if (entry.sources.length) showSource(entry.sources[0].number);
  showTab("sources");
}

function showSource(number) {
  const source = shown.sources.find((item) => item.number === number);

  byId("code-title").replaceChildren(
    make("b", {}, source.name), make("small", {}, source.location));
  byId("code").textContent = source.code;
  byId("code").scrollTop = 0;

  for (const button of byId("source-list").children) {
    const selected = Number(button.dataset.number) === number;
    button.setAttribute("aria-current", selected);
    if (selected) button.scrollIntoView({ block: "nearest" });
  }
}

function showTab(name) {
  document.querySelectorAll(".tab-page").forEach((page) => {
    page.hidden = page.id !== name;
  });
  document.querySelectorAll(".tabs button").forEach((tab) => {
    tab.setAttribute("aria-pressed", tab.dataset.target === name);
  });
}

// ---------- History ----------

function showHistory() {
  byId("menu-clear").disabled = !history.length;

  if (!history.length) {
    byId("history-list").replaceChildren(make("p", {}, "Nothing asked yet."));
    return;
  }

  byId("history-list").replaceChildren(...history.map((entry) => {
    const button = make("button", { title: entry.question, onclick: () => working || show(entry) },
      make("span", {}, entry.question),
      make("span", {}, entry.answered ? entry.repo : "no answer"));
    button.setAttribute("aria-current", entry === shown);
    return button;
  }));
}

function clearHistory() {
  showAlert({
    title: "Clear the history?",
    text: `This removes ${plural(history.length, "saved answer")}. You cannot undo it.`,
    ok: "Clear",
    onOk: () => {
      history = [];
      save("history", history);
      if (!working) showStart();
      showHistory();
    },
  });
}

// ---------- Opening a repository ----------

async function openRepository(link) {
  if (working) return;
  setWorking(true);

  const progress = byId("repository-progress");
  const bar = progress.querySelector(".bar");
  progress.hidden = false;

  const report = ({ text, done, total }) => {
    progress.querySelector("span").textContent =
      total ? `${text}: ${done} of ${total}` : text;
    bar.classList.toggle("waiting", !total);
    bar.firstElementChild.style.width = total ? `${(done / total) * 100}%` : "";
  };
  report({ text: "Starting" });

  try {
    await send("/api/repository", { link }, report);
    await refreshStatus();
    byId("repository").close();
    byId("link").value = "";
    byId("question").value = "";
    showStart();
  } catch (error) {
    showAlert({ title: error.title, text: error.advice, details: error.details });
  } finally {
    progress.hidden = true;
    setWorking(false);
  }
}

// ---------- Settings ----------

for (const id of ["top-k", "retries"]) {
  const slider = byId(id);
  const update = () => { byId(`${id}-value`).textContent = slider.value; };

  slider.value = load(id, slider.value);
  slider.addEventListener("input", () => { update(); save(id, slider.value); });
  update();
}

// ---------- Clicks and keys ----------

// Every button with a data-action attribute ends up here.
const actions = {
  "open-window": (button) => openWindow(button.dataset.target),
  "close-window": (button) => closeWindow(button.closest(".window")),
  "shade-window": (button) => button.closest(".window").classList.toggle("shaded"),
  "tidy-up": tidyUpWindows,
  "open-dialog": (button) => byId(button.dataset.target).showModal(),
  "close-dialog": (button) => button.closest("dialog").close(),
  "show-tab": (button) => showTab(button.dataset.target),
  "show-source": (button) => {
    openWindow("evidence");
    showTab("sources");
    showSource(Number(button.dataset.number));
  },
  "new-question": () => {
    if (!working) showStart();
    byId("question").value = "";
    byId("question").focus();
  },
  "save-answer": saveAnswer,
  "clear-history": clearHistory,
};

document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-action]");
  if (button) actions[button.dataset.action](button);
});

byId("ask-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const question = byId("question").value.trim();
  if (question) ask(question);
});

byId("question").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    byId("ask-form").requestSubmit();
  }
});

byId("repository-form").addEventListener("submit", (event) => {
  event.preventDefault();
  openRepository(byId("link").value);
});

// Escape must not hide the dialog while a repository is being indexed.
byId("repository").addEventListener("cancel", (event) => {
  if (working) event.preventDefault();
});

// ---------- Start ----------

refreshStatus().then(() => {
  showStart();
  showHistory();
  if (status && !status.repo) byId("repository").showModal();
});
