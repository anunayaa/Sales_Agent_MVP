let products = [];
let quoteItems = []; // [{product_id, name, qty, price}]

document.addEventListener("DOMContentLoaded", async () => {
  await Promise.all([loadCustomers(), loadProducts()]);

  document.getElementById("addItemBtn").addEventListener("click", addItem);
  document.getElementById("discountInput").addEventListener("input", renderSummary);
  document.getElementById("taxInput").addEventListener("input", renderSummary);
  document.getElementById("generateBtn").addEventListener("click", generateQuotation);
});

async function loadCustomers() {
  try {
    const customers = await apiGet("/api/customers");
    const select = document.getElementById("customerSelect");
    if (!customers.length) {
      select.innerHTML = `<option value="">No customers yet — use the AI Assistant first</option>`;
      return;
    }
    select.innerHTML = customers.map(c =>
      `<option value="${c.id}">${escapeHtml(c.name || "Unknown")} (${escapeHtml(c.phone || "")})</option>`
    ).join("");
  } catch (e) {
    showToast(e.message, true);
  }
}

async function loadProducts() {
  try {
    products = await apiGet("/api/products");
    const select = document.getElementById("productSelect");
    select.innerHTML = products.map(p =>
      `<option value="${p.id}">${escapeHtml(p.name)} — ${formatCurrency(p.price)}</option>`
    ).join("");
  } catch (e) {
    showToast(e.message, true);
  }
}

function addItem() {
  const productId = Number(document.getElementById("productSelect").value);
  const qty = Math.max(1, Number(document.getElementById("qtyInput").value) || 1);
  const product = products.find(p => p.id === productId);
  if (!product) return;

  quoteItems.push({ product_id: product.id, name: product.name, qty, price: product.price });
  renderItems();
}

function removeItem(index) {
  quoteItems.splice(index, 1);
  renderItems();
}

function renderItems() {
  const card = document.getElementById("itemsCard");
  const tbody = document.getElementById("itemsTableBody");

  if (!quoteItems.length) {
    card.style.display = "none";
    return;
  }
  card.style.display = "block";

  tbody.innerHTML = quoteItems.map((item, i) => `
    <tr>
      <td>${escapeHtml(item.name)}</td>
      <td>${item.qty}</td>
      <td>${formatCurrency(item.price)}</td>
      <td>${formatCurrency(item.qty * item.price)}</td>
      <td><button class="btn btn-danger-ghost btn-sm" onclick="removeItem(${i})">✕</button></td>
    </tr>
  `).join("");

  renderSummary();
  document.getElementById("downloadArea").innerHTML = "";
}

function computeTotals() {
  const discountPct = Number(document.getElementById("discountInput").value) || 0;
  const taxPct = Number(document.getElementById("taxInput").value) || 0;
  const subtotal = quoteItems.reduce((sum, i) => sum + i.qty * i.price, 0);
  const discount = subtotal * (discountPct / 100);
  const taxable = subtotal - discount;
  const tax = taxable * (taxPct / 100);
  const total = taxable + tax;
  return { subtotal, discount, tax, total, discountPct, taxPct };
}

function renderSummary() {
  if (!quoteItems.length) return;
  const t = computeTotals();
  document.getElementById("summaryCard").innerHTML = `
    <div class="summary-row"><span>Subtotal</span><span>${formatCurrency(t.subtotal)}</span></div>
    <div class="summary-row"><span>Discount</span><span>-${formatCurrency(t.discount)}</span></div>
    <div class="summary-row"><span>Tax</span><span>${formatCurrency(t.tax)}</span></div>
    <div class="summary-total"><span class="label">Total</span><span class="value">${formatCurrency(t.total)}</span></div>
  `;
}

async function generateQuotation() {
  const customerId = Number(document.getElementById("customerSelect").value);
  if (!customerId) { showToast("Select a customer first.", true); return; }
  if (!quoteItems.length) return;

  const t = computeTotals();
  const btn = document.getElementById("generateBtn");
  btn.disabled = true;
  btn.textContent = "Generating...";

  try {
    const payload = {
      customer_id: customerId,
      items: quoteItems.map(i => ({ product_id: i.product_id, qty: i.qty })),
      discount: t.discountPct,
      tax: t.taxPct,
    };
    const result = await apiSend("/api/quotations", "POST", payload);
    showToast("Quotation generated!");
    document.getElementById("downloadArea").innerHTML =
      `<a class="btn btn-primary" href="${result.pdf_url}">Download PDF</a>`;
    quoteItems = [];
    renderItems();
    document.getElementById("itemsCard").style.display = "block"; // keep download link visible
  } catch (e) {
    showToast(e.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = "✨ Generate Quotation PDF";
  }
}
