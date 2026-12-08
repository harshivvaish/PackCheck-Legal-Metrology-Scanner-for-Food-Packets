const API_BASE = "http://127.0.0.1:5000";

const imageInput = document.getElementById("imageInput");
const preview = document.getElementById("preview");
const scanBtn = document.getElementById("scanBtn");
const loader = document.getElementById("loader");
const reportContainer = document.getElementById("reportContainer");
const errorMessage = document.getElementById("errorMessage");

imageInput.addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (file) {
    preview.src = URL.createObjectURL(file);
    preview.classList.remove("hidden");
    reportContainer.classList.add("hidden");
    errorMessage.classList.add("hidden");
  }
});

scanBtn.addEventListener("click", async () => {
  const file = imageInput.files[0];
  if (!file) {
    showError("Please select an image file first.");
    return;
  }

  scanBtn.disabled = true;
  loader.classList.remove("hidden");
  reportContainer.classList.add("hidden");
  errorMessage.classList.add("hidden");

  // Verify backend is running
  try {
    const healthCheck = await fetch(`${API_BASE}/api/health`, { signal: AbortSignal.timeout(3000) });
    if (!healthCheck.ok) throw new Error();
  } catch {
    showError("Cannot connect to Flask server. Ensure `python app.py` is running on port 5000.");
    scanBtn.disabled = false;
    loader.classList.add("hidden");
    return;
  }

  const formData = new FormData();
  formData.append("file", file);

  try {
    const response = await fetch(`${API_BASE}/api/analyze`, {
      method: "POST",
      body: formData
    });

    const data = await response.json().catch(() => ({}));
    if (!response.ok || data.status !== "success") {
      throw new Error(data.message || `Server returned error (${response.status})`);
    }
    renderReport(data.report);
  } catch (err) {
    showError(err.message || "Inference failed or connection timed out.");
  } finally {
    scanBtn.disabled = false;
    loader.classList.add("hidden");
  }
});

function renderReport(report) {
  reportContainer.classList.remove("hidden");

  const summary = report.summary;
  const isPass = summary.overall_status === "compliant";
  const needsReview = summary.overall_status === "needs_review";
  const heading = isPass ? "Package Compliant" : needsReview ? "Review Required" : "Non-Compliance Detected";
  const statusColor = isPass ? "var(--success-border)" : needsReview ? "#d97706" : "var(--danger-border)";

  // Render Status
  document.getElementById("summaryCard").innerHTML = `
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <div>
        <h2 style="margin:0 0 4px 0; color: ${statusColor};">
          ${heading}
        </h2>
        <span style="font-size:14px; color:var(--text-muted);">
          ${summary.compliant} passed, ${summary.non_compliant} potential violations, ${summary.review_required || 0} require review (${summary.total_rules} checks)
        </span>
      </div>
      <span class="pill ${summary.overall_status}">${summary.overall_status.replace('_', ' ')}</span>
    </div>
    ${report.scope_note ? `<p class="scope-note">${escapeHtml(report.scope_note)}</p>` : ""}
  `;

  // Render Data
  const ext = report.extracted_data || {};
  document.getElementById("extractedDataGrid").innerHTML = `
    <div class="data-grid-item">
      <span class="data-grid-label">Declared MRP</span>
      <strong>${escapeHtml(ext.mrp || "Not Found")}</strong>
    </div>
    <div class="data-grid-item">
      <span class="data-grid-label">Declared Net Quantity</span>
      <strong>${escapeHtml(ext.net_quantity || "Not Found")}</strong>
    </div>
    <div class="data-grid-item" style="grid-column: span 2;">
      <span class="data-grid-label">Manufacturer / Packer</span>
      <strong>${escapeHtml(ext.manufacturer || "Not Found")}</strong>
    </div>
  `;

  // Render Rules (Failures first)
  const sortedFindings = [...report.findings].sort((a, b) => {
    if (a.status === "non_compliant" && b.status !== "non_compliant") return -1;
    if (a.status !== "non_compliant" && b.status === "non_compliant") return 1;
    return 0;
  });

  document.getElementById("findingsList").innerHTML = sortedFindings.map(f => `
    <div class="finding-item" style="border-left: 4px solid ${f.status === 'compliant' ? 'var(--success-border)' : f.status === 'review_required' ? '#d97706' : 'var(--danger-border)'}">
      <div class="finding-title">
        <span>${escapeHtml(f.rule_id)}${f.rule_number ? ` (${escapeHtml(f.rule_number)})` : ""}: ${escapeHtml(f.title)}</span>
        <span class="pill ${f.status}">${f.status.replace('_', ' ')}</span>
      </div>
      <div class="finding-reason">${escapeHtml(f.reason)}</div>
      ${f.matched_text ? `<div style="margin-top: 6px; font-size: 12px; color: #888;"><i>Evidence: "${escapeHtml(f.matched_text)}"</i></div>` : ""}
    </div>
  `).join("");
}

function showError(msg) {
  errorMessage.textContent = msg;
  errorMessage.classList.remove("hidden");
}

function escapeHtml(str) {
  const d = document.createElement("div");
  d.textContent = str == null ? "" : String(str);
  return d.innerHTML;
}