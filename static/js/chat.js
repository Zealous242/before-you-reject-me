// Chat assistant: the floating dialog and the full "Ask the guide" page.
//
// - The conversation is kept in sessionStorage on the employer's device (it
//   disappears when the tab is closed) and sent with each question. Nothing is
//   stored on the server.
// - Replies are rendered with textContent only, never innerHTML, so AI output
//   can't inject HTML. Web addresses are turned into links safely.
// - Each new reply is announced once through a polite live region.
// - Fires a "chat:reply" event on the chat element so voice.js (Stage 5) can
//   read replies aloud.

(() => {
  "use strict";

  const STORAGE_KEY = "byrm-chat-history";
  const URL_PATTERN = /(https?:\/\/[^\s)]+[^\s).,;:!?'"])/g;

  // --- Storage (fails safely if sessionStorage is blocked) -------------------

  function loadHistory() {
    try {
      const data = JSON.parse(sessionStorage.getItem(STORAGE_KEY) || "[]");
      return Array.isArray(data) ? data.filter((m) => m && (m.role === "user" || m.role === "assistant") && typeof m.content === "string") : [];
    } catch {
      return [];
    }
  }

  function saveHistory(history) {
    try {
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify(history));
    } catch {
      /* storage unavailable: the chat still works for this page */
    }
  }

  // --- Rendering ---------------------------------------------------------------

  // Append text to an element, turning web addresses into links.
  function appendLinkedText(parent, text) {
    let last = 0;
    for (const match of text.matchAll(URL_PATTERN)) {
      if (match.index > last) parent.append(text.slice(last, match.index));
      const a = document.createElement("a");
      a.href = match[0];
      a.textContent = match[0];
      parent.append(a);
      last = match.index + match[0].length;
    }
    if (last < text.length) parent.append(text.slice(last));
  }

  // Plain text -> paragraphs, with lines starting "- " shown as a list.
  function renderBody(container, text) {
    for (const block of text.split(/\n\s*\n/)) {
      const lines = block.split("\n").map((l) => l.trim()).filter(Boolean);
      if (!lines.length) continue;
      if (lines.every((l) => l.startsWith("- "))) {
        const ul = document.createElement("ul");
        for (const line of lines) {
          const li = document.createElement("li");
          appendLinkedText(li, line.slice(2));
          ul.append(li);
        }
        container.append(ul);
      } else {
        const p = document.createElement("p");
        appendLinkedText(p, lines.join(" "));
        container.append(p);
      }
    }
  }

  function createMessage(kind, who, text) {
    const wrapper = document.createElement("div");
    wrapper.className = `chat-msg chat-msg--${kind}`;
    const label = document.createElement("p");
    label.className = "chat-msg__who";
    label.textContent = `${who}:`;
    const body = document.createElement("div");
    body.className = "chat-msg__body";
    renderBody(body, text);
    wrapper.append(label, body);
    return wrapper;
  }

  // --- One chat instance -----------------------------------------------------------

  function initChat(root) {
    const endpoint = root.dataset.endpoint;
    const guideName = root.dataset.guideName || "Guide";
    const greeting = root.dataset.greeting;
    const messagesEl = root.querySelector("[data-chat-messages]");
    const statusEl = root.querySelector("[data-chat-status]");
    const form = root.querySelector("[data-chat-form]");
    const input = root.querySelector("[data-chat-input]");
    const sendBtn = root.querySelector("[data-chat-send]");
    const clearBtn = root.querySelector("[data-chat-clear]");
    const countEl = root.querySelector("[data-chat-count]");
    const suggestions = root.querySelector("[data-chat-suggestions]");
    const maxChars = Number(input.getAttribute("maxlength")) || 500;
    const csrfToken = form.querySelector("[name=csrfmiddlewaretoken]")?.value || "";

    let history = loadHistory();
    let busy = false;

    function announce(text) {
      // Clear first so the same text is announced again if repeated.
      statusEl.textContent = "";
      window.setTimeout(() => { statusEl.textContent = text; }, 50);
    }

    function scrollToEnd() {
      messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function renderAll() {
      messagesEl.replaceChildren(createMessage("assistant", guideName, greeting));
      for (const m of history) {
        messagesEl.append(createMessage(m.role === "user" ? "user" : "assistant", m.role === "user" ? "You" : guideName, m.content));
      }
      suggestions.hidden = history.length > 0;
      scrollToEnd();
    }

    function updateCount() {
      countEl.textContent = `${input.value.length} of ${maxChars} characters`;
    }

    function setBusy(state) {
      busy = state;
      sendBtn.disabled = state;
      sendBtn.textContent = state ? "Sending…" : "Send";
      root.classList.toggle("is-busy", state);
    }

    async function ask(question) {
      question = question.trim();
      if (busy) return;
      if (!question) {
        announce("Please type a question first.");
        input.focus();
        return;
      }

      const previous = history.slice();
      messagesEl.append(createMessage("user", "You", question));
      suggestions.hidden = true;
      input.value = "";
      updateCount();

      const thinking = document.createElement("p");
      thinking.className = "chat-thinking";
      thinking.textContent = `${guideName} is thinking…`;
      messagesEl.append(thinking);
      scrollToEnd();
      setBusy(true);
      announce(`${guideName} is thinking…`);

      try {
        const response = await fetch(endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
          credentials: "same-origin",
          body: JSON.stringify({ message: question, history: previous }),
        });
        const data = await response.json().catch(() => ({}));
        thinking.remove();

        if (!response.ok || !data.reply) {
          throw new Error(data.error || "Sorry, something went wrong. Please try again.");
        }

        history = previous.concat(
          { role: "user", content: question },
          { role: "assistant", content: data.reply },
        );
        saveHistory(history);
        messagesEl.append(createMessage("assistant", guideName, data.reply));
        announce(`${guideName} says: ${data.reply}`);
        root.dispatchEvent(new CustomEvent("chat:reply", { detail: { text: data.reply } }));
      } catch (error) {
        thinking.remove();
        const message = error instanceof TypeError
          ? "Sorry, I couldn't connect. Please check your internet connection and try again."
          : error.message;
        const errorMsg = createMessage("error", "Couldn't get an answer", message);
        messagesEl.append(errorMsg);
        announce(`Couldn't get an answer. ${message}`);
        // Put the question back so it doesn't need retyping.
        input.value = question;
        updateCount();
      } finally {
        setBusy(false);
        scrollToEnd();
      }
    }

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      ask(input.value);
    });

    // Enter sends; Shift+Enter adds a new line. Ignore while composing (IME).
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        ask(input.value);
      }
    });

    input.addEventListener("input", updateCount);

    root.querySelectorAll("[data-chat-suggestion]").forEach((button) => {
      button.addEventListener("click", () => {
        input.focus();
        ask(button.textContent);
      });
    });

    clearBtn.addEventListener("click", () => {
      history = [];
      saveHistory(history);
      renderAll();
      announce("Conversation cleared.");
      input.focus();
    });

    renderAll();
    updateCount();

    // The chat page can be opened with a draft question, /assistant/?q=...
    // (the no-JavaScript fallback of the "Ask about this" buttons).
    const draft = new URLSearchParams(window.location.search).get("q");
    if (draft && !root.closest("dialog")) prefill(input, draft);

    // Small API for voice.js (Stage 5).
    root.chat = { ask, input };
  }

  // Put a draft question in the box (cut to the length limit) and tell the
  // character counter. The visitor decides whether to send it.
  function prefill(input, text) {
    const max = Number(input.getAttribute("maxlength")) || 500;
    input.value = text.trim().slice(0, max);
    input.dispatchEvent(new Event("input"));
    input.setSelectionRange(input.value.length, input.value.length);
  }

  // --- Floating dialog -------------------------------------------------------------

  function initDialog() {
    const dialog = document.getElementById("chat-dialog");
    if (!dialog || typeof dialog.showModal !== "function") return; // links still go to the chat page

    const input = dialog.querySelector("[data-chat-input]");
    let opener = null;

    document.querySelectorAll("[data-open-chat]").forEach((trigger) => {
      trigger.addEventListener("click", (event) => {
        event.preventDefault();
        opener = trigger;
        dialog.showModal();
        // "Ask about this" buttons pass their topic as a draft question. It is
        // only put in the box, never sent, so the visitor can edit it first.
        if (trigger.dataset.chatPrefill) prefill(input, trigger.dataset.chatPrefill);
        input.focus();
        const messages = dialog.querySelector("[data-chat-messages]");
        messages.scrollTop = messages.scrollHeight;
      });
    });

    dialog.querySelector("[data-chat-close]")?.addEventListener("click", () => dialog.close());

    // Clicking the dimmed backdrop (outside the panel) closes the dialog.
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) dialog.close();
    });

    // Return focus to whatever opened the chat.
    dialog.addEventListener("close", () => opener?.focus());
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-chat]").forEach(initChat);
    initDialog();
  });
})();
