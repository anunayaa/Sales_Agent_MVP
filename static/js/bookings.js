let allBookings = [];

document.addEventListener("DOMContentLoaded", async () => {
  await Promise.all([loadCustomersDropdown(), loadBookingTypes()]);
  await loadBookings();

  document.getElementById("scheduleBtn").addEventListener("click", scheduleBooking);
  document.getElementById("updateStatusBtn").addEventListener("click", updateStatus);
});

async function loadCustomersDropdown() {
  try {
    const customers = await apiGet("/api/customers");
    const select = document.getElementById("bookingCustomer");
    if (!customers.length) {
      select.innerHTML = `<option value="">No customers yet</option>`;
      return;
    }
    select.innerHTML = customers.map(c =>
      `<option value="${c.id}">${escapeHtml(c.name || "Unknown")} (${escapeHtml(c.phone || "")})</option>`
    ).join("");
  } catch (e) {
    showToast(e.message, true);
  }
}

async function loadBookingTypes() {
  try {
    const types = await apiGet("/api/bookings/types");
    document.getElementById("bookingType").innerHTML =
      types.map(t => `<option value="${t}">${t}</option>`).join("");
  } catch (e) {
    showToast(e.message, true);
  }
}

async function scheduleBooking() {
  const customerId = Number(document.getElementById("bookingCustomer").value);
  const bookingType = document.getElementById("bookingType").value;
  const date = document.getElementById("bookingDate").value;
  const notes = document.getElementById("bookingNotes").value.trim();

  if (!customerId) { showToast("Select a customer first.", true); return; }
  if (!date) { showToast("Pick a date.", true); return; }

  try {
    await apiSend("/api/bookings", "POST", {
      customer_id: customerId, booking_type: bookingType, scheduled_date: date, notes,
    });
    showToast(`${bookingType} scheduled for ${date}.`);
    document.getElementById("bookingNotes").value = "";
    await loadBookings();
  } catch (e) {
    showToast(e.message, true);
  }
}

async function loadBookings() {
  const tbody = document.getElementById("bookingsTableBody");
  const empty = document.getElementById("bookingsEmpty");
  const updateCard = document.getElementById("updateCard");

  try {
    allBookings = await apiGet("/api/bookings");
    if (!allBookings.length) {
      tbody.innerHTML = "";
      empty.style.display = "block";
      updateCard.style.display = "none";
      return;
    }
    empty.style.display = "none";
    updateCard.style.display = "block";

    tbody.innerHTML = allBookings.map(b => `
      <tr>
        <td><strong>${escapeHtml(b.customer_name || "Unknown")}</strong><br>
            <span class="muted" style="font-size:0.78rem;">${escapeHtml(b.customer_phone || "")}</span></td>
        <td>${escapeHtml(b.booking_type)}</td>
        <td>${escapeHtml(b.scheduled_date)}</td>
        <td>${bookingBadgeHtml(b.status)}</td>
        <td class="muted">${escapeHtml(b.notes || "—")}</td>
      </tr>
    `).join("");

    document.getElementById("updateBookingSelect").innerHTML = allBookings.map(b =>
      `<option value="${b.id}">#${b.id} — ${escapeHtml(b.customer_name || "Unknown")} (${escapeHtml(b.booking_type)})</option>`
    ).join("");
  } catch (e) {
    showToast(e.message, true);
  }
}

async function updateStatus() {
  const bookingId = Number(document.getElementById("updateBookingSelect").value);
  const status = document.getElementById("updateStatusSelect").value;
  try {
    await apiSend(`/api/bookings/${bookingId}`, "PATCH", { status });
    showToast("Updated.");
    await loadBookings();
  } catch (e) {
    showToast(e.message, true);
  }
}
