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

  // Move focus to a form's error summary so screen readers announce it.
  const errorSummary = document.getElementById("error-summary");
  if (errorSummary) errorSummary.focus();

  // "Show password" toggles: <button data-toggle-password="input-id" aria-pressed="false" hidden>.
  // Hidden without JavaScript; the label stays the same and aria-pressed
  // tells screen readers whether the password is currently shown.
  document.querySelectorAll("[data-toggle-password]").forEach((button) => {
    const input = document.getElementById(button.dataset.togglePassword);
    if (!input) return;
    button.hidden = false;
    button.addEventListener("click", () => {
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      button.setAttribute("aria-pressed", String(show));
    });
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
