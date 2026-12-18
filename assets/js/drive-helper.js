/**
 * BoardSetuHub — Google Drive Preview & Direct Download Card Engine
 * Extracts a Google Drive File ID from any share link or raw ID and hydrates
 * `.bs-drive-card` elements into clean, mobile-friendly student action cards.
 */
(function () {
  "use strict";

  function extractDriveId(input) {
    if (!input) return "";
    var str = String(input).trim();
    if (/^[a-zA-Z0-9_-]{20,}$/.test(str)) return str;

    var patterns = [
      /\/file\/d\/([a-zA-Z0-9_-]+)/,
      /\/d\/([a-zA-Z0-9_-]+)/,
      /[?&]id=([a-zA-Z0-9_-]+)/
    ];
    for (var i = 0; i < patterns.length; i++) {
      var m = str.match(patterns[i]);
      if (m && m[1]) return m[1];
    }
    return "";
  }

  function buildPreviewUrl(fileId) {
    return "https://drive.google.com/file/d/" + encodeURIComponent(fileId) + "/preview";
  }

  function buildDownloadUrl(fileId) {
    return "https://drive.google.com/uc?export=download&id=" + encodeURIComponent(fileId);
  }

  function ensureModal() {
    var existing = document.getElementById("bs-pdf-modal");
    if (existing) return existing;

    var modal = document.createElement("div");
    modal.id = "bs-pdf-modal";
    modal.className = "bs-modal";
    modal.setAttribute("aria-hidden", "true");
    modal.innerHTML =
      '<div class="bs-modal-backdrop" data-close="1"></div>' +
      '<div class="bs-modal-dialog" role="dialog" aria-modal="true">' +
      '  <div class="bs-modal-head">' +
      '    <strong id="bs-modal-title" class="notranslate">PDF Preview</strong>' +
      '    <div class="bs-modal-actions">' +
      '      <a id="bs-modal-dl" class="bs-btn bs-btn-gold" target="_blank" rel="noopener">Download PDF</a>' +
      '      <button type="button" class="bs-modal-close" data-close="1" aria-label="Close">&times;</button>' +
      "    </div>" +
      "  </div>" +
      '  <iframe id="bs-modal-frame" title="PDF Preview" loading="lazy"></iframe>' +
      "</div>";

    modal.addEventListener("click", function (e) {
      if (e.target && e.target.getAttribute("data-close") === "1") {
        modal.classList.remove("is-open");
        modal.setAttribute("aria-hidden", "true");
        var frame = document.getElementById("bs-modal-frame");
        if (frame) frame.src = "about:blank";
      }
    });

    document.body.appendChild(modal);
    return modal;
  }

  function openPreview(title, fileId) {
    var modal = ensureModal();
    var titleEl = document.getElementById("bs-modal-title");
    var frame = document.getElementById("bs-modal-frame");
    var dl = document.getElementById("bs-modal-dl");
    if (titleEl) titleEl.textContent = title || "PDF Preview";
    if (frame) frame.src = buildPreviewUrl(fileId);
    if (dl) dl.href = buildDownloadUrl(fileId);
    modal.classList.add("is-open");
    modal.setAttribute("aria-hidden", "false");
  }

  function hydrateDriveCards() {
    var cards = document.querySelectorAll(".bs-drive-card");
    for (var i = 0; i < cards.length; i++) {
      var card = cards[i];
      if (card.getAttribute("data-hydrated") === "1") continue;

      var raw = card.getAttribute("data-drive-id") || card.getAttribute("data-drive-url") || "";
      var fileId = extractDriveId(raw);
      var title = card.getAttribute("data-title") || "Study Material PDF";
      var meta = card.getAttribute("data-meta") || "PDF • Free Student Resource";
      var badge = card.getAttribute("data-badge") || "PDF";

      card.setAttribute("data-hydrated", "1");

      if (!fileId) {
        card.innerHTML =
          '<div class="bs-drive-info">' +
          '  <span class="bs-badge">' + badge + "</span>" +
          "  <div><h4>" + title + "</h4><p>" + meta + " (Drive link pending)</p></div>" +
          "</div>";
        continue;
      }

      var previewUrl = buildPreviewUrl(fileId);
      var downloadUrl = buildDownloadUrl(fileId);

      card.innerHTML =
        '<div class="bs-drive-info">' +
        '  <span class="bs-badge notranslate">' + badge + "</span>" +
        '  <div><h4>' + title + "</h4><p>" + meta + "</p></div>" +
        "</div>" +
        '<div class="bs-drive-actions">' +
        '  <button type="button" class="bs-btn bs-btn-outline bs-preview-btn">Read Online</button>' +
        '  <a class="bs-btn bs-btn-primary" href="' + downloadUrl + '" target="_blank" rel="noopener">Download PDF</a>' +
        '  <a class="bs-btn bs-btn-ghost" href="' + previewUrl + '" target="_blank" rel="noopener" title="Open in Google Drive">Open Tab</a>' +
        "</div>";

      (function (btn, t, fid) {
        if (btn) {
          btn.addEventListener("click", function () {
            openPreview(t, fid);
          });
        }
      })(card.querySelector(".bs-preview-btn"), title, fileId);
    }
  }

  window.BoardSetuDrive = {
    extractDriveId: extractDriveId,
    buildPreviewUrl: buildPreviewUrl,
    buildDownloadUrl: buildDownloadUrl,
    hydrate: hydrateDriveCards
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", hydrateDriveCards);
  } else {
    hydrateDriveCards();
  }
})();
