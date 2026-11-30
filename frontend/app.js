const state = {
  endpoint: "http://localhost:8000",
  model: null,
  messages: [],
};

const chatEl = document.getElementById("chat");
const inputEl = document.getElementById("input");
const sendBtn = document.getElementById("send");
const statusEl = document.getElementById("status");

function setStatus(text) {
  statusEl.textContent = text;
}

async function loadModels() {
  try {
    const res = await fetch(`${state.endpoint}/v1/models`);
    const data = await res.json();
    const models = (data.data || []).map((m) => m.id).filter(Boolean);
    if (models.length > 0) {
      state.model = models[0];
      document.title = `Strata Agent - ${state.model}`;
    }
    setStatus(`Backend online · model: ${state.model || "unknown"}`);
    return models;
  } catch (err) {
    setStatus(`Backend offline: ${err.message}`);
    return [];
  }
}

async function sendMessage() {
  const content = inputEl.value.trim();
  if (!content) return;
  state.messages.push({ role: "user", content });
  render();

  const assistantMsg = { role: "assistant", content: "" };
  state.messages.push(assistantMsg);
  render();

  try {
    const res = await fetch(`${state.endpoint}/v1/agent/run`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ task: content }),
    });
    const data = await res.json();
    assistantMsg.content = data.result || JSON.stringify(data);
    render();
  } catch (err) {
    assistantMsg.content = `Error: ${err.message}`;
    render();
  } finally {
    inputEl.value = "";
  }
}

function render() {
  chatEl.innerHTML = "";
  for (const m of state.messages) {
    const div = document.createElement("div");
    div.className = `msg ${m.role}`;
    div.textContent = m.content;
    chatEl.appendChild(div);
  }
  chatEl.scrollTop = chatEl.scrollHeight;
}

sendBtn.addEventListener("click", sendMessage);
inputEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

loadModels();
