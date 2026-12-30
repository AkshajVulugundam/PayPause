/* Guardian page logic. Two answers only: there is no OK or approve button.
 * Project path: frontend/safety/guardian.js   Owner: Member 2 */
"use strict";
(() => {
  const TEXT = {
    en: {
      title: "Someone you know asks you to check a payment",
      payee: "Recipient", amount: "Amount",
      advice: "Contact them directly. Do not approve or transfer money on their behalf.",
      talk: "Talk to me", cannot: "I cannot verify this",
      TALK_TO_ME: "Sent: they are asked to talk to you. Please call them now.",
      CANNOT_VERIFY: "Sent: you cannot verify this payment.",
      EXPIRED: "This request has expired. Please call them directly.",
      error: "This request could not be opened or answered."
    },
    hi: {
      title: "आपके परिचित आपसे एक भुगतान की जाँच करने को कह रहे हैं",
      payee: "प्राप्तकर्ता", amount: "राशि",
      advice: "उनसे सीधे संपर्क करें। उनकी ओर से पैसे न भेजें और न ही मंज़ूरी दें।",
      talk: "मुझसे बात करो", cannot: "मैं इसकी पुष्टि नहीं कर सकता/सकती",
      TALK_TO_ME: "भेज दिया: उनसे आपसे बात करने को कहा गया है। कृपया अभी उन्हें कॉल करें।",
      CANNOT_VERIFY: "भेज दिया: आप इस भुगतान की पुष्टि नहीं कर सकते।",
      EXPIRED: "इस अनुरोध का समय खत्म हो गया है। कृपया उन्हें सीधे कॉल करें।",
      error: "यह अनुरोध खुल नहीं सका या इसका जवाब नहीं भेजा जा सका।"
    },
    te: {
      title: "మీకు తెలిసిన వ్యక్తి ఒక చెల్లింపును పరిశీలించమని కోరుతున్నారు",
      payee: "స్వీకర్త", amount: "మొత్తం",
      advice: "వారిని నేరుగా సంప్రదించండి. వారి తరఫున డబ్బు పంపవద్దు, ఆమోదించవద్దు.",
      talk: "నాతో మాట్లాడండి", cannot: "నేను దీన్ని నిర్ధారించలేను",
      TALK_TO_ME: "పంపబడింది: మీతో మాట్లాడమని వారికి తెలిపాము. దయచేసి ఇప్పుడే వారికి కాల్ చేయండి.",
      CANNOT_VERIFY: "పంపబడింది: మీరు ఈ చెల్లింపును నిర్ధారించలేరు.",
      EXPIRED: "ఈ అభ్యర్థన గడువు ముగిసింది. దయచేసి వారికి నేరుగా కాల్ చేయండి.",
      error: "ఈ అభ్యర్థనను తెరవలేకపోయాము లేదా సమాధానం పంపలేకపోయాము."
    }
  };
  const $ = (id) => document.getElementById(id);
  const path = "/v1/guardian-requests/" + encodeURIComponent(location.hash.slice(1));
  let language = "en";
  let request = null;
  let failed = false;

  const NAMES = { en: "English", hi: "हिन्दी", te: "తెలుగు" };
  const ORDER = Object.keys(NAMES);
  const next = () => ORDER[(ORDER.indexOf(language) + 1) % ORDER.length];

  function draw() {
    const t = TEXT[language];
    document.documentElement.lang = language;
    $("lang").textContent = NAMES[next()];  // the button shows what comes next
    $("title").textContent = t.title;
    $("advice").textContent = t.advice;
    $("talk").textContent = t.talk;
    $("cannot").textContent = t.cannot;
    const amount = request && request.amount !== null ? ` · ${t.amount}: ₹${request.amount}` : "";
    $("details").textContent = request ? `${t.payee}: ${request.masked_payee}${amount}` : "";
    const open = request !== null && request.state === "PENDING";
    $("talk").hidden = $("cannot").hidden = !open;
    $("status").textContent = failed ? t.error : request && !open ? t[request.state] : "";
  }

  async function call(url, options) {
    const response = await fetch(url, options);
    if (!response.ok) throw new Error("request failed");
    return response.json();
  }

  async function load() {
    try { request = await call(path); failed = false; }
    catch { failed = true; }
    draw();
  }

  async function answer(action) {
    $("talk").disabled = $("cannot").disabled = true;
    try {
      await call(path + "/answer", { method: "POST",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action }) });
      await load();
    } catch {
      await load();  // it may have expired or been answered already
      if (request && request.state === "PENDING") { failed = true; draw(); }
    }
    $("talk").disabled = $("cannot").disabled = false;
  }

  $("talk").addEventListener("click", () => answer("TALK_TO_ME"));
  $("cannot").addEventListener("click", () => answer("CANNOT_VERIFY"));
  $("lang").addEventListener("click", () => { language = next(); draw(); });
  draw();
  load();
})();
