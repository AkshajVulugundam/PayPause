/* Emergency override on the warning screen.
 *
 * Project path: frontend/safety/safety.js
 * Owner: Member 2 (Workstream B)
 *
 * Uses Member 1's window.PayPause: onWarning, api, slot, language.
 */
"use strict";
(() => {
  const PayPause = window.PayPause;

  const sheet = document.createElement("link");
  sheet.rel = "stylesheet";
  sheet.href = "safety/safety.css";
  document.head.append(sheet);

  const TEXT = {
    en: {
      open: "Emergency override: I still want to pay",
      title: "Emergency override",
      intro: "This records a request only. Your payment provider decides. Tick each box yourself.",
      verified_recipient: "I initiated this payment and independently verified the recipient.",
      understood_risk: "I understand the fraud warning and the potential risk of proceeding.",
      terms: "Terms version 2026-12-v1",
      submit: "Record my request",
      check: "If anyone is rushing you or telling you what to press, stop and cancel.",
      confirm: "Send for authorization",
      cancel: "Cancel this request",
      demo: "Demo console: pretend to be the payment provider.",
      success: "Success", decline: "Decline", pending: "Pending",
      demoOff: "The demo console is off on this server.",
      repeated: "You have made several override requests today. Stop and check with someone you trust.",
      DRAFT: "Not submitted yet.",
      REQUEST_RECORDED: "Request recorded. Nothing has been paid.",
      AWAITING_AUTHORIZATION: "Awaiting authorization. Nothing has been paid yet.",
      COMPLETED: "Payment completed (simulated): the provider reported success.",
      DECLINED: "The provider declined. Nothing was paid.",
      CANCELLED: "Request cancelled. Nothing was paid."
    },
    hi: {
      open: "आपातकालीन ओवरराइड: मैं फिर भी भुगतान करना चाहता/चाहती हूँ",
      title: "आपातकालीन ओवरराइड",
      intro: "इससे केवल अनुरोध दर्ज होता है। फ़ैसला आपका पेमेंट प्रोवाइडर करता है। हर बॉक्स खुद टिक करें।",
      verified_recipient: "यह भुगतान मैंने शुरू किया है और प्राप्तकर्ता की खुद अलग से जाँच की है।",
      understood_risk: "मैं धोखाधड़ी की चेतावनी और आगे बढ़ने के संभावित जोखिम को समझता/समझती हूँ।",
      terms: "शर्तों का संस्करण 2026-12-v1",
      submit: "मेरा अनुरोध दर्ज करें",
      check: "अगर कोई आपसे जल्दी करवा रहा है या बता रहा है कि क्या दबाना है, तो रुकें और रद्द करें।",
      confirm: "अनुमति के लिए भेजें",
      cancel: "यह अनुरोध रद्द करें",
      demo: "डेमो कंसोल: पेमेंट प्रोवाइडर बनकर जवाब दें।",
      success: "सफल", decline: "अस्वीकार", pending: "लंबित",
      demoOff: "इस सर्वर पर डेमो कंसोल बंद है।",
      repeated: "आज आपने कई ओवरराइड अनुरोध किए हैं। रुकें और किसी भरोसेमंद व्यक्ति से पूछें।",
      DRAFT: "अभी जमा नहीं किया गया।",
      REQUEST_RECORDED: "अनुरोध दर्ज हुआ। कोई भुगतान नहीं हुआ है।",
      AWAITING_AUTHORIZATION: "अनुमति का इंतज़ार है। अभी कोई भुगतान नहीं हुआ है।",
      COMPLETED: "भुगतान पूरा हुआ (सिमुलेशन): प्रोवाइडर ने सफलता बताई।",
      DECLINED: "प्रोवाइडर ने अस्वीकार किया। कोई भुगतान नहीं हुआ।",
      CANCELLED: "अनुरोध रद्द हुआ। कोई भुगतान नहीं हुआ।"
    },
    te: {
      open: "అత్యవసర ఓవర్‌రైడ్: నేను ఇంకా చెల్లించాలనుకుంటున్నాను",
      title: "అత్యవసర ఓవర్‌రైడ్",
      intro: "ఇది అభ్యర్థనను మాత్రమే నమోదు చేస్తుంది. నిర్ణయం మీ పేమెంట్ ప్రొవైడర్‌ది. ప్రతి బాక్స్‌ను మీరే టిక్ చేయండి.",
      verified_recipient: "ఈ చెల్లింపును నేనే ప్రారంభించాను, స్వీకర్తను విడిగా నిర్ధారించుకున్నాను.",
      understood_risk: "మోసం హెచ్చరికను, ముందుకు వెళ్లడంలో ఉన్న ప్రమాదాన్ని నేను అర్థం చేసుకున్నాను.",
      terms: "నిబంధనల వెర్షన్ 2026-12-v1",
      submit: "నా అభ్యర్థనను నమోదు చేయండి",
      check: "ఎవరైనా మిమ్మల్ని తొందరపెడుతున్నా లేదా ఏం నొక్కాలో చెబుతున్నా, ఆగి రద్దు చేయండి.",
      confirm: "అనుమతి కోసం పంపండి",
      cancel: "ఈ అభ్యర్థనను రద్దు చేయండి",
      demo: "డెమో కన్సోల్: పేమెంట్ ప్రొవైడర్‌లా సమాధానం ఇవ్వండి.",
      success: "విజయం", decline: "తిరస్కరణ", pending: "పెండింగ్",
      demoOff: "ఈ సర్వర్‌లో డెమో కన్సోల్ ఆఫ్‌లో ఉంది.",
      repeated: "ఈరోజు మీరు అనేక ఓవర్‌రైడ్ అభ్యర్థనలు చేశారు. ఆగి, మీరు నమ్మే వ్యక్తిని అడగండి.",
      DRAFT: "ఇంకా సమర్పించలేదు.",
      REQUEST_RECORDED: "అభ్యర్థన నమోదైంది. ఏ చెల్లింపు జరగలేదు.",
      AWAITING_AUTHORIZATION: "అనుమతి కోసం వేచి ఉంది. ఇంకా ఏ చెల్లింపు జరగలేదు.",
      COMPLETED: "చెల్లింపు పూర్తయింది (సిమ్యులేషన్): ప్రొవైడర్ విజయం అని తెలిపింది.",
      DECLINED: "ప్రొవైడర్ తిరస్కరించింది. ఏ చెల్లింపు జరగలేదు.",
      CANCELLED: "అభ్యర్థన రద్దయింది. ఏ చెల్లింపు జరగలేదు."
    }
  };

  let current = null;  // the override on screen
  const t = (key) => (TEXT[PayPause.language()] || TEXT.en)[key];

  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function button(label, action, className) {
    const node = el("button", label, className);
    node.type = "button";
    node.addEventListener("click", () => run(action));
    return node;
  }

  // One request at a time; show the server's reason if it fails.
  async function run(action) {
    const view = current;
    if (!view || view.busy) return;
    view.busy = true;
    view.error = "";
    try { await action(view); }
    catch (e) { view.error = e.message; }
    view.busy = false;
    if (view === current) draw();
  }

  async function send(view, step, body) {
    const data = await PayPause.api(
      `/v1/emergency-overrides/${encodeURIComponent(view.id)}/${step}`,
      { method: "POST", body });
    view.state = data.state;
    view.repeated = data.repeated;
  }

  async function open(view) {
    const data = await PayPause.api("/v1/emergency-overrides", {
      method: "POST", body: { assessment_id: view.assessmentId } });
    view.id = data.override_id;
    view.state = data.state;
    view.repeated = data.repeated;
  }

  async function provider(view, result) {
    try {
      const data = await PayPause.api(
        `/v1/demo/provider/${encodeURIComponent(view.id)}`,
        { method: "POST", body: { result } });
      view.state = data.state;
    } catch (e) {
      throw new Error(e.message === "Not found" ? t("demoOff") : e.message);
    }
  }

  function declarationBox(view, name) {
    const label = el("label");
    const box = el("input");
    box.type = "checkbox";
    box.name = name;
    box.checked = view.ticked.has(name);
    box.disabled = box.checked;  // recorded on the server, with its time
    box.addEventListener("change", () => run(async () => {
      await send(view, "declarations", { name });
      view.ticked.add(name);
    }));
    label.append(box, el("span", t(name)));
    return label;
  }

  function draw() {
    const view = current;
    const slot = view.box;
    if (!view.id) {
      const parts = [button(t("open"), open, "secondary")];
      if (view.error) parts.push(el("p", view.error, "error"));
      slot.replaceChildren(...parts);
      return;
    }

    const panel = el("div", undefined, "ov");
    const status = el("p", t(view.state), "status");
    status.setAttribute("role", "status");
    panel.append(el("h2", t("title")), status);
    if (view.repeated) panel.append(el("p", t("repeated"), "error"));

    if (view.state === "DRAFT") {
      const submit = button(t("submit"), (v) => send(v, "submit"));
      submit.disabled = view.ticked.size < 2;
      panel.append(el("p", t("intro")),
        declarationBox(view, "verified_recipient"),
        declarationBox(view, "understood_risk"),
        el("small", t("terms")), el("br"), submit);
    } else if (view.state === "REQUEST_RECORDED") {
      panel.append(el("p", t("check")),
        button(t("confirm"), (v) => send(v, "confirm")));
    } else if (view.state === "AWAITING_AUTHORIZATION") {
      panel.append(el("p", t("demo")));
      for (const [result, label] of [["SUCCESS", "success"], ["DECLINE", "decline"], ["PENDING", "pending"]]) {
        panel.append(button(t(label), (v) => provider(v, result), "ghost"));
      }
    }

    const finished = ["COMPLETED", "DECLINED", "CANCELLED"].includes(view.state);
    if (!finished) {
      panel.append(el("br"), button(t("cancel"), (v) => send(v, "cancel"), "secondary"));
    }
    if (view.error) panel.append(el("p", view.error, "error"));

    // RED results already show the 1930 box above; add one for AMBER.
    if (view.level !== "RED") {
      const help = el("div");
      help.dataset.help1930 = "";
      panel.append(help);
    }
    slot.replaceChildren(panel);
    if (PayPause.renderHelp1930) PayPause.renderHelp1930(PayPause.language());

    // Once paid, the screen's own Pay and Cancel buttons no longer apply.
    if (view.state === "COMPLETED") {
      document.getElementById("cancel").hidden = true;
      document.getElementById("proceed").hidden = true;
    }
  }

  PayPause.onWarning = (assessment) => {
    current = null;
    // people.js adds the guardian box. It is offered even if no override is.
    if (PayPause.addGuardian) PayPause.addGuardian(assessment);
    if (assessment.provider_block || assessment.outcome) return;  // no override
    const box = el("div");
    PayPause.slot().append(box);
    current = { assessmentId: assessment.assessment_id, level: assessment.risk_level,
                id: null, state: "", ticked: new Set(), error: "", busy: false, box };
    draw();
  };

  for (const src of ["safety/people.js", "safety/history.js"]) {
    document.head.append(Object.assign(document.createElement("script"), { src }));
  }

  // Redraw in the new language when the language button is used.
  new MutationObserver(() => {
    if (current && current.box.isConnected) draw();
  }).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
})();
