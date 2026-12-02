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
