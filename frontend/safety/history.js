/* Emergency payment history, downloads, notification status and recovery steps.
 *
 * Project path: frontend/safety/history.js
 * Owner: Member 2 (Workstream B)
 */
"use strict";
(() => {
  const PayPause = window.PayPause;
  const PAGE_SIZE = 20;  // same as the server

  const TEXT = {
    en: {
      nav: "History", title: "Emergency payment history", status: "Status", risk: "Risk level",
      playbook: "Scam pattern", from: "From date (UTC)", to: "To date (UTC)", all: "All", apply: "Apply filters",
      none: "No records.", prev: "Previous", next: "Next", csv: "Download CSV", pdf: "Download PDF",
      exportNote: "Downloads include all your records, not only the filtered ones. Recipients are hidden.",
      messages: "Messages to trusted people (SIMULATED)", retry: "Try again",
      delivered: "Demo: mark delivered", failed: "Demo: mark failed", demoOff: "The demo console is off.",
      recovery: "Lost money or suspect fraud? Recovery steps", keep: "Collect this evidence",
      downloadError: "Download failed. Please sign in again.",
      summary: "Incident summary", copy: "Copy", copied: "Copied",
      DRAFT: "Draft", REQUEST_RECORDED: "Request recorded", AWAITING_AUTHORIZATION: "Awaiting authorization",
      COMPLETED: "Completed (simulated)", DECLINED: "Declined", EXPIRED: "Expired", CANCELLED: "Cancelled",
      NOT_ELIGIBLE: "Not eligible", QUEUED: "Queued", SENT_TO_PROVIDER: "Sent to provider",
      DELIVERED: "Delivered", FAILED: "Failed", RETRIED: "Retried",
      GREEN: "Low", AMBER: "Medium", RED: "High"
    },
    hi: {
      nav: "इतिहास", title: "आपातकालीन भुगतान का इतिहास", status: "स्थिति", risk: "जोखिम स्तर",
      playbook: "धोखाधड़ी का तरीका", from: "इस तारीख से (UTC)", to: "इस तारीख तक (UTC)", all: "सभी", apply: "फ़िल्टर लगाएँ",
      none: "कोई रिकॉर्ड नहीं।", prev: "पिछला", next: "अगला", csv: "CSV डाउनलोड करें", pdf: "PDF डाउनलोड करें",
      exportNote: "डाउनलोड में आपके सभी रिकॉर्ड होते हैं, केवल फ़िल्टर किए हुए नहीं। प्राप्तकर्ता छिपे रहते हैं।",
      messages: "भरोसेमंद लोगों को संदेश (सिमुलेशन)", retry: "फिर कोशिश करें",
      delivered: "डेमो: पहुँचा हुआ बताएँ", failed: "डेमो: विफल बताएँ", demoOff: "डेमो कंसोल बंद है।",
      recovery: "पैसे गए या धोखे का शक है? आगे के कदम", keep: "यह सबूत इकट्ठा करें",
      downloadError: "डाउनलोड नहीं हो सका। दोबारा साइन इन करें।",
      summary: "घटना का सारांश", copy: "कॉपी करें", copied: "कॉपी हो गया",
      DRAFT: "ड्राफ़्ट", REQUEST_RECORDED: "अनुरोध दर्ज", AWAITING_AUTHORIZATION: "अनुमति का इंतज़ार",
      COMPLETED: "पूरा (सिमुलेशन)", DECLINED: "अस्वीकृत", EXPIRED: "समय खत्म", CANCELLED: "रद्द",
      NOT_ELIGIBLE: "पात्र नहीं", QUEUED: "कतार में", SENT_TO_PROVIDER: "प्रोवाइडर को भेजा",
      DELIVERED: "पहुँच गया", FAILED: "विफल", RETRIED: "दोबारा कोशिश",
      GREEN: "कम", AMBER: "मध्यम", RED: "उच्च"
    },
    te: {
      nav: "చరిత్ర", title: "అత్యవసర చెల్లింపుల చరిత్ర", status: "స్థితి", risk: "ప్రమాద స్థాయి",
      playbook: "మోసం తీరు", from: "ఈ తేదీ నుండి (UTC)", to: "ఈ తేదీ వరకు (UTC)", all: "అన్నీ", apply: "ఫిల్టర్లు వర్తింపజేయండి",
      none: "రికార్డులు లేవు.", prev: "వెనుకకు", next: "తర్వాత", csv: "CSV డౌన్‌లోడ్", pdf: "PDF డౌన్‌లోడ్",
      exportNote: "డౌన్‌లోడ్‌లో ఫిల్టర్ చేసినవే కాకుండా మీ అన్ని రికార్డులు ఉంటాయి. స్వీకర్తలు దాచబడతారు.",
      messages: "నమ్మకమైన వ్యక్తులకు సందేశాలు (సిమ్యులేషన్)", retry: "మళ్లీ ప్రయత్నించండి",
      delivered: "డెమో: అందినట్లు గుర్తించండి", failed: "డెమో: విఫలమైనట్లు గుర్తించండి", demoOff: "డెమో కన్సోల్ ఆఫ్‌లో ఉంది.",
      recovery: "డబ్బు పోయిందా లేదా మోసం అనుమానమా? తీసుకోవాల్సిన చర్యలు", keep: "ఈ ఆధారాలు సేకరించండి",
      downloadError: "డౌన్‌లోడ్ విఫలమైంది. మళ్లీ సైన్ ఇన్ చేయండి.",
      summary: "ఘటన సారాంశం", copy: "కాపీ చేయండి", copied: "కాపీ అయింది",
      DRAFT: "డ్రాఫ్ట్", REQUEST_RECORDED: "అభ్యర్థన నమోదైంది", AWAITING_AUTHORIZATION: "అనుమతి కోసం వేచి ఉంది",
      COMPLETED: "పూర్తయింది (సిమ్యులేషన్)", DECLINED: "తిరస్కరించారు", EXPIRED: "గడువు ముగిసింది", CANCELLED: "రద్దయింది",
      NOT_ELIGIBLE: "అర్హత లేదు", QUEUED: "వరుసలో ఉంది", SENT_TO_PROVIDER: "ప్రొవైడర్‌కు పంపారు",
      DELIVERED: "అందింది", FAILED: "విఫలమైంది", RETRIED: "మళ్లీ ప్రయత్నించారు",
      GREEN: "తక్కువ", AMBER: "మధ్యస్థం", RED: "అధికం"
    }
  };
  const STATUSES = ["DRAFT", "REQUEST_RECORDED", "AWAITING_AUTHORIZATION",
                    "COMPLETED", "DECLINED", "EXPIRED", "CANCELLED"];
  const t = (key) => (TEXT[PayPause.language()] || TEXT.en)[key] || key;

  const filters = { status: "", risk_level: "", playbook: "", date_from: "", date_to: "" };
  let page = 1;
  let drawing = 0;  // lets a newer redraw win over a slower one

  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function button(label, errorBox, action, className = "secondary") {
    const node = el("button", label, className);
    node.type = "button";
    node.addEventListener("click", async () => {
      node.disabled = true;
      errorBox.textContent = "";
      try { await action(); }
      catch (e) { errorBox.textContent = e.message === "Not found" ? t("demoOff") : e.message; }
      node.disabled = false;
    });
    return node;
  }

  const view = el("section", undefined, "card records");
  view.id = "view-history";
  view.hidden = true;
  document.querySelector("main").append(view);

  const tab = el("button", t("nav"));
  tab.type = "button";
  tab.dataset.view = "history";
  document.getElementById("nav").append(tab);
  tab.addEventListener("click", () => {
    document.querySelectorAll("main > section").forEach((s) => { s.hidden = s !== view; });
    document.querySelectorAll("#nav button").forEach((b) => b.classList.toggle("active", b === tab));
    view.replaceChildren();
    page = 1;
    refresh();
  });

  function refresh() {
    draw().catch((e) => view.replaceChildren(el("p", e.message, "error")));
  }

  function choice(key, label, options) {
    const wrap = el("label", t(label));
    const select = el("select");
    for (const [value, text] of [["", t("all")], ...options]) {
      const option = el("option", text);
      option.value = value;
      select.append(option);
    }
    select.value = filters[key];
    select.dataset.key = key;
    wrap.append(select);
    return wrap;
  }

  function dateBox(key, label) {
    const wrap = el("label", t(label));
    const input = el("input");
    input.type = "date";
    input.value = filters[key];
    input.dataset.key = key;
    wrap.append(input);
    return wrap;
  }

  // Downloads need the sign-in token, so a plain link would not work.
  // "pp_token" is where Member 1's app.js keeps it.
  async function download(kind) {
    const response = await fetch(`/v1/emergency-payments/export.${kind}`, {
      headers: { Authorization: "Bearer " + sessionStorage.getItem("pp_token") } });
    if (!response.ok) throw new Error(t("downloadError"));
    const url = URL.createObjectURL(await response.blob());
    const link = Object.assign(document.createElement("a"), { href: url, download: `paypause-history.${kind}` });
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  // Shows the text first so the user can check it before copying.
  async function showSummary(r, box) {
    const data = await PayPause.api(`/v1/emergency-payments/${encodeURIComponent(r.reference)}/summary?language=${PayPause.language()}`);
    const text = Object.assign(el("textarea"), { value: data.summary, rows: 6 });
    const note = el("span");
    note.setAttribute("aria-live", "polite");
    const copy = button(t("copy"), note, async () => {
      text.select();
      await navigator.clipboard.writeText(text.value);
      note.textContent = t("copied");
    });
    box.replaceChildren(text, copy, note);
  }

  function recordItem(r, error) {
    const item = el("li");
    item.append(el("strong", `₹${r.amount} · ${r.masked_payee} · ${t(r.status)}`),
      el("div", `${new Date(r.created_at).toLocaleString()} · ${t("risk")}: ${t(r.risk_level)} (${r.risk_score})`));
    if (r.playbook) item.append(el("div", `${t("playbook")}: ${r.playbook}`));
    const box = el("div");
    item.append(button(t("summary"), error, () => showSummary(r, box), "ghost"), box);
    return item;
  }

  function messageItem(n, error) {
    const item = el("li", `${n.name} · ${n.channel} · ${t(n.state)}`);
    const path = encodeURIComponent(n.notification_id);
    const post = async (url, body) => {
      await PayPause.api(url, { method: "POST", body });
      await draw();
    };
    item.append(el("br"));
    if (n.state === "SENT_TO_PROVIDER") {
      for (const [ok, label] of [[true, "delivered"], [false, "failed"]]) {
        item.append(button(t(label), error,
          () => post(`/v1/demo/notifications/${path}/receipt`, { delivered: ok }), "ghost"));
      }
    }
    if (n.state === "FAILED") {
      item.append(button(t("retry"), error, () => post(`/v1/notifications/${path}/retry`)));
    }
    return item;
  }

  function recoveryBlock(pack) {
    const block = el("details");
    const steps = el("ol");
    steps.append(...pack.steps.map((s) => el("li", s)));
    const evidence = el("ul");
    evidence.append(...pack.evidence_checklist.map((e) => el("li", e.label)));
    block.append(el("summary", t("recovery")), steps, el("strong", t("keep")), evidence, el("p", pack.disclaimer));
    return block;
  }

  async function draw() {
    const mine = ++drawing;
    const query = new URLSearchParams({ page });
    for (const [key, value] of Object.entries(filters)) if (value) query.set(key, value);
    const [records, messages, pack] = await Promise.all([
      PayPause.api("/v1/emergency-payments?" + query),
      PayPause.api("/v1/notifications"),
      PayPause.api("/v1/recovery-pack?language=" + PayPause.language())]);
    if (mine !== drawing) return;

    const error = el("p", "", "error");
    const playbooks = new Set(records.map((r) => r.playbook).filter(Boolean));
    if (filters.playbook) playbooks.add(filters.playbook);
    const form = el("div");
    form.append(
      choice("status", "status", STATUSES.map((s) => [s, t(s)])),
      choice("risk_level", "risk", ["AMBER", "RED"].map((s) => [s, t(s)])),
      choice("playbook", "playbook", [...playbooks].map((s) => [s, s])),
      dateBox("date_from", "from"), dateBox("date_to", "to"),
      button(t("apply"), error, async () => {
        form.querySelectorAll("[data-key]").forEach((n) => { filters[n.dataset.key] = n.value; });
        page = 1;
        await draw();
      }, ""));

    const list = el("ul");
    list.append(...records.map((r) => recordItem(r, error)));
    const pager = el("div");
    if (page > 1) pager.append(button(t("prev"), error, async () => { page -= 1; await draw(); }, "ghost"));
    if (records.length === PAGE_SIZE) pager.append(button(t("next"), error, async () => { page += 1; await draw(); }, "ghost"));

    const sent = el("ul");
    sent.append(...messages.map((n) => messageItem(n, error)));
    const help = el("div");
    help.dataset.help1930 = "";

    view.replaceChildren(el("h1", t("title")), error, form,
      records.length ? list : el("p", t("none")), pager,
      button(t("csv"), error, () => download("csv")), button(t("pdf"), error, () => download("pdf")),
      el("p", t("exportNote"), "muted"),
      el("h2", t("messages")), messages.length ? sent : el("p", t("none")),
      recoveryBlock(pack), help);
    PayPause.renderHelp1930(PayPause.language());
  }

  new MutationObserver(() => {
    tab.textContent = t("nav");
    if (!view.hidden) refresh();
  }).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
})();
