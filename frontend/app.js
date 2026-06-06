const API = "http://127.0.0.1:5000/api";
let analysisResult = null;

// ─── Helpers ───────────────────────────────────────────────
function showLoading(msg) {
    document.getElementById("loading").classList.remove("hidden");
    document.getElementById("loading-msg").textContent = msg;
}

function hideLoading() {
    document.getElementById("loading").classList.add("hidden");
}

function isImageFile(file) {
    return ["png", "jpg", "jpeg", "bmp", "tif", "tiff"]
        .includes(file.name.split(".").pop().toLowerCase());
}

// ─── Step 1: Analyze ───────────────────────────────────────
document.getElementById("analyze-btn").addEventListener("click", async () => {
    const keys = ["ir", "nmr", "ms", "uvvis"];
    const formData = new FormData();
    let hasData = false;

    for (const key of keys) {
        const file = document.getElementById(`${key}-file`).files[0];
        const text = document.getElementById(`${key}-text`).value.trim();

        if (file) {
            formData.append(key, file, file.name);
            hasData = true;
        } else if (text) {
            const blob = new Blob([text], { type: "text/plain" });
            formData.append(key, blob, "pasted.csv");
            hasData = true;
        }
    }

    if (!hasData) {
        alert("Please upload or paste at least one spectrum.");
        return;
    }

    showLoading("Detecting peaks and analyzing spectra with AI...");

    try {
        const res = await fetch(`${API}/analyze`, {
            method: "POST",
            body: formData
        });

        if (!res.ok) {
            const err = await res.json();
            hideLoading();
            alert("Server error: " + (err.error || res.statusText));
            return;
        }

        const data = await res.json();
        hideLoading();
        analysisResult = data;
        renderAnalysis(data);

    } catch (err) {
        hideLoading();
        console.error("Fetch error:", err);
        alert("Could not connect to server.\n\nMake sure:\n1. Terminal shows 'Running on http://127.0.0.1:5000'\n2. You did not close the server terminal");
    }
});

// ─── Render Analysis ───────────────────────────────────────
function renderAnalysis(data) {
    const resultsDiv = document.getElementById("spectra-results");
    resultsDiv.innerHTML = "";

    for (const spectrum of data.spectra_analyses) {
        const card = document.createElement("div");
        card.className = "spectrum-card";
        card.innerHTML = `
      <h3>${spectrum.spectrum_type} Spectrum</h3>
      <p class="summary">${spectrum.summary}</p>
      <h4>Detected Peaks & Assignments</h4>
      ${spectrum.assignments.length === 0
                ? `<p style="color:#64748b;font-size:0.9rem;">No assignments found.</p>`
                : spectrum.assignments.map(a => `
          <div class="assignment">
            <div class="peak-badge">${a.peak.label}</div>
            <div class="assignment-details">
              <strong>${a.functional_group}</strong> — ${a.bond_vibration}
              <div class="reasoning">💡 ${a.reasoning}</div>
              <div class="confidence">Confidence: ${Math.round(a.confidence * 100)}%</div>
            </div>
          </div>
        `).join("")}
    `;
        resultsDiv.appendChild(card);
    }

    document.getElementById("compound-class").innerHTML =
        `<strong>Suggested class:</strong> ${data.suggested_compound_class}`;
    document.getElementById("combined-evidence").textContent = data.combined_evidence;

    const groupsDiv = document.getElementById("key-groups");
    groupsDiv.innerHTML = data.key_functional_groups
        .map(g => `<span class="group-tag">${g}</span>`).join(" ");

    document.getElementById("step-analysis").classList.remove("hidden");
    document.getElementById("step-analysis").scrollIntoView({ behavior: "smooth" });
}

// ─── Step 4: Predict Structures ────────────────────────────
document.getElementById("predict-btn").addEventListener("click", async () => {
    if (!analysisResult) {
        alert("Please run analysis first.");
        return;
    }

    showLoading("Predicting molecular structures...");

    try {
        const res = await fetch(`${API}/predict-structure`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ analysis_result: analysisResult })
        });

        const data = await res.json();
        hideLoading();

        if (data.error) { alert("Error: " + data.error); return; }
        renderStructures(data);

    } catch (err) {
        hideLoading();
        console.error(err);
        alert("Could not connect to server.");
    }
});

// ─── Render Structures ─────────────────────────────────────
function renderStructures(data) {
    document.getElementById("overall-reasoning").textContent = data.overall_reasoning;

    const grid = document.getElementById("candidates-grid");
    grid.innerHTML = "";

    data.candidates.forEach((candidate, index) => {
        const safeId = "mol_" + index;
        const card = document.createElement("div");
        card.className = "candidate-card";
        card.innerHTML = `
      <h3>${candidate.name}</h3>
      <p class="iupac">${candidate.iupac_name || ""}</p>
      <div class="mol-info">
        <span>Formula: <strong>${candidate.molecular_formula}</strong></span>
        <span>MW: <strong>${candidate.molecular_weight} g/mol</strong></span>
        <span>Match: <strong>${Math.round(candidate.confidence * 100)}%</strong></span>
      </div>
      <div class="smiles-box">SMILES: <code>${candidate.smiles}</code></div>
      <div class="reasoning">💡 ${candidate.reasoning}</div>
      <div class="matching-features">
        ${candidate.matching_features.map(f => `<span class="feature-tag">✓ ${f}</span>`).join("")}
      </div>
      <div class="mol-image" id="${safeId}">
        <button class="img-btn" data-smiles="${candidate.smiles}" data-name="${candidate.name}" data-target="${safeId}">
          Generate Structure Image
        </button>
      </div>
    `;
        grid.appendChild(card);
    });

    // Attach image button events
    grid.querySelectorAll(".img-btn").forEach(btn => {
        btn.addEventListener("click", async () => {
            const smiles = btn.dataset.smiles;
            const name = btn.dataset.name;
            const targetId = btn.dataset.target;
            btn.textContent = "Generating...";
            btn.disabled = true;

            try {
                const res = await fetch(`${API}/generate-image`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ smiles, molecule_name: name })
                });

                const data = await res.json();
                const container = document.getElementById(targetId);

                if (data.b64_json) {
                    container.innerHTML = `<img src="data:image/png;base64,${data.b64_json}" alt="${name}" />`;
                } else {
                    container.innerHTML = `<p style="color:#f87171">Failed: ${data.error}</p>`;
                }
            } catch {
                btn.textContent = "Retry";
                btn.disabled = false;
            }
        });
    });

    document.getElementById("step-structures").classList.remove("hidden");
    document.getElementById("step-structures").scrollIntoView({ behavior: "smooth" });
}