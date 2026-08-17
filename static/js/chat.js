/**
 * Chat state lives entirely in this module (not localStorage) — a page
 * refresh starts a fresh conversation, matching the original app's behavior.
 * The server is the source of truth for customer_id/conversation_id; we just
 * echo back whatever it hands us on the previous response.
 */
const chatState = {
  conversationId: null,
  boundPhone: null,
};

const phoneInput = document.getElementById("custPhone");
const nameInput = document.getElementById("custName");
const emailInput = document.getElementById("custEmail");
const budgetInput = document.getElementById("custBudget");
const chatInput = document.getElementById("chatInput");
const chatSendBtn = document.getElementById("chatSendBtn");
const chatMessages = document.getElementById("chatMessages");
const chatEmptyState = document.getElementById("chatEmptyState");
const chatForm = document.getElementById("chatForm");

chatForm.addEventListener("submit", onSend);
phoneInput.addEventListener("blur", maybeActivateChat);
phoneInput.addEventListener("keydown", (e) => { if (e.key === "Enter") maybeActivateChat(); });

function maybeActivateChat() {
  const phone = phoneInput.value.trim();
  if (!phone) return;
  if (phone === chatState.boundPhone) return; // already active for this phone

  // New phone number => fresh conversation.
  chatState.boundPhone = phone;
  chatState.conversationId = null;
  chatMessages.innerHTML = "";
  chatEmptyState.style.display = "none";
  chatInput.disabled = false;
  chatSendBtn.disabled = false;
  chatInput.focus();
}

async function onSend(e) {
  e.preventDefault();
  const phone = phoneInput.value.trim();
  const message = chatInput.value.trim();
  if (!phone) { showToast("Enter a phone number first.", true); return; }
  if (!message) return;

  maybeActivateChat();
  appendMessage("user", message);
  chatInput.value = "";
  chatInput.disabled = true;
  chatSendBtn.disabled = true;

  const thinkingEl = appendThinking();

  try {
    const payload = {
      phone,
      name: nameInput.value.trim() || null,
      email: emailInput.value.trim() || null,
      budget: budgetInput.value ? Number(budgetInput.value) : null,
      message,
      conversation_id: chatState.conversationId,
    };
    const result = await apiSend("/api/chat", "POST", payload);
    chatState.conversationId = result.conversation_id;

    thinkingEl.remove();
    appendMessage("assistant", result.answer, result.retrieved);

    if (result.customer) updateLeadPanel(result.customer);
  } catch (err) {
    thinkingEl.remove();
    appendMessage("assistant", `⚠️ ${err.message}`);
  } finally {
    chatInput.disabled = false;
    chatSendBtn.disabled = false;
    chatInput.focus();
  }
}

function appendMessage(role, text, products) {
  const row = document.createElement("div");
  row.className = `msg-row ${role}`;

  const avatar = document.createElement("div");
  avatar.className = "msg-avatar";
  avatar.textContent = role === "assistant" ? "✨" : "🙂";

  const bubble = document.createElement("div");
  bubble.className = "msg-bubble";
  bubble.textContent = text;

  const wrap = document.createElement("div");
  wrap.appendChild(bubble);

  if (products && products.length) {
    const grid = document.createElement("div");
    grid.className = "product-grid";
    grid.innerHTML = products.map(p => `
      <div class="product-card">
        <div class="name">${escapeHtml(p.name)}</div>
        <div class="category">${escapeHtml(p.category || "")}</div>
        <div class="price">${formatCurrency(p.price)}</div>
      </div>
    `).join("");
    wrap.appendChild(grid);
  }

  row.appendChild(avatar);
  row.appendChild(wrap);
  chatMessages.appendChild(row);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function appendThinking() {
  const row = document.createElement("div");
  row.className = "msg-row assistant";
  row.innerHTML = `
    <div class="msg-avatar">✨</div>
    <div class="msg-bubble"><div class="msg-thinking"><span></span><span></span><span></span></div></div>
  `;
  chatMessages.appendChild(row);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return row;
}

function updateLeadPanel(customer) {
  const box = document.getElementById("leadStatusBox");
  const badgeContainer = document.getElementById("leadBadgeContainer");
  const progress = document.getElementById("leadProgress");
  const summary = document.getElementById("leadSummary");

  box.style.display = "block";
  badgeContainer.innerHTML = leadBadgeHtml(customer.lead_status) +
    ` <span class="muted" style="font-size:0.8rem;">Score: ${customer.lead_score}</span>`;
  progress.style.width = Math.min(customer.lead_score, 100) + "%";
  summary.textContent = customer.conversation_summary || "";
}
