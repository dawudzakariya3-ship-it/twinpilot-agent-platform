async function postJson(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || "Request failed");
  return payload;
}

function show(element, payload) {
  element.innerHTML = `<div class="result-inner"><pre>${escapeHtml(JSON.stringify(payload, null, 2))}</pre></div>`;
}

function escapeHtml(value) {
  return value.replace(/[&<>"']/g, character => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;",
  }[character]));
}

fetch("/api/health")
  .then(response => response.json())
  .then(payload => {
    document.getElementById("health").textContent =
      payload.status === "healthy" ? "Runtime healthy" : "Runtime unavailable";
  })
  .catch(() => {
    document.getElementById("health").textContent = "Runtime unavailable";
  });

document.getElementById("buildButton").addEventListener("click", async () => {
  const result = document.getElementById("buildResult");
  try {
    const payload = await postJson("/api/build", {
      requirement: document.getElementById("requirement").value,
    });
    show(result, payload);
  } catch (error) {
    show(result, { error: error.message });
  }
});

document.getElementById("sendButton").addEventListener("click", async () => {
  const result = document.getElementById("chatResult");
  try {
    const payload = await postJson("/api/chat", {
      channel: document.getElementById("channel").value,
      message: document.getElementById("message").value,
    });
    show(result, payload);
  } catch (error) {
    show(result, { error: error.message });
  }
});
