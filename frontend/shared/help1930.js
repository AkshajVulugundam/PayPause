/* Emergency Cyber Help box: 1930 and the official cybercrime portal.
 *
 * Project path: frontend/shared/help1930.js
 * Owner: Member 2 (Workstream B)
 *
 * Use:  <div data-help1930></div>
 *       <script src="../shared/help1930.js"></script>
 *
 * The text is kept inside this file so it shows even if the server is down.
 */
(function () {
  "use strict";

  const PORTAL = "https://cybercrime.gov.in/";

  const TEXT = {
    en: {
      title: "Emergency Cyber Help", call: "Call 1930", portal: "Open cybercrime portal",
      copy: "Copy number", copied: "Copied", failed: "Could not copy. The number is 1930.",
      steps: ["Call 1930 quickly.", "Contact your bank through its official number or app.",
              "Keep the transaction ID, screenshots and messages."],
      note: "Recovery of money is not guaranteed."
    },
    hi: {
      title: "आपातकालीन साइबर सहायता", call: "1930 पर कॉल करें", portal: "साइबर अपराध पोर्टल खोलें",
      copy: "नंबर कॉपी करें", copied: "कॉपी हो गया", failed: "कॉपी नहीं हो सका। नंबर 1930 है।",
      steps: ["जल्दी 1930 पर कॉल करें।", "आधिकारिक नंबर या ऐप से अपने बैंक से संपर्क करें।",
              "ट्रांज़ैक्शन आईडी, स्क्रीनशॉट और संदेश संभालकर रखें।"],
      note: "पैसे वापस मिलने की कोई गारंटी नहीं है।"
    },
    te: {
      title: "అత్యవసర సైబర్ సహాయం", call: "1930కి కాల్ చేయండి", portal: "సైబర్ క్రైమ్ పోర్టల్ తెరవండి",
      copy: "నంబర్ కాపీ చేయండి", copied: "కాపీ అయింది", failed: "కాపీ కాలేదు. నంబర్ 1930.",
      steps: ["వెంటనే 1930కి కాల్ చేయండి.", "అధికారిక నంబర్ లేదా యాప్ ద్వారా మీ బ్యాంక్‌ను సంప్రదించండి.",
              "ట్రాన్సాక్షన్ ఐడీ, స్క్రీన్‌షాట్‌లు, సందేశాలు భద్రంగా ఉంచండి."],
      note: "డబ్బు తిరిగి వస్తుందని హామీ లేదు."
    }
  };

  function add(parent, tag, text) {
    const element = document.createElement(tag);
    if (text) element.textContent = text;  // textContent never runs HTML
    parent.appendChild(element);
    return element;
  }

  function render(box, language) {
    const code = (language || document.documentElement.lang || "en").slice(0, 2);
    const t = TEXT[code] || TEXT.en;
    box.textContent = "";  // clear, so switching language does not duplicate
    box.setAttribute("role", "region");
    box.setAttribute("aria-label", t.title);
    box.lang = TEXT[code] ? code : "en";
    box.style.cssText = "border:2px solid #b00020;border-radius:8px;padding:12px;" +
                        "margin:12px 0;background:#fff;color:#111";

    add(box, "strong", t.title);
    const list = add(box, "ol");
    t.steps.forEach(function (step) { add(list, "li", step); });

    const row = add(box, "p");
    row.style.cssText = "display:flex;flex-wrap:wrap;gap:12px;align-items:center";
    add(row, "a", t.call).href = "tel:1930";
    const portal = add(row, "a", t.portal);
    portal.href = PORTAL;
    portal.target = "_blank";
    portal.rel = "noopener noreferrer";

    const button = add(row, "button", t.copy);
    button.type = "button";
    const status = add(box, "div");
    status.setAttribute("aria-live", "polite");  // read aloud by screen readers
    button.addEventListener("click", function () {
      if (!navigator.clipboard) { status.textContent = t.failed; return; }
      navigator.clipboard.writeText("1930").then(
        function () { status.textContent = t.copied; },
        function () { status.textContent = t.failed; });
    });

    add(box, "small", t.note);
  }

  function renderAll(language) {
    document.querySelectorAll("[data-help1930]").forEach(function (box) {
      render(box, language);
    });
  }

  window.PayPause = window.PayPause || {};
  window.PayPause.renderHelp1930 = renderAll;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { renderAll(); });
  } else {
    renderAll();
  }
})();