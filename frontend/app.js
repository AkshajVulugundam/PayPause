"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const CATEGORIES = ["FAKE_COLLECT", "IMPERSONATION", "LOOKALIKE", "PRIZE_OR_REFUND", "INVESTMENT_OR_JOB", "OTHER"];
  const store = {
    get(k) { try { return sessionStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { v ? sessionStorage.setItem(k, v) : sessionStorage.removeItem(k); } catch { /* private mode */ } },
  };
  const state = { token: store.get("pp_token"), user: null, lang: store.get("pp_lang") || "en",
                  view: "auth", assessment: null, payee: "" };
  const t = (key) => window.I18N[state.lang][key] || key;
  const rupees = (n) => "₹" + Number(n).toLocaleString("en-IN");

  // Server text is only ever inserted with textContent.
  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function fill(id, nodes) {
    $(id).replaceChildren(...(nodes.length ? nodes : [el("li", t("none"), "muted")]));
  }
  function showError(message) {
    $("error").textContent = message || "";
    $("error").hidden = !message;
    if (message) $("error").scrollIntoView({ block: "nearest" });
  }

  async function api(path, { method = "GET", body } = {}) {
    const headers = {};
    if (state.token) headers.Authorization = "Bearer " + state.token;
    if (body !== undefined) headers["Content-Type"] = "application/json";
    let response;
    try {
      response = await fetch(path, { method, headers, body: body === undefined ? (method === "GET" ? undefined : "") : JSON.stringify(body) });
    } catch { throw new Error(t("network")); }
    const data = await response.json().catch(() => null);
    if (!response.ok) {
      if (response.status === 401 && state.token) signOut();
      const error = data && data.error;
      const details = error && Array.isArray(error.details) ? ": " + error.details.map((d) => d.field + " " + d.reason).join("; ") : "";
      throw new Error(error ? error.message + details : t("network"));
    }
    return data;
  }
  // Wrap event handlers: clear old errors, show new ones, block double clicks.
  const run = (fn) => async (event) => {
    if (event) event.preventDefault();
    const button = event && (event.submitter || event.currentTarget);
    showError("");
    if (button && "disabled" in button) button.disabled = true;
    try { await fn(event); } catch (e) { showError(e.message); }
    finally {
      if (button && "disabled" in button) button.disabled = false;
      syncProceed();
    }
  };

  const loaders = { simulator: loadScenarios, report: loadReports, ops: loadOps };
  function show(view) {
    state.view = view;
    document.querySelectorAll("main > section").forEach((s) => { s.hidden = s.id !== "view-" + view; });
    document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
    showError("");
    if (loaders[view]) loaders[view]().catch((e) => showError(e.message));
    window.scrollTo(0, 0);
  }

  function applyLanguage() {
    document.documentElement.lang = state.lang;
    document.querySelectorAll("[data-i18n]").forEach((n) => { n.textContent = t(n.dataset.i18n); });
    $("lang").textContent = state.lang === "en" ? "हिन्दी" : "English";
    const chosen = $("category").value;
    $("category").replaceChildren(...CATEGORIES.map((c) => { const o = el("option", t(c)); o.value = c; return o; }));
    if (chosen) $("category").value = chosen;
    if (window.PayPause && window.PayPause.renderHelp1930) window.PayPause.renderHelp1930(state.lang);
  }

  async function signedIn(user) {
    state.user = user;
    $("nav").hidden = false;
    $("logout").hidden = false;
    $("nav-ops").hidden = !["analyst", "admin"].includes(user.role);
    show("pay");
  }
  function signOut() {
    state.token = null; state.user = null; state.assessment = null;
    store.set("pp_token", null);
    $("nav").hidden = true; $("logout").hidden = true;
    document.querySelectorAll("form").forEach((f) => f.reset());
    show("auth");
  }

  function renderResult(a) {
    state.assessment = a;
    $("verdict").dataset.level = a.risk_level;
    $("score").textContent = a.risk_score;
    $("gauge").setAttribute("aria-label", `${a.risk_score} / 100`);
    $("gauge-value").style.strokeDasharray = `${a.risk_score} 100`;
    $("gauge-value").style.visibility = a.risk_score ? "visible" : "hidden";
    $("level").textContent = t(a.risk_level);
    $("explanation").textContent = a.explanation;
    $("payee").textContent = `${a.payee_masked} · ${rupees(a.amount)}`;
    $("block").hidden = !a.provider_block;
    $("help1930").hidden = a.risk_level !== "RED";
    const quoted = a.scenario_input && a.scenario_input.message;
    $("scenario-message").hidden = !quoted;
    $("scenario-message").textContent = quoted || "";
    $("playbook").hidden = !a.playbook;
    $("playbook-name").textContent = a.playbook ? a.playbook.name : "";
    $("playbook-text").textContent = a.playbook ? a.playbook.description : "";
    $("signals").replaceChildren(...(a.signals.length ? a.signals.map((s) => {
      const li = el("li", undefined, s.severity);
      li.append(el("strong", s.title), el("span", s.detail));
      return li;
    }) : [el("li", t("noSignals"), "muted")]));
    $("actions").replaceChildren(...a.recommended_actions.map((x) => el("li", x)));
    $("ack").checked = false;
    $("ack-row").hidden = !(a.requires_acknowledgement && a.can_proceed);
    $("cancel").hidden = !!a.outcome;
    $("proceed").hidden = !a.can_proceed;
    $("report-this").hidden = !state.payee;
    $("outcome").hidden = !a.outcome;
    $("outcome").textContent = a.outcome ? t("done_" + a.outcome) : "";
    syncProceed();
  }
  function syncProceed() {
    const a = state.assessment;
    $("proceed").disabled = !!a && a.requires_acknowledgement && !$("ack").checked;
  }

  function showAssessment(a) {
    renderResult(a);
    show("result");
    $("safety-slot").replaceChildren();
    if (a.risk_level !== "GREEN") {  // integration point for Member 2
      try { window.PayPause.onWarning(a); } catch (e) { console.error("onWarning failed", e); }
    }
  }

  async function setOutcome(outcome) {
    const a = state.assessment;
    await api(`/v1/assessments/${encodeURIComponent(a.assessment_id)}/outcome`,
      { method: "POST", body: { outcome, acknowledged_warning: $("ack").checked } });
    renderResult({ ...a, outcome, can_proceed: false });
  }

  async function loadScenarios() {
    const data = await api("/v1/simulator/scenarios");
    $("scenarios").replaceChildren(...data.items.map((s, i) => {
      const button = el("button", `${i + 1}. ${s.title[state.lang]}`, "secondary");
      button.type = "button";
      button.addEventListener("click", run(async () => {
        state.payee = "";
        showAssessment(await api(`/v1/simulator/scenarios/${s.id}/run?lang=${state.lang}`, { method: "POST" }));
      }));
      return button;
    }));
  }

  async function loadReports() {
    const data = await api("/v1/reports/mine");
    fill("my-reports", data.items.map((r) => el("li", `${r.payee_masked} · ${t(r.category)} · ${t(r.status)}`)));
  }

  async function loadOps() {
    const [d, reports] = await Promise.all([
      api("/v1/ops/summary?include_simulator=" + $("include-sim").checked), api("/v1/reports")]);
    const tiles = [[t("total"), d.total], [t("GREEN"), d.levels.GREEN, "GREEN"], [t("AMBER"), d.levels.AMBER, "AMBER"],
      [t("RED"), d.levels.RED, "RED"], [t("avg"), d.average_score ?? "–"], [t("saved"), rupees(d.amount_cancelled_after_warning)]];
    $("tiles").replaceChildren(...tiles.map(([label, value, level]) => {
      const tile = el("div", undefined, "tile");
      if (level) tile.dataset.level = level;
      tile.append(el("strong", String(value)), el("span", label));
      return tile;
    }));
    const max = Math.max(1, ...d.daily.map((x) => x.GREEN + x.AMBER + x.RED));
    $("daily").replaceChildren(...d.daily.map((x) => {
      const column = el("div", undefined, "bar");
      column.title = `${x.date}: ${t("GREEN")} ${x.GREEN}, ${t("AMBER")} ${x.AMBER}, ${t("RED")} ${x.RED}`;
      for (const level of ["RED", "AMBER", "GREEN"]) {
        const part = el("i", undefined, level);
        part.style.height = `${(x[level] / max) * 100}px`;
        column.append(part);
      }
      column.append(el("small", x.date.slice(8)));
      return column;
    }));
    const hi = state.lang === "hi";
    fill("top-signals", d.top_signals.map((s) => el("li", `${hi ? s.title_hi : s.title}: ${s.count}`)));
    fill("top-playbooks", d.playbooks.map((p) => el("li", `${hi ? p.name_hi : p.name}: ${p.count}`)));
    fill("recent", d.recent_high_risk.map((r) => el("li",
      `${new Date(r.created_at).toLocaleString()} · ${r.payee_masked} · ${rupees(r.amount)} · ${r.risk_score}`)));
    fill("queue", reports.items.filter((r) => r.status === "PENDING").map((r) => {
      const li = el("li", `${r.payee_masked} · ${t(r.category)} · ${r.description}`);
      for (const [status, label] of [["CONFIRMED", "confirm"], ["REJECTED", "reject"]]) {
        const button = el("button", t(label), "ghost");
        button.type = "button";
        button.addEventListener("click", run(async () => {
          await api(`/v1/reports/${encodeURIComponent(r.report_id)}/review`, { method: "POST", body: { status } });
          await loadOps();
        }));
        li.append(button);
      }
      return li;
    }));
  }

  // Public surface for Member 2's safety pages (see docs/INTEGRATION.md).
  // Extend, never replace: shared scripts add their own helpers to PayPause.
  const shared = (window.PayPause = window.PayPause || {});
  if (!shared.onWarning) shared.onWarning = () => { /* replaced by frontend/safety/safety.js */ };
  Object.assign(shared, { api, slot: () => $("safety-slot"), language: () => state.lang });

  $("auth-form").addEventListener("submit", run(async (event) => {
    const mode = event.submitter && event.submitter.value === "register" ? "register" : "login";
    const form = new FormData(event.target);
    const data = await api("/v1/auth/" + mode, { method: "POST",
      body: { username: form.get("username"), password: form.get("password") } });
    state.token = data.access_token;
    store.set("pp_token", state.token);
    event.target.reset();
    await signedIn(data.user);
  }));

  $("pay-form").addEventListener("submit", run(async (event) => {
    const f = new FormData(event.target);
    const onCall = f.has("on_call");
    const body = {
      payee_vpa: f.get("payee_vpa"), payee_name: f.get("payee_name"), amount: Number(f.get("amount")),
      txn_type: f.get("txn_type"), note: f.get("note"), message: f.get("message"), language: state.lang,
      context: { on_call: onCall, caller_known: onCall ? !f.has("unknown_caller") : null,
                 screen_sharing: f.has("screen_sharing"), new_device: f.has("new_device") },
    };
    const a = await api("/v1/assess", { method: "POST", body });
    state.payee = body.payee_vpa;
    showAssessment(a);
  }));

  $("ack").addEventListener("change", syncProceed);
  $("proceed").addEventListener("click", run(() => setOutcome("PROCEEDED")));
  $("cancel").addEventListener("click", run(() => setOutcome("CANCELLED")));
  $("report-this").addEventListener("click", () => {
    $("report-form").payee_vpa.value = state.payee;
    show("report");
  });

  $("report-form").addEventListener("submit", run(async (event) => {
    const f = new FormData(event.target);
    const payee = String(f.get("payee_vpa")).trim().toLowerCase();
    const a = state.assessment;
    await api("/v1/reports", { method: "POST", body: {
      payee_vpa: payee, category: f.get("category"), description: f.get("description"),
      assessment_id: a && payee === state.payee.trim().toLowerCase() ? a.assessment_id : null } });
    event.target.reset();
    await loadReports();
  }));

  $("include-sim").addEventListener("change", run(loadOps));
  $("logout").addEventListener("click", signOut);
  document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => show(b.dataset.view)));
  $("lang").addEventListener("click", run(async () => {
    state.lang = state.lang === "en" ? "hi" : "en";
    store.set("pp_lang", state.lang);
    applyLanguage();
    if (state.view === "result" && state.assessment) {
      const fresh = await api(`/v1/assessments/${encodeURIComponent(state.assessment.assessment_id)}?lang=${state.lang}`);
      const acknowledged = $("ack").checked;
      renderResult({ ...fresh, scenario_input: state.assessment.scenario_input });
      $("ack").checked = acknowledged;
    } else if (loaders[state.view]) await loaders[state.view]();
  }));

  (async () => {
    applyLanguage();
    try {
      const config = await api("/v1/config");
      if (config.safety_ui) document.body.append(Object.assign(document.createElement("script"), { src: "safety/safety.js" }));
      if (state.token) await signedIn(await api("/v1/auth/me"));
    } catch (e) { showError(e.message); }
  })();
})();
