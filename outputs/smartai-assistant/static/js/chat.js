let currentConversationId = document.querySelector(".chat-shell")?.dataset.activeConversation || "";
let currentWorkspace = new URLSearchParams(window.location.search).get("workspace") || "general";

const messages = document.getElementById("messages");
const chatForm = document.getElementById("chatForm");
const input = document.getElementById("messageInput");
const suggestions = document.getElementById("smartSuggestions");
const assistantPanel = document.getElementById("assistantPanel");
const historyPopover = document.getElementById("historyPopover");
const voiceButton = document.querySelector("[data-voice-input]");

document.querySelectorAll("[data-workspace]").forEach((button) => {
  if (button.dataset.workspace === currentWorkspace) {
    button.classList.add("active");
  }
  button.addEventListener("click", () => {
    document.querySelectorAll("[data-workspace]").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    currentWorkspace = button.dataset.workspace;
  });
});

document.querySelector("[data-assistant-toggle]")?.addEventListener("click", () => {
  if (!assistantPanel) return;
  assistantPanel.hidden = !assistantPanel.hidden;
});

document.querySelector("[data-assistant-close]")?.addEventListener("click", () => {
  if (assistantPanel) assistantPanel.hidden = true;
});

document.querySelector("[data-history-toggle]")?.addEventListener("click", () => {
  toggleHistory();
});

document.querySelector("[data-sidebar-history]")?.addEventListener("click", (event) => {
  event.preventDefault();
  toggleHistory(true);
  document.getElementById("appSidebar")?.classList.remove("open");
});

document.querySelector("[data-sidebar-favorites]")?.addEventListener("click", (event) => {
  event.preventDefault();
  toggleHistory(true);
  window.smartai?.toast("Favorites appear in conversation history after you save a chat.", true);
  document.getElementById("appSidebar")?.classList.remove("open");
});

document.querySelector("[data-sidebar-assistant]")?.addEventListener("click", (event) => {
  event.preventDefault();
  if (assistantPanel) assistantPanel.hidden = false;
  document.getElementById("appSidebar")?.classList.remove("open");
});

document.querySelectorAll(".quick-action").forEach((button) => {
  button.addEventListener("click", () => {
    const workspace = button.dataset.workspaceShort;
    if (workspace) {
      currentWorkspace = workspace;
      document.querySelectorAll("[data-workspace]").forEach((item) => {
        item.classList.toggle("active", item.dataset.workspace === currentWorkspace);
      });
    }
    input.value = button.dataset.prompt || button.textContent.trim();
    input.focus();
  });
});

document.querySelectorAll(".prompt-grid button, #smartSuggestions button").forEach((button) => {
  button.addEventListener("click", () => {
    input.value = button.textContent.trim();
    input.focus();
  });
});

input?.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 160)}px`;
});

chatForm?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  clearWelcome();
  appendMessage("user", text);
  input.value = "";
  input.style.height = "auto";
  const thinking = appendThinking();

  const result = await window.smartai.postJson("/api/chat", {
    message: text,
    workspace: currentWorkspace,
    conversation_id: currentConversationId || null,
  });

  thinking.remove();
  if (!result.success) {
    appendMessage("assistant", result.message);
    return;
  }

  currentConversationId = result.data.conversation.id;
  typeAssistantMessage(result.data.message.html || result.data.message.message);
  document.getElementById("conversationSummary").textContent =
    result.data.conversation.summary || "Summary will update as the discussion grows.";
  renderSuggestions(result.data.suggestions || []);
  refreshConversationList();
});

document.querySelectorAll("[data-load-conversation]").forEach((button) => {
  button.addEventListener("click", () => loadConversation(button.dataset.loadConversation));
});

document.getElementById("conversationSearch")?.addEventListener("input", async (event) => {
  refreshConversationList(event.target.value);
});

document.querySelector("[data-upload-trigger]")?.addEventListener("click", () => {
  document.getElementById("fileUpload")?.click();
});

setupVoiceInput();

document.getElementById("fileUpload")?.addEventListener("change", async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch("/api/upload", { method: "POST", body: formData });
  const result = await response.json();
  if (result.success) {
    input.value = `Summarize this uploaded file:\n\n${result.data.preview}`;
    input.focus();
  }
  window.smartai.toast(result.message, result.success);
});

document.querySelector("[data-pin-current]")?.addEventListener("click", () => updateFlag("pin", { pinned: true }));
document.querySelector("[data-favorite-current]")?.addEventListener("click", () => updateFlag("favorite", { favorite: true }));

document.querySelectorAll("[data-export-current]").forEach((button) => {
  button.addEventListener("click", () => {
    if (!currentConversationId) {
      window.smartai.toast("Start a conversation before exporting.", false);
      return;
    }
    window.location.href = `/export/${currentConversationId}/${button.dataset.exportCurrent}`;
  });
});

function clearWelcome() {
  messages.querySelector(".chat-welcome")?.remove();
}

function toggleHistory(forceOpen = false) {
  if (!historyPopover) return;
  historyPopover.hidden = forceOpen ? false : !historyPopover.hidden;
  if (!historyPopover.hidden) {
    document.getElementById("conversationSearch")?.focus();
  }
}

function appendMessage(sender, content) {
  const article = document.createElement("article");
  article.className = `message ${sender}`;
  article.innerHTML = `
    <div class="message-meta"><span>${sender === "user" ? "You" : "SmartAI"}</span><time>${timeNow()}</time></div>
    <div class="message-body"></div>
  `;
  article.querySelector(".message-body").textContent = content;
  messages.appendChild(article);
  messages.scrollTop = messages.scrollHeight;
  return article;
}

function appendThinking() {
  const article = document.createElement("article");
  article.className = "message assistant";
  article.innerHTML = `
    <div class="message-meta"><span>SmartAI</span><time>Generating</time></div>
    <div class="message-body thinking-strip inline"><span></span><span></span><span></span> SmartAI is thinking...</div>
  `;
  messages.appendChild(article);
  messages.scrollTop = messages.scrollHeight;
  return article;
}

function typeAssistantMessage(html) {
  const article = document.createElement("article");
  article.className = "message assistant";
  article.innerHTML = `
    <div class="message-meta"><span>SmartAI</span><time>${timeNow()}</time></div>
    <div class="message-body"></div>
    <div class="message-actions button-grid">
      <button class="secondary-button" data-copy>Copy</button>
      <button class="secondary-button" data-regenerate>Regenerate</button>
      <button class="secondary-button" data-like>Like</button>
      <button class="secondary-button" data-dislike>Dislike</button>
      <button class="secondary-button" data-bookmark>Bookmark</button>
    </div>
  `;
  const body = article.querySelector(".message-body");
  messages.appendChild(article);

  const words = html.split(" ");
  let index = 0;
  const timer = setInterval(() => {
    index += 5;
    body.innerHTML = words.slice(0, index).join(" ");
    messages.scrollTop = messages.scrollHeight;
    if (index >= words.length) {
      clearInterval(timer);
    }
  }, 28);

  article.querySelector("[data-copy]").addEventListener("click", async () => {
    await navigator.clipboard.writeText(body.innerText);
    window.smartai.toast("Response copied.", true);
  });
  article.querySelector("[data-regenerate]").addEventListener("click", () => chatForm.requestSubmit());
  article.querySelector("[data-like]").addEventListener("click", () => window.smartai.toast("Feedback saved.", true));
  article.querySelector("[data-dislike]").addEventListener("click", () => window.smartai.toast("Feedback saved.", true));
  article.querySelector("[data-bookmark]").addEventListener("click", () => updateFlag("favorite", { favorite: true }));
}

function renderSuggestions(items) {
  suggestions.innerHTML = "";
  items.forEach((item) => {
    const button = document.createElement("button");
    button.textContent = item;
    button.addEventListener("click", () => {
      input.value = item;
      input.focus();
    });
    suggestions.appendChild(button);
  });
}

async function loadConversation(id) {
  const response = await fetch(`/api/conversations/${id}`);
  const result = await response.json();
  if (!result.success) {
    window.smartai.toast(result.message, false);
    return;
  }
  currentConversationId = id;
  currentWorkspace = result.data.conversation.workspace;
  messages.innerHTML = "";
  if (historyPopover) historyPopover.hidden = true;
  result.data.messages.forEach((message) => {
    const article = document.createElement("article");
    article.className = `message ${message.sender}`;
    article.innerHTML = `
      <div class="message-meta"><span>${message.sender === "user" ? "You" : "SmartAI"}</span><time>${formatTime(message.timestamp)}</time></div>
      <div class="message-body">${message.html || escapeHtml(message.message)}</div>
    `;
    messages.appendChild(article);
  });
  document.getElementById("conversationSummary").textContent =
    result.data.conversation.summary || "Summary will update as the discussion grows.";
  document.querySelectorAll("[data-workspace]").forEach((button) => {
    button.classList.toggle("active", button.dataset.workspace === currentWorkspace);
  });
  messages.scrollTop = messages.scrollHeight;
}

async function refreshConversationList(query = "") {
  const response = await fetch(`/api/conversations?q=${encodeURIComponent(query)}`);
  const result = await response.json();
  const list = document.getElementById("conversationList");
  if (!result.success || !list) return;
  list.innerHTML = "";
  result.data.conversations.forEach((conversation) => {
    const button = document.createElement("button");
    button.className = "history-row";
    button.dataset.loadConversation = conversation.id;
    const updated = conversation.updated_at ? formatTime(conversation.updated_at) : "";
    button.innerHTML = `<span class="pin-dot">${conversation.is_pinned ? "P" : ""}</span><span><strong>${escapeHtml(conversation.title)}</strong><small>${conversation.workspace}</small></span><time>${updated}</time>`;
    button.addEventListener("click", () => loadConversation(conversation.id));
    list.appendChild(button);
  });
}

async function updateFlag(action, body) {
  if (!currentConversationId) {
    window.smartai.toast("Start a conversation first.", false);
    return;
  }
  const result = await window.smartai.postJson(`/api/conversations/${currentConversationId}/${action}`, body);
  window.smartai.toast(result.message, result.success);
  refreshConversationList();
}

function timeNow() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function formatTime(value) {
  return new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = value;
  return div.innerHTML;
}

function setupVoiceInput() {
  if (!voiceButton) return;
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    voiceButton.title = "Voice input is available in Chrome/Edge through Google speech services.";
    voiceButton.addEventListener("click", () => {
      window.smartai.toast("Voice input needs Chrome or Edge speech recognition.", false);
    });
    return;
  }

  const recognition = new SpeechRecognition();
  recognition.lang = "en-US";
  recognition.interimResults = true;
  recognition.continuous = false;

  let finalTranscript = "";

  voiceButton.addEventListener("click", () => {
    finalTranscript = "";
    voiceButton.classList.add("listening");
    voiceButton.textContent = "Listening";
    recognition.start();
  });

  recognition.addEventListener("result", (event) => {
    let interim = "";
    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      const transcript = event.results[index][0].transcript;
      if (event.results[index].isFinal) {
        finalTranscript += transcript;
      } else {
        interim += transcript;
      }
    }
    input.value = `${finalTranscript}${interim}`.trim();
    input.dispatchEvent(new Event("input"));
  });

  recognition.addEventListener("end", () => {
    voiceButton.classList.remove("listening");
    voiceButton.textContent = "Voice";
    input.focus();
  });

  recognition.addEventListener("error", () => {
    voiceButton.classList.remove("listening");
    voiceButton.textContent = "Voice";
    window.smartai.toast("Voice recognition could not start. Check microphone permission.", false);
  });
}
