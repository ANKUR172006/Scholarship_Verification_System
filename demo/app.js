let baseData = [];

function clsToken(value) {
  return String(value || "")
    .replace(/\s+/g, "-")
    .replace(/[^A-Za-z0-9-]/g, "");
}

function list(items) {
  if (!items || items.length === 0) return "<div>None</div>";
  return `<ul>${items.map((x) => `<li>${x}</li>`).join("")}</ul>`;
}

async function loadDefaultData() {
  const preferred = ["./results.large.sample.json", "./results.sample.json"];
  for (const path of preferred) {
    const res = await fetch(path);
    if (res.ok) return res.json();
  }
  throw new Error("Failed to load demo results JSON");
}

function metricCard(label, value) {
  return `<div class="metric"><div class="label">${label}</div><div class="value">${value}</div></div>`;
}

function getViewData() {
  const risk = document.getElementById("riskFilter").value;
  const category = document.getElementById("categoryFilter").value;
  const sortBy = document.getElementById("sortBy").value;
  const query = document.getElementById("searchInput").value.trim().toLowerCase();
  let data = [...baseData];

  if (risk !== "all") data = data.filter((x) => x.risk_level === risk);
  if (category !== "all")
    data = data.filter((x) => String(x.extracted_summary?.category || "").toLowerCase() === category.toLowerCase());
  if (query) {
    data = data.filter((x) =>
      [x.student_name, x.student_id, x.application_id]
        .map((v) => String(v || "").toLowerCase())
        .some((v) => v.includes(query))
    );
  }

  if (sortBy === "risk_desc") data.sort((a, b) => b.risk_score - a.risk_score);
  if (sortBy === "risk_asc") data.sort((a, b) => a.risk_score - b.risk_score);
  if (sortBy === "status") data.sort((a, b) => String(a.status).localeCompare(String(b.status)));
  return data;
}

function renderMetrics(data) {
  const total = data.length;
  const eligible = data.filter((x) => x.status === "Eligible").length;
  const review = data.filter((x) => x.status === "Needs Review").length;
  const notEligible = data.filter((x) => x.status === "Not Eligible").length;
  const govVerified = data.filter((x) => x.government_verified).length;
  const avgRisk = Math.round(data.reduce((s, x) => s + x.risk_score, 0) / Math.max(total, 1));
  document.getElementById("metrics").innerHTML = [
    metricCard("Applicants", total),
    metricCard("Eligible", eligible),
    metricCard("Needs Review", review),
    metricCard("Not Eligible", notEligible),
    metricCard("Gov Verified", govVerified),
    metricCard("Avg Risk", `${avgRisk}%`),
  ].join("");
}

function riskBarClass(level) {
  if (level === "Low") return "p-low";
  if (level === "Medium") return "p-medium";
  return "p-high";
}

function renderCards(data) {
  if (!data.length) {
    document.getElementById("cards").innerHTML = "<div class='empty'>No applicants match selected filters.</div>";
    document.getElementById("visibleCount").textContent = "0 Records";
    return;
  }

  document.getElementById("visibleCount").textContent = `${data.length} Records`;
  document.getElementById("cards").innerHTML = data
    .map((x) => {
      const category = x.extracted_summary?.category || "-";
      const verification = x.digilocker_status || "Not Linked";
      const similarity = Math.round((x.similarity_score || 0) * 100);
      const previews = Array.isArray(x.document_preview_images) ? x.document_preview_images : [];
      const applicantImage = x.applicant_image || "";
      const initial = String(x.student_name || "A").trim().charAt(0).toUpperCase();
      return `
      <article class="card">
        <div class="row profile-row">
          ${
            applicantImage
              ? `<img class="applicant-photo" src="${applicantImage}" alt="applicant photo" />`
              : `<div class="applicant-photo placeholder">${initial}</div>`
          }
          <div>
            <div class="id">${x.application_id}</div>
            <div class="name">${x.student_name} (${x.student_id})</div>
          </div>
        </div>
        <div class="row">
          <span class="pill status-${clsToken(x.status)}">${x.status}</span>
          <span class="pill risk-${clsToken(x.risk_level)}">${x.risk_level} Risk</span>
          <span class="pill">Category: ${category}</span>
          ${
            x.government_verified
              ? "<span class='pill gov-badge'>Government Verified</span>"
              : "<span class='pill'>Verification Pending</span>"
          }
        </div>
        <div class="row">
          <div><strong>Scheme:</strong> ${x.scholarship_scheme}</div>
          <div><strong>Income:</strong> ${x.extracted_summary?.income_amount ?? "-"}</div>
          <div><strong>Academic %:</strong> ${x.extracted_summary?.academic_score ?? "-"}</div>
          <div><strong>DigiLocker:</strong> ${verification}</div>
          <div><strong>Similarity:</strong> ${similarity}%</div>
        </div>
        <div class="row">
          <div><strong>Risk Score:</strong> ${x.risk_score}%</div>
          <div class="progress"><div class="${riskBarClass(x.risk_level)}" style="width:${x.risk_score}%"></div></div>
        </div>
        <div class="cols">
          <div class="box">
            <h4>Document Previews</h4>
            <div class="preview-grid">
              ${
                previews.length
                  ? previews
                      .slice(0, 4)
                      .map((p) => `<img class="preview-img" src="${p}" alt="document preview" />`)
                      .join("")
                  : "<div>No previews</div>"
              }
            </div>
          </div>
          <div class="box">
            <h4>Risk Explanation</h4>
            ${list(x.risk_explanations)}
          </div>
          <div class="box">
            <h4>Fraud Alerts</h4>
            ${list([...(x.fraud_flags || []), ...(x.duplicate_flags || [])])}
          </div>
          <div class="box">
            <h4>Eligibility & Document Flags</h4>
            ${list([...(x.eligibility_flags || []), ...(x.document_flags || [])])}
          </div>
        </div>
        <div class="actions">
          <button class="btn btn-success" onclick="recordAction('${x.application_id}','APPROVE')">Approve</button>
          <button class="btn btn-warning" onclick="recordAction('${x.application_id}','SEND_FOR_REVIEW')">Send for Review</button>
          <button class="btn btn-outline" onclick="generateApplicantPdf('${x.application_id}')">Generate PDF</button>
        </div>
      </article>`;
    })
    .join("");
}

function refresh() {
  const data = getViewData();
  renderMetrics(data);
  renderCards(data);
}

function toCsvValue(value) {
  const s = String(value ?? "");
  if (s.includes(",") || s.includes('"') || s.includes("\n")) return `"${s.replace(/"/g, '""')}"`;
  return s;
}

function downloadFilteredCsv() {
  const data = getViewData();
  const rows = data.map((x) => ({
    application_id: x.application_id,
    student_id: x.student_id,
    student_name: x.student_name,
    category: x.extracted_summary?.category || "",
    income: x.extracted_summary?.income_amount || "",
    risk_score: x.risk_score,
    risk_level: x.risk_level,
    eligibility: x.status,
    verification_status: x.digilocker_status,
    government_verified: x.government_verified,
  }));
  const headers = Object.keys(rows[0] || {
    application_id: "",
    student_id: "",
    student_name: "",
    category: "",
    income: "",
    risk_score: "",
    risk_level: "",
    eligibility: "",
    verification_status: "",
    government_verified: "",
  });
  const csv = [headers.join(","), ...rows.map((r) => headers.map((h) => toCsvValue(r[h])).join(","))].join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "scholarship_filtered_export.csv";
  a.click();
  URL.revokeObjectURL(url);
}

function recordAction(applicationId, action) {
  const now = new Date().toISOString();
  const entry = { timestamp: now, application_id: applicationId, admin_action: action };
  const key = "auditTrailActions";
  const trail = JSON.parse(localStorage.getItem(key) || "[]");
  trail.push(entry);
  localStorage.setItem(key, JSON.stringify(trail));
  alert(`Action logged: ${action} for ${applicationId}`);
}

function generateApplicantPdf(applicationId) {
  const app = baseData.find((x) => x.application_id === applicationId);
  if (!app) return;
  const content = `
    <html><head><title>Applicant Report ${applicationId}</title>
    <style>
      body{font-family:Arial;padding:16px;} h1{color:#0B3D91;}
      .row{margin:6px 0;}
    </style></head><body>
      <h1>Scholarship Verification Report</h1>
      <div class="row"><b>Application:</b> ${app.application_id}</div>
      <div class="row"><b>Student:</b> ${app.student_name} (${app.student_id})</div>
      <div class="row"><b>Category:</b> ${app.extracted_summary?.category || "-"}</div>
      <div class="row"><b>Decision:</b> ${app.status}</div>
      <div class="row"><b>Risk:</b> ${app.risk_score}% (${app.risk_level})</div>
      <div class="row"><b>DigiLocker:</b> ${app.digilocker_status}</div>
      <div class="row"><b>Risk Explanation:</b><ul>${(app.risk_explanations || []).map((x) => `<li>${x}</li>`).join("")}</ul></div>
      <div class="row"><b>Audit Timestamp:</b> ${new Date().toISOString()}</div>
      <script>window.print();</script>
    </body></html>`;
  const w = window.open("", "_blank");
  if (!w) return;
  w.document.write(content);
  w.document.close();
}

function bindEvents() {
  ["riskFilter", "categoryFilter", "sortBy", "searchInput"].forEach((id) => {
    document.getElementById(id).addEventListener("input", refresh);
  });
  document.getElementById("downloadCsvBtn").addEventListener("click", downloadFilteredCsv);

  document.getElementById("fileInput").addEventListener("change", async (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    const text = await file.text();
    const parsed = JSON.parse(text);
    if (!Array.isArray(parsed)) throw new Error("Uploaded JSON must be an array of result records.");
    baseData = parsed;
    refresh();
  });
}

window.recordAction = recordAction;
window.generateApplicantPdf = generateApplicantPdf;

loadDefaultData()
  .then((data) => {
    baseData = data;
    bindEvents();
    refresh();
  })
  .catch((e) => {
    document.body.innerHTML = `<pre style="padding:20px">${e.message}</pre>`;
  });
