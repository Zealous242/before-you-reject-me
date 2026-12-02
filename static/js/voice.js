// Voice for the chat assistant (Stage 5). Entirely optional: the chat works
// fully by typing, and nothing here runs unless the browser supports it.
//
// Speech-to-text: the browser's SpeechRecognition API.
//   - Explains what will happen before the first use (the browser then asks
//     for microphone permission itself).
//   - Listens for one question only (never continuously), shows the words as
//     they are recognised, then sends them like a typed question.
// Text-to-speech: the browser's speechSynthesis API.
//   - Off by default (it would talk over screen readers); the employer turns
//     on "Read answers aloud", or uses Play / Pause / Replay / Stop.
//   - Long answers are read sentence by sentence (Chrome stops long
//     utterances after about 15 seconds).
// The microphone and speech output never run at the same time, so the
// microphone doesn't pick up the guide's own voice.

(() => {
  "use strict";

  const CONSENT_KEY = "byrm-voice-consent";
  const AUTO_KEY = "byrm-voice-autoplay";
  const LANG = "en-GB";

  const getRecognitionClass = () => window.SpeechRecognition || window.webkitSpeechRecognition || null;
  const synth = "speechSynthesis" in window ? window.speechSynthesis : null;

  const RECOGNITION_ERRORS = {
    "not-allowed": "Microphone access was blocked. You can allow it in your browser's site settings, or type your question instead.",
    "service-not-allowed": "Speech recognition isn't allowed in this browser. Please type your question instead.",
    "no-speech": "I didn't hear anything. Choose \"Start speaking\" to try again, or type your question.",
    "audio-capture": "No microphone was found. Check one is connected, or type your question instead.",
    "network": "Speech recognition needs an internet connection. Please check your connection, or type your question instead.",
    "language-not-supported": "Speech recognition doesn't support English (UK) in this browser. Please type your question instead.",
  };

  function readSession(key) {
    try { return sessionStorage.getItem(key); } catch { return null; }
  }
  function writeSession(key, value) {
    try { sessionStorage.setItem(key, value); } catch { /* ignore */ }
  }

  // Make text suitable for reading aloud.
  function toSpeech(text) {
    return text
      .replace(/https?:\/\/\S+/g, "(link shown on screen)")
      .replace(/^- /gm, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  // Split into sentence-sized chunks of at most ~220 characters.
  function chunk(text) {
    const sentences = text.match(/[^.!?]+[.!?]+["')]*\s*|[^.!?]+$/g) || [text];
    const chunks = [];
    let current = "";
    for (const sentence of sentences) {
      if ((current + sentence).length > 220 && current) {
        chunks.push(current.trim());
        current = "";
      }
      current += sentence;
    }
    if (current.trim()) chunks.push(current.trim());
    return chunks;
  }

  function pickVoice() {
    if (!synth) return null;
    const voices = synth.getVoices();
    return voices.find((v) => v.lang === LANG) || voices.find((v) => v.lang && v.lang.startsWith("en")) || null;
  }

  function initVoice(root) {
    const voiceEl = root.querySelector("[data-voice]");
    const chat = root.chat; // provided by chat.js
    if (!voiceEl || !chat) return;

    const micBtn = root.querySelector("[data-voice-mic]");
    const micLabel = root.querySelector("[data-voice-mic-label]");
    const statusEl = root.querySelector("[data-voice-status]");
    const consentEl = root.querySelector("[data-voice-consent]");
    const unsupportedEl = root.querySelector("[data-voice-unsupported]");
    const ttsEl = root.querySelector("[data-tts]");
    const autoToggle = root.querySelector("[data-tts-auto]");
    const playBtn = root.querySelector("[data-tts-play]");
    const pauseBtn = root.querySelector("[data-tts-pause]");
    const replayBtn = root.querySelector("[data-tts-replay]");
    const stopBtn = root.querySelector("[data-tts-stop]");
    const guideName = root.dataset.guideName || "The guide";
    const summaryState = root.querySelector("[data-tts-summary-state]");

    voiceEl.hidden = false;

    function setStatus(text) {
      statusEl.textContent = text;
      // Keep the status (e.g. "Listening…") on screen if the panel has scrolled.
      if (text) statusEl.scrollIntoView({ block: "nearest" });
    }

    // ------------------------------------------------------------------
    // Text-to-speech
    // ------------------------------------------------------------------

    let lastReply = "";
    let ttsState = "idle"; // idle | speaking | paused
    let speakRun = 0; // ignores events from cancelled runs

    function updateTtsButtons() {
      const hasReply = Boolean(lastReply);
      playBtn.disabled = !hasReply || ttsState === "speaking";
      playBtn.textContent = ttsState === "paused" ? "Resume" : "Play answer";
      pauseBtn.disabled = ttsState !== "speaking";
      replayBtn.disabled = !hasReply;
      stopBtn.disabled = ttsState === "idle";
    }

    function stopSpeaking(announce) {
      if (!synth) return;
      speakRun += 1;
      synth.cancel();
      const wasActive = ttsState !== "idle";
      ttsState = "idle";
      updateTtsButtons();
      if (announce && wasActive) setStatus("Stopped reading the answer.");
    }

    function speak(text) {
      if (!synth || !text) return;
      stopListening(false);
      stopSpeaking(false);
      const run = speakRun;
      const parts = chunk(toSpeech(text));
      const voice = pickVoice();

      parts.forEach((part, index) => {
        const utterance = new SpeechSynthesisUtterance(part);
        utterance.lang = LANG;
        if (voice) utterance.voice = voice;
        if (index === parts.length - 1) {
          utterance.onend = () => {
            if (run !== speakRun) return;
            ttsState = "idle";
            updateTtsButtons();
            setStatus("Finished reading the answer.");
          };
        }
        utterance.onerror = (event) => {
          if (run !== speakRun || event.error === "interrupted" || event.error === "canceled") return;
          ttsState = "idle";
          updateTtsButtons();
          setStatus("Sorry, the answer couldn't be read aloud. It's shown on screen above.");
        };
        synth.speak(utterance);
      });

      ttsState = "speaking";
      ttsEl.open = true; // keep Pause / Stop in reach
      updateTtsButtons();
      setStatus(`Reading ${guideName}'s answer aloud.`);
    }

    if (synth) {
      ttsEl.hidden = false;
      autoToggle.checked = readSession(AUTO_KEY) === "on";
      const showAutoState = () => { summaryState.textContent = autoToggle.checked ? "on" : "off"; };
      showAutoState();
      synth.getVoices(); // starts loading voices in some browsers
      synth.addEventListener?.("voiceschanged", () => synth.getVoices());

      autoToggle.addEventListener("change", () => {
        writeSession(AUTO_KEY, autoToggle.checked ? "on" : "off");
        showAutoState();
        if (!autoToggle.checked) stopSpeaking(false);
        setStatus(autoToggle.checked ? "Answers will be read aloud." : "Answers won't be read aloud.");
      });

      playBtn.addEventListener("click", () => {
        if (ttsState === "paused") {
          synth.resume();
          ttsState = "speaking";
          updateTtsButtons();
          setStatus("Resumed reading the answer.");
        } else {
          speak(lastReply);
        }
      });
      pauseBtn.addEventListener("click", () => {
        synth.pause();
        ttsState = "paused";
        updateTtsButtons();
        setStatus("Paused. Choose Resume to carry on.");
      });
      replayBtn.addEventListener("click", () => speak(lastReply));
      stopBtn.addEventListener("click", () => stopSpeaking(true));

      // Pick up the latest answer when the page loads with a saved conversation.
      const replies = root.querySelectorAll(".chat-msg--assistant .chat-msg__body");
      if (replies.length > 1) lastReply = replies[replies.length - 1].textContent;
      updateTtsButtons();
    }

    root.addEventListener("chat:reply", (event) => {
      lastReply = event.detail.text;
      updateTtsButtons();
      if (synth && autoToggle.checked) {
        speak(lastReply);
      } else if (statusEl.textContent.startsWith("Sending your question")) {
        // The answer itself is announced by chat.js; just tidy the voice status.
        if (synth) ttsEl.open = true; // show the Play button
        setStatus(synth ? "Answer received. Choose \"Play answer\" to hear it." : "Answer received.");
      }
    });

    // ------------------------------------------------------------------
    // Speech-to-text
    // ------------------------------------------------------------------

    let recognition = null;
    let listening = false;
    let finalText = "";
    let lastError = null;

    function setListening(state) {
      listening = state;
      micBtn.classList.toggle("is-listening", state);
      micLabel.textContent = state ? "Stop listening" : "Start speaking";
      root.classList.toggle("is-listening", state);
    }

    function stopListening(announce) {
      if (!listening || !recognition) return;
      if (announce) setStatus("Stopping…");
      recognition.stop(); // delivers any final result, then "end"
    }

    function startListening() {
      const Recognition = getRecognitionClass();
      if (!Recognition) return;
      stopSpeaking(false);

      recognition = new Recognition();
      recognition.lang = LANG;
      recognition.interimResults = true;
      recognition.continuous = false; // one question, never background listening
      recognition.maxAlternatives = 1;
      finalText = "";
      lastError = null;

      recognition.onstart = () => {
        setListening(true);
        setStatus("Listening. Ask your question now, then pause or choose \"Stop listening\".");
      };
      recognition.onresult = (event) => {
        let interim = "";
        finalText = "";
        for (const result of event.results) {
          if (result.isFinal) finalText += result[0].transcript;
          else interim += result[0].transcript;
        }
        chat.input.value = (finalText + interim).trim();
        chat.input.dispatchEvent(new Event("input"));
      };
      recognition.onerror = (event) => {
        lastError = event.error;
        if (event.error !== "aborted") {
          setStatus(RECOGNITION_ERRORS[event.error] || "Sorry, speech recognition didn't work. Please try again, or type your question.");
        }
      };
      recognition.onend = () => {
        setListening(false);
        recognition = null;
        const question = finalText.trim() || (lastError ? "" : chat.input.value.trim());
        if (question && !lastError) {
          setStatus(`Sending your question: ${question}`);
          chat.ask(question);
        } else if (!lastError) {
          setStatus("Stopped listening. Nothing was heard.");
        }
        micBtn.focus();
      };

      try {
        recognition.start();
      } catch {
        setListening(false);
        setStatus("Sorry, the microphone couldn't be started. Please try again, or type your question.");
      }
    }

    function showConsent() {
      consentEl.hidden = false;
      consentEl.focus();
    }

    if (getRecognitionClass()) {
      micBtn.hidden = false;
      micBtn.addEventListener("click", () => {
        if (listening) {
          stopListening(true);
        } else if (readSession(CONSENT_KEY) === "yes") {
          startListening();
        } else {
          showConsent();
        }
      });
      root.querySelector("[data-voice-consent-ok]").addEventListener("click", () => {
        writeSession(CONSENT_KEY, "yes");
        consentEl.hidden = true;
        micBtn.focus();
        startListening();
      });
      root.querySelector("[data-voice-consent-cancel]").addEventListener("click", () => {
        consentEl.hidden = true;
        setStatus("Microphone not used. You can type your question instead.");
        micBtn.focus();
      });
    } else {
      unsupportedEl.hidden = false;
    }

    // ------------------------------------------------------------------
    // Clean up: never keep listening or talking once the chat is closed.
    // ------------------------------------------------------------------

    const dialog = root.closest("dialog");
    dialog?.addEventListener("close", () => {
      if (recognition) recognition.abort();
      stopSpeaking(false);
      consentEl.hidden = true;
    });
    window.addEventListener("pagehide", () => {
      if (recognition) recognition.abort();
      synth?.cancel();
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    // chat.js (loaded first) has already set up each chat and its `chat` API.
    document.querySelectorAll("[data-chat]").forEach(initVoice);
  });
})();
