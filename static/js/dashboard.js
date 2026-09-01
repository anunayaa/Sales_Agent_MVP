document.addEventListener("DOMContentLoaded", () => {
  loadStats();
  loadLeadChart();
  loadProductChart();
  loadRecentConversations();

  document.getElementById("genFollowupsBtn").addEventListener("click", generateFollowups);
});

async function loadStats() {
  try {
    const s = await apiGet("/api/dashboard/stats");
    const cards = document.querySelectorAll("#kpiRow .kpi-card");
    const values = [s.total_customers, s.total_enquiries, s.hot_leads, s.warm_leads, s.converted_leads];
    cards.forEach((card, i) => {
      card.querySelector(".kpi-value").textContent = values[i];
    });
  } catch (e) {
    showToast(e.message, true);
  }
}

async function loadLeadChart() {
  try {
    const s = await apiGet("/api/dashboard/stats");
    new Chart(document.getElementById("leadChart"), {
      type: "doughnut",
      data: {
        labels: ["Hot", "Warm", "Cold", "Converted"],
        datasets: [{
          data: [s.hot_leads, s.warm_leads, s.cold_leads, s.converted_leads],
          backgroundColor: ["#DC2626", "#EA580C", "#94A3B8", "#16A34A"],
          borderWidth: 0,
        }],
      },
      options: { plugins: { legend: { position: "bottom", labels: { font: { family: "Inter" } } } } },
    });
  } catch (e) {
    showToast(e.message, true);
  }
}

async function loadProductChart() {
  try {
    const rows = await apiGet("/api/dashboard/popular-products");
    if (!rows.length) {
      document.getElementById("productChartEmpty").style.display = "block";
      document.getElementById("productChart").style.display = "none";
      return;
    }
    new Chart(document.getElementById("productChart"), {
      type: "bar",
      data: {
        labels: rows.map(r => r.name),
        datasets: [{ data: rows.map(r => r.enquiry_count), backgroundColor: "#4F46E5", borderRadius: 6 }],
      },
      options: {
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } } },
      },
    });
  } catch (e) {
    showToast(e.message, true);
  }
}

async function loadRecentConversations() {
  const tbody = document.getElementById("recentTableBody");
  try {
    const rows = await apiGet("/api/dashboard/recent-conversations");
    if (!rows.length) {
      document.getElementById("recentEmpty").style.display = "block";
      return;
    }
    tbody.innerHTML = rows.map(r => `
      <tr>
        <td>${escapeHtml(r.name || "Unknown")}</td>
        <td class="muted">${escapeHtml(r.phone || "—")}</td>
        <td>${leadBadgeHtml(r.lead_status)}</td>
        <td class="muted">${escapeHtml(r.last_active_at || "—")}</td>
      </tr>
    `).join("");
  } catch (e) {
    showToast(e.message, true);
  }
}

async function generateFollowups() {
  const btn = document.getElementById("genFollowupsBtn");
  const list = document.getElementById("followupList");
  btn.disabled = true;
  btn.textContent = "Thinking...";
  list.innerHTML = "";

  try {
    const suggestions = await apiSend("/api/dashboard/followups", "POST");
    if (!suggestions.length) {
      list.innerHTML = `<p class="empty-state">No inactive customers found right now.</p>`;
    } else {
      list.innerHTML = suggestions.map(s => `
        <div class="card" style="margin-bottom:0.75rem;">
          <div class="flex-between">
            <strong>${escapeHtml(s.name || "Unknown")}</strong>
            ${leadBadgeHtml(s.lead_status)}
          </div>
          <p class="muted" style="margin-top:0.2rem; font-size:0.82rem;">${escapeHtml(s.phone || "")}</p>
          <p style="margin-top:0.5rem;">${escapeHtml(s.suggested_message)}</p>
        </div>
      `).join("");
    }
  } catch (e) {
    showToast(e.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = "Generate follow-up suggestions";
  }
}
