/* Trusted people screen, and "ask a trusted person" on RED warnings.
 *
 * Project path: frontend/safety/people.js
 * Owner: Member 2 (Workstream B)
 */
"use strict";
(() => {
  const PayPause = window.PayPause;

  const TEXT = {
    en: {
      nav: "Trusted people", intro: "People you choose to help you. Verification and messages are SIMULATED.",
      name: "Name", channel: "Send by", destination: "Phone number or email", add: "Add person",
      code: "6-digit code", demoCode: "Simulated message. The code is", verify: "Verify",
      consent: "They have agreed to receive messages", ready: "Ready", unverified: "Not verified",
      noConsent: "Verified, waiting for consent", change: "Change number or email", save: "Save", remove: "Remove",
      none: "No trusted people yet.",
      changes: "Recent changes (check that these were you)",
      CONTACT_ADDED: "Added", CONTACT_VERIFIED: "Verified", CONTACT_CONSENTED: "Consent recorded",
      CONTACT_CHANGED: "Number or email changed", CONTACT_REVOKED: "Removed",
      ask: "Ask a trusted person to check", share: "Also show them the amount", send: "Ask",
      link: "Simulated message. Open this link as your trusted person:", open: "Open guardian page",
      refresh: "Check for an answer", noReady: "Add and verify someone under Trusted people first.",
      PENDING: "No answer yet. Do not pay while you wait.",
      TALK_TO_ME: "They want to talk to you. Contact them before doing anything.",
      CANNOT_VERIFY: "They cannot verify this payment. Do not pay.",
      EXPIRED: "The request expired without an answer."
    },
    hi: {
      nav: "भरोसेमंद लोग", intro: "जिन्हें आप अपनी मदद के लिए चुनते हैं। सत्यापन और संदेश सिमुलेशन हैं।",
      name: "नाम", channel: "भेजने का तरीका", destination: "फ़ोन नंबर या ईमेल", add: "व्यक्ति जोड़ें",
      code: "6 अंकों का कोड", demoCode: "सिमुलेटेड संदेश। कोड है", verify: "सत्यापित करें",
      consent: "वे संदेश पाने के लिए सहमत हैं", ready: "तैयार", unverified: "सत्यापित नहीं",
      noConsent: "सत्यापित, सहमति बाकी", change: "नंबर या ईमेल बदलें", save: "सहेजें", remove: "हटाएँ",
      none: "अभी कोई भरोसेमंद व्यक्ति नहीं है।",
      changes: "हाल के बदलाव (जाँचें कि ये आपने किए)",
      CONTACT_ADDED: "जोड़ा गया", CONTACT_VERIFIED: "सत्यापित", CONTACT_CONSENTED: "सहमति दर्ज",
      CONTACT_CHANGED: "नंबर या ईमेल बदला", CONTACT_REVOKED: "हटाया गया",
      ask: "किसी भरोसेमंद व्यक्ति से जाँच करवाएँ", share: "उन्हें राशि भी दिखाएँ", send: "पूछें",
      link: "सिमुलेटेड संदेश। अपने भरोसेमंद व्यक्ति के रूप में यह लिंक खोलें:", open: "गार्डियन पेज खोलें",
      refresh: "जवाब देखें", noReady: "पहले भरोसेमंद लोग में किसी को जोड़कर सत्यापित करें।",
      PENDING: "अभी कोई जवाब नहीं। इंतज़ार के दौरान भुगतान न करें।",
      TALK_TO_ME: "वे आपसे बात करना चाहते हैं। कुछ भी करने से पहले उनसे संपर्क करें।",
      CANNOT_VERIFY: "वे इस भुगतान की पुष्टि नहीं कर सकते। भुगतान न करें।",
      EXPIRED: "बिना जवाब के अनुरोध की समय सीमा खत्म हो गई।"
    },
    te: {
      nav: "నమ్మకమైన వ్యక్తులు", intro: "మీకు సహాయం చేయడానికి మీరు ఎంచుకున్న వ్యక్తులు. ధృవీకరణ, సందేశాలు సిమ్యులేషన్ మాత్రమే.",
      name: "పేరు", channel: "పంపే విధానం", destination: "ఫోన్ నంబర్ లేదా ఈమెయిల్", add: "వ్యక్తిని చేర్చండి",
      code: "6 అంకెల కోడ్", demoCode: "సిమ్యులేటెడ్ సందేశం. కోడ్", verify: "ధృవీకరించండి",
      consent: "సందేశాలు పొందడానికి వారు అంగీకరించారు", ready: "సిద్ధం", unverified: "ధృవీకరించలేదు",
      noConsent: "ధృవీకరించారు, అంగీకారం బాకీ", change: "నంబర్ లేదా ఈమెయిల్ మార్చండి", save: "సేవ్ చేయండి", remove: "తొలగించండి",
      none: "ఇంకా నమ్మకమైన వ్యక్తులు ఎవరూ లేరు.",
      changes: "ఇటీవలి మార్పులు (ఇవి మీరే చేశారని సరిచూసుకోండి)",
      CONTACT_ADDED: "చేర్చారు", CONTACT_VERIFIED: "ధృవీకరించారు", CONTACT_CONSENTED: "అంగీకారం నమోదైంది",
      CONTACT_CHANGED: "నంబర్ లేదా ఈమెయిల్ మార్చారు", CONTACT_REVOKED: "తొలగించారు",
      ask: "నమ్మకమైన వ్యక్తిని పరిశీలించమని అడగండి", share: "వారికి మొత్తం కూడా చూపండి", send: "అడగండి",
      link: "సిమ్యులేటెడ్ సందేశం. మీ నమ్మకమైన వ్యక్తిగా ఈ లింక్ తెరవండి:", open: "గార్డియన్ పేజీ తెరవండి",
      refresh: "సమాధానం వచ్చిందేమో చూడండి", noReady: "ముందుగా నమ్మకమైన వ్యక్తులలో ఒకరిని చేర్చి ధృవీకరించండి.",
      PENDING: "ఇంకా సమాధానం లేదు. వేచి ఉన్నప్పుడు చెల్లించవద్దు.",
      TALK_TO_ME: "వారు మీతో మాట్లాడాలనుకుంటున్నారు. ఏదైనా చేసే ముందు వారిని సంప్రదించండి.",
      CANNOT_VERIFY: "వారు ఈ చెల్లింపును నిర్ధారించలేరు. చెల్లించవద్దు.",
      EXPIRED: "సమాధానం లేకుండా అభ్యర్థన గడువు ముగిసింది."
    }
  };
  const t = (key) => (TEXT[PayPause.language()] || TEXT.en)[key];
  const api = (path, options) => PayPause.api(path, options);
  const contactPath = (c, step = "") => `/v1/trusted-contacts/${encodeURIComponent(c)}${step}`;
  const codes = new Map();  // simulated codes, kept only in this tab

  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function input(labelText, attributes) {
    const label = el("label", labelText);
    const field = Object.assign(document.createElement("input"), attributes);
    label.append(field);
    return { label, field };
  }

  function button(label, errorBox, action, className = "secondary") {
    const node = el("button", label, className);
    node.type = "button";
    node.addEventListener("click", async () => {
      node.disabled = true;
      errorBox.textContent = "";
      try { await action(); }
      catch (e) { errorBox.textContent = e.message; }
      node.disabled = false;
    });
    return node;
  }

  // ---------- Trusted people screen ----------
  const view = el("section", undefined, "card narrow people");
  view.id = "view-people";
  view.hidden = true;
  document.querySelector("main").append(view);

  const tab = el("button", t("nav"));
  tab.type = "button";
  tab.dataset.view = "people";
  document.getElementById("nav").append(tab);
  tab.addEventListener("click", () => {
    document.querySelectorAll("main > section").forEach((s) => { s.hidden = s !== view; });
    document.querySelectorAll("#nav button").forEach((b) => b.classList.toggle("active", b === tab));
    view.replaceChildren();
    drawPeople().catch((e) => view.replaceChildren(el("p", e.message, "error")));
  });

  function contactItem(c, error) {
    const item = el("li");
    const status = !c.verified ? t("unverified") : !c.consented ? t("noConsent") : t("ready");
    item.append(el("strong", `${c.name} · ${c.channel} …${c.destination_end}`), el("div", status));
    if (!c.verified) {
      if (codes.has(c.contact_id)) item.append(el("div", `${t("demoCode")} ${codes.get(c.contact_id)}`, "notice"));
      const code = input(t("code"), { inputMode: "numeric", maxLength: 6 });
      item.append(code.label, button(t("verify"), error, async () => {
        await api(contactPath(c.contact_id, "/verify"), { method: "POST", body: { code: code.field.value.trim() } });
        await drawPeople();
      }));
    } else if (!c.consented) {
      item.append(button(t("consent"), error, async () => {
        await api(contactPath(c.contact_id, "/consent"), { method: "POST" });
        await drawPeople();
      }));
    }
    const next = input(t("destination"), { maxLength: 120 });
    const more = el("details");
    more.append(el("summary", t("change")), next.label, button(t("save"), error, async () => {
      const reply = await api(contactPath(c.contact_id), { method: "PATCH", body: { destination: next.field.value } });
      if (reply.demo_code) codes.set(c.contact_id, reply.demo_code);
      await drawPeople();
    }));
    item.append(more, button(t("remove"), error, async () => {
      await api(contactPath(c.contact_id), { method: "DELETE" });
      await drawPeople();
    }, "ghost"));
    return item;
  }

  async function drawPeople() {
    const contacts = await api("/v1/trusted-contacts");
    const changes = await api("/v1/trusted-contacts/changes");
    const log = el("ul");
    log.append(...changes.map((x) => el("li",
      `${t(x.action)}: ${x.name} · ${new Date(x.created_at).toLocaleString()}`)));
    const error = el("p", "", "error");
    const name = input(t("name"), { maxLength: 80 });
    const destination = input(t("destination"), { maxLength: 120 });
    const channelLabel = el("label", t("channel"));
    const channel = el("select");
    ["SMS", "EMAIL", "PUSH"].forEach((c) => channel.append(el("option", c)));
    channelLabel.append(channel);
    const list = el("ul");
    list.append(...contacts.map((c) => contactItem(c, error)));
    view.replaceChildren(el("h1", t("nav")), el("p", t("intro"), "muted"), error,
      contacts.length ? list : el("p", t("none")),
      name.label, channelLabel, destination.label,
      button(t("add"), error, async () => {
        const reply = await api("/v1/trusted-contacts", { method: "POST",
          body: { name: name.field.value, channel: channel.value, destination: destination.field.value } });
        if (reply.demo_code) codes.set(reply.contact_id, reply.demo_code);
        await drawPeople();
      }, ""));
    if (changes.length) view.append(el("h2", t("changes")), log);
  }

  // ---------- Guardian box on RED warnings ----------
  PayPause.addGuardian = (assessment) => {
    if (assessment.risk_level !== "RED" || assessment.outcome) return;
    const box = el("div", undefined, "ov people");
    const error = el("p", "", "error");
    PayPause.slot().append(box);

    async function start() {
      const ready = (await api("/v1/trusted-contacts")).filter((c) => c.consented);
      if (!ready.length) { box.replaceChildren(el("p", t("noReady"))); return; }
      const who = el("select");
      ready.forEach((c) => {
        const option = el("option", c.name);
        option.value = c.contact_id;
        who.append(option);
      });
      const share = el("input");
      share.type = "checkbox";
      const shareLabel = el("label");
      shareLabel.append(share, el("span", t("share")));
      box.replaceChildren(who, shareLabel, button(t("send"), error, async () => {
        const reply = await api("/v1/guardian-requests", { method: "POST", body: {
          assessment_id: assessment.assessment_id, contact_id: who.value, share_amount: share.checked } });
        sent(reply.request_id);
      }), error);
    }

    function sent(id) {
      const status = el("p", t("PENDING"), "status");
      status.setAttribute("role", "status");
      const link = el("a", t("open"));
      link.href = `safety/guardian.html#${encodeURIComponent(id)}`;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      box.replaceChildren(el("p", t("link")), link, status, button(t("refresh"), error, async () => {
        const data = await api(`/v1/guardian-requests/${encodeURIComponent(id)}`);
        status.textContent = t(data.state);
      }), error);
    }

    box.append(button(t("ask"), error, start), error);
  };

  new MutationObserver(() => {
    tab.textContent = t("nav");
    if (!view.hidden) drawPeople().catch(() => {});
  }).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
})();
