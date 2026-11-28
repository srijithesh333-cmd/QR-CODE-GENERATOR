// QRVerse Smart QR Engine
document.addEventListener("DOMContentLoaded", function () {
  let liveQrInstance = null;
  let lookupTimeout = null;

  const typePills = document.querySelectorAll(".type-pill");
  const qrTypeInput = document.getElementById("qr_type");
  const dynamicFields = document.getElementById("dynamic-fields");
  const idleState = document.getElementById("preview-idle-state");
  const transmittingState = document.getElementById("preview-transmitting-state");
  const livePreviewCanvas = document.getElementById("live-preview-target");
  const smartAlert = document.getElementById("exact-match-alert");
  const smartAlertText = document.getElementById("exact-match-text");
  const smartAlertAction = document.getElementById("exact-match-action");
  const generatorForm = document.getElementById("qr-generator-form");
  const outputPlaceholder = document.getElementById("output-placeholder");
  const outputResult = document.getElementById("output-result");
  const outputImg = document.getElementById("output-qr-img");
  const outputPayload = document.getElementById("output-payload-preview");
  const downloadBtn = document.getElementById("download-qr-btn");

  const fillColorInput = document.getElementById("fill_color");
  const backColorInput = document.getElementById("back_color");

  // Dynamic field definitions
  const fieldTemplates = {
    url: `
      <div class="form-group">
        <label class="form-label">Target Website URL</label>
        <input type="text" name="url" id="input_primary" class="form-control" placeholder="e.g. www.spotify.com or https://example.com" required autocomplete="off">
      </div>
    `,
    text: `
      <div class="form-group">
        <label class="form-label">Plain Text or Note</label>
        <textarea name="text" id="input_primary" class="form-control" rows="3" placeholder="Enter any text, code, message, or notes..." required></textarea>
      </div>
    `,
    wifi: `
      <div class="form-group">
        <label class="form-label">Network Name (SSID)</label>
        <input type="text" name="ssid" id="input_primary" class="form-control" placeholder="e.g. Campus_WiFi" required>
      </div>
      <div class="form-group">
        <label class="form-label">WiFi Password</label>
        <input type="text" name="wifi_password" id="input_wifi_pass" class="form-control" placeholder="Enter Wi-Fi password">
      </div>
      <div class="form-group">
        <label class="form-label">Security Protocol</label>
        <select name="wifi_security" id="input_wifi_sec" class="form-control">
          <option value="WPA" selected>WPA / WPA2 / WPA3</option>
          <option value="WEP">WEP</option>
          <option value="nopass">No Password (Open)</option>
        </select>
      </div>
    `,
    email: `
      <div class="form-group">
        <label class="form-label">Recipient Email</label>
        <input type="email" name="email" id="input_primary" class="form-control" placeholder="name@domain.com" required>
      </div>
      <div class="form-group">
        <label class="form-label">Subject (Optional)</label>
        <input type="text" name="email_subject" id="input_email_sub" class="form-control" placeholder="Meeting Inquiry">
      </div>
      <div class="form-group">
        <label class="form-label">Message Body (Optional)</label>
        <textarea name="email_body" id="input_email_body" class="form-control" rows="2" placeholder="Hello..."></textarea>
      </div>
    `,
    phone: `
      <div class="form-group">
        <label class="form-label">Phone Number</label>
        <input type="tel" name="phone" id="input_primary" class="form-control" placeholder="e.g. +91 9876543210" required>
      </div>
    `
  };

  // Switch QR Category Type
  function switchType(type) {
    if (qrTypeInput) qrTypeInput.value = type;
    typePills.forEach((p) => p.classList.toggle("active", p.dataset.type === type));
    if (dynamicFields && fieldTemplates[type]) {
      dynamicFields.innerHTML = fieldTemplates[type];
      attachInputListeners();
      updateLivePreview();
    }
  }

  typePills.forEach((pill) => {
    pill.addEventListener("click", () => switchType(pill.dataset.type));
  });

  // Calculate payload based on form inputs
  function calculateCurrentPayload() {
    const type = qrTypeInput ? qrTypeInput.value : "url";
    if (type === "url") {
      const val = document.getElementById("input_primary")?.value.trim() || "";
      if (!val) return "";
      return val.startsWith("http://") || val.startsWith("https://") ? val : "https://" + val;
    } else if (type === "text") {
      return document.getElementById("input_primary")?.value.trim() || "";
    } else if (type === "wifi") {
      const ssid = document.getElementById("input_primary")?.value.trim() || "";
      const pass = document.getElementById("input_wifi_pass")?.value.trim() || "";
      const sec = document.getElementById("input_wifi_sec")?.value || "WPA";
      if (!ssid) return "";
      return sec === "nopass" ? `WIFI:T:nopass;S:${ssid};;` : `WIFI:T:${sec};S:${ssid};P:${pass};;`;
    } else if (type === "email") {
      const email = document.getElementById("input_primary")?.value.trim() || "";
      const sub = document.getElementById("input_email_sub")?.value.trim() || "";
      const body = document.getElementById("input_email_body")?.value.trim() || "";
      if (!email) return "";
      return sub || body ? `mailto:${email}?subject=${encodeURIComponent(sub)}&body=${encodeURIComponent(body)}` : `mailto:${email}`;
    } else if (type === "phone") {
      const phone = document.getElementById("input_primary")?.value.trim() || "";
      return phone ? `tel:${phone}` : "";
    }
    return "";
  }

  // Update real-time live preview in center panel
  function updateLivePreview() {
    const payload = calculateCurrentPayload();
    const fillColor = fillColorInput?.value || "#000000";
    const backColor = backColorInput?.value || "#ffffff";

    if (!payload || payload.length === 0) {
      if (idleState) idleState.style.display = "block";
      if (transmittingState) transmittingState.style.display = "none";
      if (smartAlert) smartAlert.style.display = "none";
      return;
    }

    if (idleState) idleState.style.display = "none";
    if (transmittingState) transmittingState.style.display = "flex";

    // Instant client-side QR render
    if (livePreviewCanvas && window.QRCode) {
      livePreviewCanvas.innerHTML = "";
      try {
        liveQrInstance = new QRCode(livePreviewCanvas, {
          text: payload,
          width: 180,
          height: 180,
          colorDark: fillColor,
          colorLight: backColor,
          correctLevel: QRCode.CorrectLevel.M
        });
      } catch (err) {
        console.error("Live QR Render error:", err);
      }
    }

    // Trigger Smart Exact Match Lookup
    checkExactMatch(payload);
  }

  // Smart Lookup: checks if this exact URL or text was generated before
  function checkExactMatch(query) {
    clearTimeout(lookupTimeout);
    lookupTimeout = setTimeout(() => {
      if (!query || query.length < 3) {
        if (smartAlert) smartAlert.style.display = "none";
        return;
      }
      fetch(`/api/lookup?q=${encodeURIComponent(query)}`)
        .then((res) => res.json())
        .then((data) => {
          if (data.found && data.record) {
            if (smartAlert) {
              smartAlert.style.display = "flex";
              smartAlertText.innerHTML = `✨ <strong>Exact Match in Records:</strong> Created on ${data.record.created_at} (${data.record.qr_type.toUpperCase()})`;
              smartAlertAction.onclick = () => loadExistingRecord(data.record);
            }
          } else {
            if (smartAlert) smartAlert.style.display = "none";
          }
        })
        .catch(() => {});
    }, 350);
  }

  // Load existing exact record into Output
  function loadExistingRecord(rec) {
    if (outputPlaceholder) outputPlaceholder.style.display = "none";
    if (outputResult) outputResult.style.display = "flex";
    if (outputImg) outputImg.src = rec.image_url;
    if (outputPayload) outputPayload.textContent = rec.payload;
    if (downloadBtn) {
      downloadBtn.href = rec.image_url;
      downloadBtn.download = `exact_qr_${rec.qr_type}_${rec.id}.png`;
    }
    showToast("Exact QR code loaded from your records!", "info");
  }

  function attachInputListeners() {
    const inputs = document.querySelectorAll("#dynamic-fields input, #dynamic-fields textarea, #dynamic-fields select");
    inputs.forEach((input) => {
      input.addEventListener("input", updateLivePreview);
      input.addEventListener("change", updateLivePreview);
    });
  }

  if (fillColorInput) fillColorInput.addEventListener("input", updateLivePreview);
  if (backColorInput) backColorInput.addEventListener("input", updateLivePreview);

  // Form submission (AJAX for smooth, seamless generation)
  if (generatorForm) {
    generatorForm.addEventListener("submit", function (e) {
      e.preventDefault();
      const payload = calculateCurrentPayload();
      if (!payload) {
        alert("Please enter valid information to generate QR code.");
        return;
      }

      const submitBtn = generatorForm.querySelector("button[type='submit']");
      const origText = submitBtn.innerHTML;
      submitBtn.innerHTML = "Generating & Saving...";
      submitBtn.disabled = true;

      const formData = new FormData(generatorForm);
      const postData = Object.fromEntries(formData.entries());

      fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(postData)
      })
        .then((res) => res.json())
        .then((data) => {
          submitBtn.innerHTML = origText;
          submitBtn.disabled = false;

          if (data.success) {
            // Display Output
            if (outputPlaceholder) outputPlaceholder.style.display = "none";
            if (outputResult) outputResult.style.display = "flex";
            if (outputImg) outputImg.src = data.record.image_url;
            if (outputPayload) outputPayload.textContent = data.record.payload;
            if (downloadBtn) {
              downloadBtn.href = data.record.image_url;
              downloadBtn.download = `QRVerse_${data.record.qr_type}_${data.record.id}.png`;
            }

            // Update stats badge in navbar if present
            const navBadge = document.getElementById("nav-total-count");
            if (navBadge && data.stats) navBadge.textContent = data.stats.total_count;

            showToast("QR Code successfully generated and recorded!", "success");
          } else {
            alert(data.error || "Failed to generate QR code");
          }
        })
        .catch((err) => {
          submitBtn.innerHTML = origText;
          submitBtn.disabled = false;
          console.error(err);
          alert("Error generating QR code.");
        });
    });
  }

  // Initial attachments
  attachInputListeners();
  if (dynamicFields && dynamicFields.children.length === 0) {
    switchType("url");
  }

  // Toast helper
  function showToast(message, type = "success") {
    const toast = document.createElement("div");
    toast.className = `flash-message flash-${type}`;
    toast.style.position = "fixed";
    toast.style.bottom = "20px";
    toast.style.right = "20px";
    toast.style.zIndex = "9999";
    toast.style.boxShadow = "0 10px 25px rgba(0,0,0,0.5)";
    toast.innerHTML = message;
    document.body.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transition = "opacity 0.5s ease";
      setTimeout(() => toast.remove(), 500);
    }, 3500);
  }

  window.showToast = showToast;
});

// Modal inspection helper for Records & Dashboard
function openQrModal(imageUrl, payload, type, date) {
  const modal = document.getElementById("qr-view-modal");
  if (!modal) return;
  document.getElementById("modal-qr-img").src = imageUrl;
  document.getElementById("modal-qr-payload").textContent = payload;
  document.getElementById("modal-qr-type").textContent = type.toUpperCase();
  document.getElementById("modal-qr-date").textContent = date;
  document.getElementById("modal-download-btn").href = imageUrl;
  document.getElementById("modal-download-btn").download = `QR_${type}_record.png`;
  modal.style.display = "flex";
}

function closeQrModal() {
  const modal = document.getElementById("qr-view-modal");
  if (modal) modal.style.display = "none";
}

// Delete QR record via API
function deleteRecord(recordId, rowElementId) {
  if (!confirm("Are you sure you want to delete this QR record?")) return;
  fetch(`/api/delete/${recordId}`, { method: "POST" })
    .then((res) => res.json())
    .then((data) => {
      if (data.success) {
        const row = document.getElementById(rowElementId);
        if (row) row.remove();
        const countSpan = document.getElementById("records-total-count");
        if (countSpan && data.stats) countSpan.textContent = data.stats.total_count;
        const navBadge = document.getElementById("nav-total-count");
        if (navBadge && data.stats) navBadge.textContent = data.stats.total_count;
        if (window.showToast) window.showToast("Record deleted successfully.", "info");
      }
    });
}
