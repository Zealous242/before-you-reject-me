// General page behaviour. Kept deliberately small.
// Chat (chat.js) and voice (voice.js) are added in Stages 4 and 5.

document.addEventListener("DOMContentLoaded", () => {
  // When the skip link is used, move focus into <main> so screen readers
  // and keyboard users continue from the right place.
  const skip = document.querySelector(".skip-link");
  const main = document.getElementById("main-content");
  if (skip && main) {
    skip.addEventListener("click", () => main.focus());
  }

  initDisplayOptions();
  initThemeToggle();
  initAvatarEditor();
  initExploreCards();
  initChecklist();
  initFinalReflection();
  initReflection();

  // The account menu toggle is a link styled as a button (so it still works
  // without JavaScript). Buttons open with Space as well as Enter, so make
  // Space work here too.
  document.querySelectorAll('a[role="button"][data-bs-toggle="dropdown"]').forEach((toggle) => {
    toggle.addEventListener("keydown", (event) => {
      if (event.key === " ") {
        event.preventDefault();
        toggle.click();
      }
    });
  });

  // Move focus to a form's error summary so screen readers announce it.
  const errorSummary = document.getElementById("error-summary");
  if (errorSummary) errorSummary.focus();

  // Show/hide password eye buttons inside password fields:
  // <button data-toggle-password="input-id" aria-pressed="false" aria-label="Show password" hidden>.
  // Hidden without JavaScript. The accessible name stays "Show password" and
  // aria-pressed tells screen readers whether the password is shown; the CSS
  // swaps the eye / eye-slash icon from aria-pressed.
  document.querySelectorAll("[data-toggle-password]").forEach((button) => {
    const input = document.getElementById(button.dataset.togglePassword);
    if (!input) return;
    const setShown = (shown) => {
      input.type = shown ? "text" : "password";
      button.setAttribute("aria-pressed", String(shown));
      button.title = shown ? "Hide password" : "Show password";
    };
    button.hidden = false;
    button.addEventListener("click", () => setShown(input.type === "password"));
    // Always submit as a password field, so browsers don't treat it as plain text
    input.form?.addEventListener("submit", () => setShown(false));
  });

  // "Copy link" buttons: <button data-copy-target="input-id">.
  // The result is announced through the nearby role="status" element.
  document.querySelectorAll("[data-copy-target]").forEach((button) => {
    button.addEventListener("click", async () => {
      const input = document.getElementById(button.dataset.copyTarget);
      const status = button.closest("main").querySelector(".copy-status");
      // Some browsers leave the clipboard promise pending (e.g. waiting on a
      // permission), so give up after 1.5s and fall back to selecting the text.
      const timeout = new Promise((_, reject) => setTimeout(() => reject(new Error("timeout")), 1500));
      try {
        if (!navigator.clipboard) throw new Error("unsupported");
        await Promise.race([navigator.clipboard.writeText(input.value), timeout]);
        if (status) status.textContent = "Link copied to your clipboard.";
      } catch {
        input.select();
        if (status) status.textContent = "Couldn't copy automatically. The link is selected, so press Control and C to copy it.";
      }
    });
  });
});

// Display options: text size and colours, saved in this browser only.
// base.html applies the saved choice before the page is drawn; this wires up
// the "Display" button and panel so visitors can change it.
function initDisplayOptions() {
  const toggle = document.querySelector("[data-display-toggle]");
  const panel = document.getElementById("display-panel");
  if (!toggle || !panel) return;

  const KEY = "byrm-display";
  const root = document.documentElement;
  const status = panel.querySelector("[data-display-status]");
  const LABELS = {
    size: { standard: "Standard text size", large: "Large text", largest: "Largest text" },
    contrast: { standard: "Standard colours", high: "High contrast colours" },
  };

  const load = () => {
    try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch { return {}; }
  };
  const save = (prefs) => {
    try { localStorage.setItem(KEY, JSON.stringify(prefs)); } catch { /* storage blocked: still applies to this page */ }
  };
  const apply = (prefs) => {
    root.classList.toggle("text-large", prefs.size === "large");
    root.classList.toggle("text-largest", prefs.size === "largest");
    root.classList.toggle("high-contrast", prefs.contrast === "high");
  };

  let prefs = load();
  panel.querySelectorAll("[data-display-option]").forEach((input) => {
    const current = prefs[input.dataset.displayOption] || "standard";
    input.checked = input.value === current;
    input.addEventListener("change", () => {
      prefs = { ...prefs, [input.dataset.displayOption]: input.value };
      apply(prefs);
      save(prefs);
      status.textContent = LABELS[input.dataset.displayOption][input.value] + " on.";
    });
  });

  // Light/dark keyboard shortcut (T) on or off. Single-key shortcuts must be
  // possible to turn off (WCAG 2.1.4), e.g. for speech recognition users.
  const shortcutBox = panel.querySelector("[data-display-shortcut]");
  if (shortcutBox) {
    shortcutBox.checked = prefs.shortcut !== "off";
    shortcutBox.addEventListener("change", () => {
      prefs = { ...prefs, shortcut: shortcutBox.checked ? "on" : "off" };
      root.classList.toggle("shortcut-off", !shortcutBox.checked);
      save(prefs);
      document.dispatchEvent(new Event("byrm:shortcut-changed"));
      status.textContent = shortcutBox.checked ? "T shortcut on." : "T shortcut off.";
    });
  }

  // The panel is a native <dialog>: showModal() keeps focus inside and makes
  // the page behind inert; Escape closes it without any extra code.
  if (typeof panel.showModal !== "function") return; // very old browsers: button stays hidden

  toggle.hidden = false;
  toggle.addEventListener("click", () => {
    panel.showModal();
    panel.querySelector("[data-display-option]:checked")?.focus();
  });
  panel.querySelectorAll("[data-display-close]").forEach((button) => {
    button.addEventListener("click", () => panel.close());
  });
  // Clicking the dimmed backdrop (outside the box) closes it.
  panel.addEventListener("click", (event) => {
    if (event.target === panel) panel.close();
  });
  // However it closes, put focus back on the Display button.
  panel.addEventListener("close", () => toggle.focus());
}

// Light/dark mode: the fixed button (bottom left) or the T key. The choice
// is saved in this browser only; until the visitor chooses, the page follows
// their system setting. base.html applies the theme before the page is drawn.
// The T shortcut can be switched off in Display options (WCAG 2.1.4), which
// adds the "shortcut-off" class to <html>.
function initThemeToggle() {
  const button = document.querySelector("[data-theme-toggle]");
  if (!button) return;
  const root = document.documentElement;
  const status = document.querySelector("[data-theme-status]");
  const tip = button.querySelector("[data-theme-tip]");
  const KEY = "byrm-theme";
  const systemDark = window.matchMedia("(prefers-color-scheme: dark)");

  const isDark = () => root.classList.contains("theme-dark");
  const saved = () => { try { return localStorage.getItem(KEY); } catch { return null; } };

  const shortcutOn = () => !root.classList.contains("shortcut-off");

  function render() {
    const dark = isDark();
    button.setAttribute("aria-pressed", String(dark));
    // Only advertise the shortcut while it works
    if (shortcutOn()) button.setAttribute("aria-keyshortcuts", "T");
    else button.removeAttribute("aria-keyshortcuts");
    tip.textContent = (dark ? "Switch to light mode" : "Switch to dark mode") + (shortcutOn() ? " (press T)" : "");
  }

  // True when the key press is meant as typing, so T must not switch themes.
  // Radio buttons and checkboxes aren't typing, so T still works there.
  function isTyping(el) {
    if (!el || el.isContentEditable) return Boolean(el);
    if (el.tagName === "TEXTAREA" || el.tagName === "SELECT") return true;
    if (el.tagName !== "INPUT") return false;
    return !["checkbox", "radio", "button", "submit", "reset", "range", "color", "file", "image"].includes(el.type);
  }

  function setTheme(dark, { save = true, announce = true } = {}) {
    root.classList.toggle("theme-dark", dark);
    if (dark) root.setAttribute("data-bs-theme", "dark");
    else root.removeAttribute("data-bs-theme");
    if (save) { try { localStorage.setItem(KEY, dark ? "dark" : "light"); } catch { /* still applies to this page */ } }
    render();
    if (announce && status) {
      status.textContent = "";
      window.setTimeout(() => { status.textContent = dark ? "Dark mode on." : "Light mode on."; }, 50);
    }
  }

  button.hidden = false;
  render();
  button.addEventListener("click", () => setTheme(!isDark()));

  document.addEventListener("keydown", (event) => {
    // T (or Shift+T) on its own: not with Ctrl/Alt/Cmd (browser and system
    // shortcuts), not a held-down repeat, and never while typing.
    if ((event.key === "t" || event.key === "T") && shortcutOn() && !event.ctrlKey && !event.altKey && !event.metaKey
        && !event.repeat && !event.isComposing && !isTyping(event.target)) {
      event.preventDefault();
      setTheme(!isDark());
    }
    // Escape hides the button's label without moving focus (WCAG 1.4.13)
    if (event.key === "Escape") button.classList.add("tip-dismissed");
  });
  button.addEventListener("mouseleave", () => button.classList.remove("tip-dismissed"));
  button.addEventListener("blur", () => button.classList.remove("tip-dismissed"));

  // Display options turns the shortcut on or off
  document.addEventListener("byrm:shortcut-changed", render);

  // Follow system changes until the visitor makes their own choice.
  systemDark.addEventListener?.("change", (event) => {
    if (!saved()) setTheme(event.matches, { save: false, announce: false });
  });
}

// Profile picture editor (Account settings): a live preview of the chosen
// picture and colour before saving. Without JavaScript the form still works;
// the preview just updates after saving.
function initAvatarEditor() {
  const editor = document.querySelector("[data-avatar-editor]");
  if (!editor) return;
  const preview = editor.querySelector("[data-avatar-preview]");
  const custom = editor.querySelector("[data-avatar-custom]");
  const customRadio = editor.querySelector('[data-avatar-colour][value="custom"]');

  // Same rule as the server (accounts/models.py): white or near-black text,
  // whichever contrasts more with the background.
  const luminance = (hex) => {
    const [r, g, b] = [1, 3, 5].map((i) => {
      const c = parseInt(hex.slice(i, i + 2), 16) / 255;
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const contrast = (a, b) => {
    const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
    return (hi + 0.05) / (lo + 0.05);
  };
  const textFor = (bg) => (contrast(bg, "#ffffff") >= contrast(bg, "#0b1626") ? "#ffffff" : "#0b1626");

  function chosenColour() {
    const radio = editor.querySelector("[data-avatar-colour]:checked");
    if (!radio) return null;
    const value = radio.value === "custom" ? custom.value : radio.value;
    return /^#[0-9a-f]{6}$/i.test(value) ? value.toLowerCase() : null;
  }

  function paintColour() {
    const bg = chosenColour();
    if (!bg) return;
    editor.querySelectorAll(".avatar").forEach((avatar) => {
      avatar.style.setProperty("--avatar-bg", bg);
      avatar.style.setProperty("--avatar-fg", textFor(bg));
    });
  }

  function paintPicture() {
    const radio = editor.querySelector("[data-avatar-choice]:checked");
    if (!radio) return;
    const option = editor.querySelector(`label[for="${radio.id}"] .avatar`);
    if (option) preview.replaceChildren(option.cloneNode(true));
    preview.querySelector(".avatar").classList.replace("avatar--md", "avatar--xl");
  }

  editor.querySelectorAll("[data-avatar-choice]").forEach((r) => r.addEventListener("change", paintPicture));
  editor.querySelectorAll("[data-avatar-colour]").forEach((r) => r.addEventListener("change", paintColour));
  // Picking a custom colour selects "Custom colour" for you
  custom?.addEventListener("input", () => {
    if (customRadio) customRadio.checked = true;
    paintColour();
  });
  paintPicture();
  paintColour();
}

// Expandable cards with an "explored" count, used on the Common questions
// page (question cards) and the Next steps page (action cards).
// Bootstrap collapse does the opening, closing and aria-expanded. This adds:
// - an "Opened"/"Explored" badge on each card and the count in the meter,
//   remembered in sessionStorage for this visit (nothing is sent to the server);
// - a close button inside the card ([data-close-answer]) that returns focus
//   to the card's toggle;
// - opening a card from a link such as /concerns/#question-health-and-safety.
//
// Markup: a meter <div data-explore-meter data-total data-explore-key
// data-explore-label> and cards <article data-explore-item="slug"> holding
// a .collapse panel and a [data-opened-badge].
function initExploreCards() {
  const cards = document.querySelectorAll("[data-explore-item]");
  if (!cards.length || !window.bootstrap) return;

  const meter = document.querySelector("[data-explore-meter]");
  const KEY = meter?.dataset.exploreKey || "byrm-explored";
  const label = meter?.dataset.exploreLabel || "Explored";
  const total = meter ? Number(meter.dataset.total) : cards.length;
  let opened;
  try {
    opened = new Set(JSON.parse(sessionStorage.getItem(KEY) || "[]"));
  } catch {
    opened = new Set();
  }
  // Cards the server already marked (e.g. answer pages visited this session)
  cards.forEach((card) => {
    if (card.classList.contains("is-opened")) opened.add(card.dataset.exploreItem);
  });

  function showCount(announce) {
    const count = [...cards].filter((card) => opened.has(card.dataset.exploreItem)).length;
    if (!meter) return;
    meter.querySelector("[data-explore-count]").textContent = count;
    const fill = meter.querySelector("[data-explore-fill]");
    if (fill) fill.style.width = `${Math.round((count / total) * 100)}%`;
    if (announce) {
      meter.querySelector("[data-explore-status]").textContent = `${label}: ${count} of ${total}.`;
    }
  }

  cards.forEach((card) => {
    const slug = card.dataset.exploreItem;
    const panel = card.querySelector(".collapse");
    const toggle = card.querySelector("[data-bs-toggle='collapse']");
    const badge = card.querySelector("[data-opened-badge]");
    if (opened.has(slug)) {
      card.classList.add("is-opened");
      badge.hidden = false;
    }

    panel.addEventListener("show.bs.collapse", () => {
      card.classList.add("is-open");
      const isNew = !opened.has(slug);
      opened.add(slug);
      try { sessionStorage.setItem(KEY, JSON.stringify([...opened])); } catch { /* private mode */ }
      card.classList.add("is-opened");
      badge.hidden = false;
      showCount(isNew);
    });
    panel.addEventListener("hide.bs.collapse", () => card.classList.remove("is-open"));

    card.querySelector("[data-close-answer]")?.addEventListener("click", () => {
      bootstrap.Collapse.getOrCreateInstance(panel, { toggle: false }).hide();
      toggle.focus();
    });
  });

  showCount(false);

  // A link to #<card id> opens that card
  function openFromHash() {
    const target = location.hash ? document.getElementById(decodeURIComponent(location.hash.slice(1))) : null;
    if (target && target.matches("[data-explore-item]")) {
      bootstrap.Collapse.getOrCreateInstance(target.querySelector(".collapse"), { toggle: false }).show();
    }
  }
  openFromHash();
  window.addEventListener("hashchange", openFromHash);
}

// Fair recruitment page: the optional reflection exercise.
// Bootstrap collapse opens and closes each card (and sets aria-expanded).
// This adds:
// - "explored": a card counts once it has been opened. The count says only
//   that a question was opened, never that it was understood or agreed with;
// - feedback for the chosen answer, copied into a polite live region so
//   screen readers read it;
// - remembering opened cards and choices in this browser tab only
//   (sessionStorage). Nothing is sent to the server.
function initReflection() {
  const cards = document.querySelectorAll("[data-reflect]");
  if (!cards.length || !window.bootstrap) return;

  const KEY = "byrm-reflection";
  let saved;
  try {
    saved = JSON.parse(sessionStorage.getItem(KEY) || "{}");
  } catch {
    saved = {};
  }
  const explored = new Set(saved.explored || []);
  const answers = saved.answers || {};
  const save = () => {
    try {
      sessionStorage.setItem(KEY, JSON.stringify({ explored: [...explored], answers }));
    } catch { /* private browsing: just don't remember */ }
  };

  const progress = document.querySelector("[data-reflect-progress]");
  const total = progress ? Number(progress.dataset.total) : cards.length;

  function showProgress(announce) {
    if (!progress) return;
    const count = [...cards].filter((card) => explored.has(card.dataset.reflect)).length;
    progress.querySelector("[data-reflect-count]").textContent = count;
    progress.querySelectorAll("[data-reflect-step]").forEach((step) => {
      const done = explored.has(step.dataset.reflectStep);
      step.classList.toggle("is-explored", done);
      step.querySelector("[data-reflect-state]").textContent = done ? "Explored" : "Not explored yet";
    });
    if (announce) {
      progress.querySelector("[data-reflect-status]").textContent = `Reflection progress: ${count} of ${total} questions explored.`;
    }
  }

  cards.forEach((card) => {
    const slug = card.dataset.reflect;
    const panel = card.querySelector(".collapse");
    const badge = card.querySelector("[data-reflect-badge]");
    const feedback = card.querySelector("[data-reflect-feedback]");
    const clear = card.querySelector("[data-reflect-clear]");
    const radios = card.querySelectorAll("input[type=radio]");

    function markExplored() {
      badge.hidden = false;
      card.classList.add("is-explored");
    }

    // Show the feedback for a choice (or clear it when value is empty)
    function showFeedback(value) {
      feedback.replaceChildren();
      clear.hidden = !value;
      if (!value) return;
      const source = card.querySelector(`[data-feedback="${value}"]`);
      if (!source) return;
      const title = document.createElement("p");
      title.className = "reflect-feedback__title";
      title.textContent = "Something to consider";
      const text = document.createElement("p");
      text.className = "mb-0";
      text.textContent = source.textContent;
      feedback.append(title, text);
    }

    if (explored.has(slug)) markExplored();
    if (answers[slug]) {
      const radio = card.querySelector(`input[value="${answers[slug]}"]`);
      if (radio) {
        radio.checked = true;
        showFeedback(answers[slug]);
      }
    }

    panel.addEventListener("show.bs.collapse", () => {
      card.classList.add("is-open");
      const isNew = !explored.has(slug);
      explored.add(slug);
      save();
      markExplored();
      showProgress(isNew);
    });
    panel.addEventListener("hide.bs.collapse", () => card.classList.remove("is-open"));

    radios.forEach((radio) => {
      radio.addEventListener("change", () => {
        answers[slug] = radio.value;
        save();
        showFeedback(radio.value);
      });
    });

    clear.addEventListener("click", () => {
      radios.forEach((radio) => { radio.checked = false; });
      delete answers[slug];
      save();
      showFeedback("");
      radios[0].focus();
    });
  });

  showProgress(false);
}

// Next steps page: the inclusive recruitment checklist.
// Plain checkboxes (so ticking works by keyboard and screen reader as
// normal). This adds the "Items ticked: N of 8" count, announced politely,
// a "Clear all ticks" button, and remembers ticks in this browser tab only
// (sessionStorage). Nothing is sent to the server.
function initChecklist() {
  const root = document.querySelector("[data-checklist]");
  if (!root) return;

  const KEY = root.dataset.checklistKey || "byrm-checklist";
  const boxes = [...root.querySelectorAll("input[type=checkbox]")];
  const countEl = root.querySelector("[data-checklist-count]");
  const status = root.querySelector("[data-checklist-status]");
  const clear = root.querySelector("[data-checklist-clear]");

  let saved = [];
  try {
    saved = JSON.parse(sessionStorage.getItem(KEY) || "[]");
  } catch { /* ignore */ }
  boxes.forEach((box) => { box.checked = saved.includes(box.value); });

  function update(announce) {
    const ticked = boxes.filter((box) => box.checked);
    countEl.textContent = ticked.length;
    clear.hidden = ticked.length === 0;
    boxes.forEach((box) => box.closest("li").classList.toggle("is-ticked", box.checked));
    try { sessionStorage.setItem(KEY, JSON.stringify(ticked.map((box) => box.value))); } catch { /* private mode */ }
    if (announce) status.textContent = `Items ticked: ${ticked.length} of ${boxes.length}.`;
  }

  boxes.forEach((box) => box.addEventListener("change", () => update(true)));
  clear.addEventListener("click", () => {
    boxes.forEach((box) => { box.checked = false; });
    update(true);
    boxes[0].focus();
  });
  update(false);
}

// Final reflection page: optional text boxes and the personal action plan.
// - Keeps what's typed in this browser tab only (sessionStorage), so it
//   survives moving around the page or reloading, and is cleared when the
//   tab closes or with "Clear what I've written". Nothing is sent anywhere.
// - "Print or save as PDF" prints just the reflections and action plan
//   (a plain copy is built in #print-plan and the print styles show only it).
// - "Download as a text file" saves the same text with no server involved.
function initFinalReflection() {
  const root = document.querySelector("[data-final-reflection]");
  if (!root) return;

  const KEY = root.dataset.storageKey || "byrm-final-reflection";
  const fields = [...root.querySelectorAll("[data-final-field]")];
  const status = root.querySelector("[data-final-status]");
  const printArea = document.getElementById("print-plan");
  const announce = (text) => {
    status.textContent = "";
    window.setTimeout(() => { status.textContent = text; }, 50);
  };

  let saved = {};
  try {
    saved = JSON.parse(sessionStorage.getItem(KEY) || "{}");
  } catch { /* ignore */ }
  fields.forEach((field) => {
    if (saved[field.dataset.finalField]) field.value = saved[field.dataset.finalField];
  });

  function save() {
    const values = {};
    fields.forEach((field) => {
      if (field.value.trim()) values[field.dataset.finalField] = field.value;
    });
    try { sessionStorage.setItem(KEY, JSON.stringify(values)); } catch { /* private mode */ }
  }
  fields.forEach((field) => field.addEventListener("input", save));

  // The reflections and plan as plain sections: [{ heading, entries: [[label, text]] }]
  function collect() {
    const entries = (selector) => fields
      .filter((field) => field.matches(selector))
      .map((field) => [field.dataset.finalLabel, field.value.trim()]);
    return [
      { heading: "My reflections", entries: entries(":not([data-plan-field])") },
      { heading: "My action plan", entries: entries("[data-plan-field]") },
    ];
  }
  const hasText = () => fields.some((field) => field.value.trim());
  const today = () => new Date().toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

  root.querySelector("[data-plan-tools]").hidden = false;

  root.querySelector("[data-plan-print]").addEventListener("click", () => {
    printArea.replaceChildren();
    const title = document.createElement("h1");
    title.textContent = "My inclusive recruitment action plan";
    const date = document.createElement("p");
    date.textContent = `Before You Reject Me · ${today()}`;
    printArea.append(title, date);
    for (const section of collect()) {
      const h = document.createElement("h2");
      h.textContent = section.heading;
      printArea.append(h);
      for (const [label, text] of section.entries) {
        const h3 = document.createElement("h3");
        h3.textContent = label;
        const p = document.createElement("p");
        p.textContent = text || "(Not filled in)";
        printArea.append(h3, p);
      }
    }
    // Printed on its own: the print styles hide every other part of the page
    document.body.append(printArea);
    document.body.classList.add("is-printing-plan");
    window.print();
  });
  window.addEventListener("afterprint", () => document.body.classList.remove("is-printing-plan"));

  root.querySelector("[data-plan-download]").addEventListener("click", () => {
    if (!hasText()) {
      announce("There's nothing to download yet. Write something in any of the boxes first.");
      return;
    }
    const lines = ["My inclusive recruitment action plan", `Before You Reject Me, ${today()}`, ""];
    for (const section of collect()) {
      lines.push(section.heading.toUpperCase(), "");
      for (const [label, text] of section.entries) {
        lines.push(label, text || "(Not filled in)", "");
      }
    }
    const blob = new Blob([lines.join("\r\n")], { type: "text/plain;charset=utf-8" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "my-action-plan.txt";
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    announce("Your action plan has been downloaded as my-action-plan.txt.");
  });

  root.querySelector("[data-final-clear]").addEventListener("click", () => {
    if (!hasText()) {
      announce("There's nothing to clear.");
      return;
    }
    if (!window.confirm("Clear everything you've written on this page? This can't be undone.")) return;
    fields.forEach((field) => { field.value = ""; });
    try { sessionStorage.removeItem(KEY); } catch { /* ignore */ }
    announce("Everything you wrote has been cleared.");
    fields[0].focus();
  });
}
