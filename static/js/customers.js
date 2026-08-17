let searchDebounce = null;

document.addEventListener("DOMContentLoaded", () => {
  loadCustomers();
  document.getElementById("searchInput").addEventListener("input", (e) => {
    clearTimeout(searchDebounce);
    searchDebounce = setTimeout(() => loadCustomers(e.target.value), 250);
  });
});

async function loadCustomers(search) {
  const tbody = document.getElementById("customerTableBody");
  const empty = document.getElementById("customerEmpty");
  try {
    const url = "/api/customers" + (search ? `?search=${encodeURIComponent(search)}` : "");
    const customers = await apiGet(url);

    if (!customers.length) {
      tbody.innerHTML = "";
      empty.style.display = "block";
      return;
    }
    empty.style.display = "none";

    tbody.innerHTML = customers.map(c => `
      <tr class="clickable" onclick="showDetail(${c.id})">
        <td>${escapeHtml(c.name || "Unknown")}</td>
        <td class="muted">${escapeHtml(c.phone || "—")}</td>
        <td class="muted">${escapeHtml(c.email || "—")}</td>
        <td>${formatCurrency(c.budget)}</td>
        <td>${escapeHtml(c.interested_product || "—")}</td>
        <td>${leadBadgeHtml(c.lead_status)}</td>
        <td>${c.lead_score}</td>
      </tr>
    `).join("");
  } catch (e) {
    showToast(e.message, true);
  }
}

async function showDetail(customerId) {
  try {
    const customer = await apiGet(`/api/customers/${customerId}`);
    const card = document.getElementById("detailCard");
    card.style.display = "block";
    card.scrollIntoView({ behavior: "smooth", block: "nearest" });

    document.getElementById("detailName").textContent = customer.name || "Unknown customer";
    document.getElementById("detailPhone").textContent = customer.phone || "—";
    document.getElementById("detailEmail").textContent = customer.email || "—";
    document.getElementById("detailBudget").textContent = formatCurrency(customer.budget);
    document.getElementById("detailStatus").innerHTML = leadBadgeHtml(customer.lead_status);
    document.getElementById("detailScore").textContent = customer.lead_score;
    document.getElementById("detailProduct").textContent = customer.interested_product || "—";

    const summaryBox = document.getElementById("detailSummaryBox");
    if (customer.conversation_summary) {
      summaryBox.style.display = "block";
      document.getElementById("detailSummary").textContent = customer.conversation_summary;
    } else {
      summaryBox.style.display = "none";
    }

    const [bookings, quotations] = await Promise.all([
      apiGet(`/api/customers/${customerId}/bookings`),
      apiGet(`/api/customers/${customerId}/quotations`),
    ]);

    const bookingsEl = document.getElementById("detailBookings");
    bookingsEl.innerHTML = bookings.length
      ? bookings.map(b => `
          <div class="flex-between" style="padding:0.4rem 0; border-bottom:1px solid var(--border); font-size:0.85rem;">
            <span>${escapeHtml(b.booking_type)} — ${escapeHtml(b.scheduled_date)}</span>
            ${bookingBadgeHtml(b.status)}
          </div>
        `).join("")
      : `<p class="empty-state">No bookings.</p>`;

    const quotationsEl = document.getElementById("detailQuotations");
    quotationsEl.innerHTML = quotations.length
      ? quotations.map(q => `
          <div style="padding:0.4rem 0; border-bottom:1px solid var(--border); font-size:0.85rem;">
            <div class="flex-between">
              <span>${formatCurrency(q.total)} total</span>
              <a href="/api/quotations/${q.id}/pdf" class="btn btn-ghost btn-sm">Download PDF</a>
            </div>
            <span class="muted" style="font-size:0.78rem;">${escapeHtml(q.created_at)}</span>
          </div>
        `).join("")
      : `<p class="empty-state">No quotations.</p>`;
  } catch (e) {
    showToast(e.message, true);
  }
}
