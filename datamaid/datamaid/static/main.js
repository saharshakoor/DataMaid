/**
 * DataMaid · main.js
 * ====================
 * Handles:
 *  - File drag & drop + input
 *  - Form submission via fetch() (no page reload)
 *  - Rendering results dynamically into the DOM
 */

// ── Element References ───────────────────────────────────────────────────────
const dropZone     = document.getElementById("drop-zone");
const fileInput    = document.getElementById("file-input");
const fileChosen   = document.getElementById("file-chosen");
const fileNameDisp = document.getElementById("file-name-display");
const submitBtn    = document.getElementById("submit-btn");
const loader       = document.getElementById("loader");
const errorBanner  = document.getElementById("error-banner");
const errorMsg     = document.getElementById("error-msg");
const results      = document.getElementById("results");
const form         = document.getElementById("upload-form");


// ── Drag & Drop ──────────────────────────────────────────────────────────────

// Clicking the drop zone triggers the hidden file input
dropZone.addEventListener("click", () => fileInput.click());

dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();               // allow drop
  dropZone.classList.add("drag-over");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("drag-over");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("drag-over");
  const file = e.dataTransfer.files[0];
  if (file) setFile(file);
});

// When user picks via the file browser
fileInput.addEventListener("change", () => {
  if (fileInput.files[0]) setFile(fileInput.files[0]);
});

/**
 * Display the chosen filename and enable the submit button.
 * Also manually inject the file into the hidden input (for drag-drop case).
 */
function setFile(file) {
  if (!file.name.endsWith(".csv")) {
    showError("Only CSV files are supported.");
    return;
  }
  // For drag-drop: create a DataTransfer to set file on the input
  const dt = new DataTransfer();
  dt.items.add(file);
  fileInput.files = dt.files;

  fileNameDisp.textContent = file.name;
  fileChosen.style.display = "flex";
  document.querySelector(".drop-content").style.display = "none";
  submitBtn.disabled = false;
  hideError();
}


// ── Form Submission ──────────────────────────────────────────────────────────

form.addEventListener("submit", async (e) => {
  e.preventDefault();   // stop default browser form submit

  // Show loader, hide previous results
  loader.style.display  = "block";
  results.style.display = "none";
  hideError();
  submitBtn.disabled = true;

  // Build multipart/form-data payload
  const formData = new FormData(form);

  try {
    const response = await fetch("/clean", {
      method: "POST",
      body: formData,
    });

    const text = await response.text();
    let data;
    try {
      data = JSON.parse(text);
    } catch (jsonErr) {
      throw new Error(`Server returned invalid JSON (${response.status}): ${text}`);
    }

    loader.style.display = "none";

    if (!response.ok) {
      showError(data.error || `Server error: ${response.status}`);
      return;
    }

    if (data.error) {
      showError(data.error);
      return;
    }

    renderResults(data);

  } catch (err) {
    loader.style.display = "none";
    showError(err.message || "Network error — is the Flask server running?");
  } finally {
    submitBtn.disabled = false;
  }
});


// ── Render Results ───────────────────────────────────────────────────────────

/**
 * Takes the JSON response from Flask and builds all the UI panels.
 */
function renderResults(data) {
  const { description, cleaning_log, preview, download_file } = data;

  // ── 1. Stats Cards ─────────────────────────────────────────────────────────
  const statsGrid = document.getElementById("stats-grid");
  statsGrid.innerHTML = "";

  const stats = [
    { label: "Rows",        value: description.total_rows },
    { label: "Columns",     value: description.total_cols },
    { label: "Completeness",value: description.completeness + "%" },
    { label: "Missing",     value: description.total_missing },
    { label: "Numeric Cols",value: description.numeric_cols },
    { label: "Text Cols",   value: description.text_cols },
  ];

  stats.forEach(({ label, value }) => {
    statsGrid.innerHTML += `
      <div class="stat-card">
        <div class="stat-value">${value}</div>
        <div class="stat-label">${label}</div>
      </div>`;
  });

  // ── 2. Cleaning Log ────────────────────────────────────────────────────────
  const cleanLog = document.getElementById("clean-log");
  cleanLog.innerHTML = cleaning_log
    .map((msg) => `<li>${escapeHtml(msg)}</li>`)
    .join("");

  // ── 3. Column Overview ─────────────────────────────────────────────────────
  const colList = document.getElementById("col-list");
  colList.innerHTML = description.columns
    .map((col) => {
      const isNumeric = ["int64","float64","int32","float32"].some(t => col.dtype.includes(t.replace("64","").replace("32","")));
      const badgeClass = col.dtype.includes("int") || col.dtype.includes("float") ? "numeric" : "";
      const extra = col.mean
        ? `μ ${col.mean}`
        : col.top_value
        ? `top: ${escapeHtml(col.top_value)}`
        : "";
      return `
        <div class="col-item">
          <span class="col-name">${escapeHtml(col.name)}</span>
          <span class="col-meta">${extra}</span>
          <span class="dtype-badge ${badgeClass}">${col.dtype}</span>
        </div>`;
    })
    .join("");

  // ── 4. Preview Table ───────────────────────────────────────────────────────
  // Flask already gave us an HTML table string via df.to_html()
  document.getElementById("preview-table").innerHTML = preview;
  // Apply our CSS class manually since Flask's to_html classes parameter adds it
  const table = document.querySelector(".preview-table");
  if (table) table.style.cssText = ""; // style is in CSS

  // ── 5. Download Link ───────────────────────────────────────────────────────
  document.getElementById("download-btn").href = `/download/${download_file}`;

  // ── Show results section ───────────────────────────────────────────────────
  results.style.display = "block";
  results.scrollIntoView({ behavior: "smooth", block: "start" });
}


// ── Helpers ──────────────────────────────────────────────────────────────────

function showError(msg) {
  errorMsg.textContent = msg;
  errorBanner.style.display = "flex";
}

function hideError() {
  errorBanner.style.display = "none";
}

/** Prevent XSS when inserting user-controlled strings into innerHTML */
function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
