/**
 * BoardSetuHub — Multi-Medium Google Translate Loader
 * Supports English, Marathi, Hindi, Gujarati, Tamil, Telugu, Bengali, Kannada,
 * Malayalam, Punjabi, and Urdu while preserving `.notranslate` formulas & logos.
 */
(function () {
  "use strict";

  window.googleTranslateElementInit = function () {
    if (!window.google || !window.google.translate) return;
    new window.google.translate.TranslateElement(
      {
        pageLanguage: "en",
        includedLanguages: "en,mr,hi,gu,ta,te,bn,kn,ml,pa,ur",
        layout: window.google.translate.TranslateElement.InlineLayout.SIMPLE,
        autoDisplay: false
      },
      "bs_google_translate"
    );
  };

  function injectTranslateScript() {
    if (document.getElementById("bs-gt-script")) return;
    var s = document.createElement("script");
    s.id = "bs-gt-script";
    s.type = "text/javascript";
    s.async = true;
    s.src = "https://translate.google.com/translate_a/element.js?cb=googleTranslateElementInit";
    document.head.appendChild(s);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", injectTranslateScript);
  } else {
    injectTranslateScript();
  }
})();
