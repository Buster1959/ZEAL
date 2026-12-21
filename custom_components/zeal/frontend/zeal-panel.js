// ZEAL Core panel shell (ZEAL-020 IF-010, IF-013 navigation model).
// Home · <modules> switcher, Home overview with one card per module,
// per-module tabs from the registry, URL routing /zeal/<module>/<tab>.

import { ZEAL_BASE_STYLES, escapeHtml } from "./components.js";

const HOME = "home";
const MODE_LABELS = { simulation: "Simulation", monitor: "Monitor only", shadow: "Shadow" };
const MODE_HELP = {
  simulation: "Controls virtual equipment only.",
  monitor: "Plans and records what it would do; changes nothing.",
  shadow: "Runs alongside existing control for comparison; changes nothing.",
};

class ZealCorePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._route = null;
    this._narrow = false;
    this._info = null;
    this._modules = [];
    this._unsub = null;
    this._error = null;
    this._audit = null;
    this._loaded = new Map();   // module_url -> Promise
    this._elements = new Map(); // key -> element instance (kept across renders)
    this._skeleton = false;
  }

  set hass(v) { const first = !this._hass; this._hass = v; if (first) this._start(); else this._updateElements(); }
  set narrow(v) { this._narrow = v; this._updateElements(); }
  set route(v) { this._route = v; this._render(); }
  set panel(_v) {}

  disconnectedCallback() { if (this._unsub) { this._unsub(); this._unsub = null; } }
  connectedCallback() { if (this._hass && !this._unsub) this._start(); }

  async _start() {
    try {
      this._info = await this._hass.callWS({ type: "zeal/core/info" });
      this._unsub = await this._hass.connection.subscribeMessage(
        (msg) => { this._modules = msg.modules || []; this._render(); },
        { type: "zeal/core/subscribe_modules" });
    } catch (err) {
      this._error = err?.message || "ZEAL Core is not available.";
    }
    this._render();
  }

  // ---------------------------------------------------------------- routing
  _location() {
    const parts = (this._route?.path || "").split("/").filter(Boolean);
    let module = parts[0] || HOME;
    if (module !== HOME && !this._modules.some((m) => m.module_id === module)) module = HOME;
    const tabs = this._tabs(module);
    const tab = tabs.some((t) => t.id === parts[1]) ? parts[1] : tabs[0]?.id;
    return { module, tab };
  }

  _navigate(module, tab) {
    const base = this._route?.prefix || "/zeal";
    const path = module === HOME && (!tab || tab === "overview") ? base : `${base}/${module}${tab ? `/${tab}` : ""}`;
    history.pushState(null, "", path);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
  }

  _tabs(moduleId) {
    if (moduleId === HOME) {
      const tabs = [{ id: "overview", title: "Overview" }];
      if (this._info?.is_admin) tabs.push({ id: "setup", title: "Setup" });
      return tabs;
    }
    const module = this._modules.find((m) => m.module_id === moduleId);
    const views = (module?.views || []).filter((v) => v.placement === "tab");
    return views.length ? views.map((v) => ({ id: v.view_id, title: v.title, view: v }))
                        : [{ id: "status", title: "Status" }];
  }

  // -------------------------------------------------------------- rendering
  _render() {
    if (!this._hass) return;
    if (!this._skeleton) {
      this.shadowRoot.innerHTML = `<style>${ZEAL_BASE_STYLES}${STYLES}</style>
        <main><div class="shell"><header></header><div class="banner"></div><nav class="switcher"></nav>
        <nav class="tabs" role="tablist"></nav><section class="content"></section></div></main>`;
      this.shadowRoot.addEventListener("click", (ev) => this._onClick(ev));
      this.shadowRoot.addEventListener("change", (ev) => this._onChange(ev));
      this._skeleton = true;
    }
    const $ = (sel) => this.shadowRoot.querySelector(sel);
    const { module, tab } = this._location();

    $("header").innerHTML = `<div class="identity"><ha-icon icon="mdi:home-thermometer"></ha-icon>
        <div><h1>ZEAL</h1><p class="muted">Core ${escapeHtml(this._info?.core_version || "")}</p></div></div>`;
    $(".banner").innerHTML = this._info && !this._info.physical_control
      ? `<div class="dev-banner"><ha-icon icon="mdi:flask-outline"></ha-icon><div><strong>Development build</strong>
         <p>Simulation and monitor only. No physical equipment is controlled.</p></div></div>` : "";

    if (this._error) {
      $(".switcher").innerHTML = ""; $(".tabs").innerHTML = "";
      $(".content").innerHTML = `<zeal-empty-state icon="mdi:alert" heading="ZEAL Core unavailable">${escapeHtml(this._error)}</zeal-empty-state>`;
      return;
    }

    const showSwitcher = this._modules.length > 1;
    $(".switcher").hidden = !showSwitcher;
    $(".switcher").innerHTML = showSwitcher ? [{ module_id: HOME, name: "Home", icon: "mdi:home" }, ...this._modules]
      .map((m) => `<button class="chip ${m.module_id === module ? "active" : ""}" data-module="${escapeHtml(m.module_id)}"
          aria-pressed="${m.module_id === module}"><ha-icon icon="${escapeHtml(m.icon)}"></ha-icon>${escapeHtml(m.name)}</button>`).join("") : "";

    // With a single module the switcher is hidden; its tabs join Home's.
    let tabs = this._tabs(module).map((t) => ({ ...t, module }));
    if (!showSwitcher && this._modules.length === 1) {
      const only = this._modules[0].module_id;
      const home = this._tabs(HOME).map((t) => ({ ...t, module: HOME }));
      const moduleTabs = this._tabs(only).map((t) => ({ ...t, module: only }));
      const titles = new Set(moduleTabs.map((t) => t.title));
      // Avoid two tabs with the same name (e.g. module Setup and Core Setup).
      const rest = home.slice(1).map((t) => (titles.has(t.title) ? { ...t, title: `ZEAL ${t.title.toLowerCase()}` } : t));
      tabs = [home[0], ...moduleTabs, ...rest];
    }
    $(".tabs").innerHTML = tabs.map((t) => `<button class="tab ${t.module === module && t.id === tab ? "active" : ""}"
        role="tab" data-module="${escapeHtml(t.module)}" data-tab="${escapeHtml(t.id)}">${escapeHtml(t.title)}</button>`).join("");

    const content = $(".content");
    if (module === HOME && tab === "overview") this._renderOverview(content);
    else if (module === HOME && tab === "setup") this._renderSetup(content);
    else this._renderModuleTab(content, module, tab);
  }

  _renderOverview(content) {
    if (!this._modules.length) {
      content.innerHTML = `<zeal-empty-state icon="mdi:puzzle-outline" heading="No modules installed">
        Install a ZEAL module (for example Hot Water) and it will appear here.</zeal-empty-state>`;
      return;
    }
    const grid = document.createElement("div");
    grid.className = "grid";
    for (const m of this._modules) {
      const cardView = (m.views || []).find((v) => v.placement === "overview_card");
      const wrapper = document.createElement("div");
      wrapper.className = "overview-item";
      wrapper.dataset.openModule = m.module_id;
      if (cardView && cardView.module_url) wrapper.append(this._viewElement(m, cardView));
      else wrapper.innerHTML = this._genericCard(m);
      grid.append(wrapper);
    }
    content.replaceChildren(grid);
  }

  _genericCard(m) {
    const items = m.status?.items || [];
    return `<section class="card"><div class="row"><ha-icon icon="${escapeHtml(m.icon)}"></ha-icon>
      <h3>${escapeHtml(m.name)}</h3><span class="spacer"></span><span class="pill">${escapeHtml(MODE_LABELS[m.mode] || m.mode)}</span></div>
      <p class="muted">${escapeHtml(m.status?.summary || "No status yet")}</p>
      ${items.map((i) => `<div class="row"><zeal-status-chip state="${escapeHtml(i.state)}"></zeal-status-chip>${escapeHtml(i.label)}</div>`).join("")}
      ${m.last_error ? `<p class="error">${escapeHtml(this._reason(m, m.last_error))}</p>` : ""}</section>`;
  }

  _renderModuleTab(content, moduleId, tabId) {
    const m = this._modules.find((x) => x.module_id === moduleId);
    if (!m) { content.innerHTML = ""; return; }
    const view = this._tabs(moduleId).find((t) => t.id === tabId)?.view;
    if (view && view.module_url) { content.replaceChildren(this._viewElement(m, view)); return; }
    content.innerHTML = `<div class="grid">${(m.status?.items || []).map((_, idx) => `<zeal-readiness-card data-idx="${idx}"></zeal-readiness-card>`).join("")}</div>`;
    content.querySelectorAll("zeal-readiness-card").forEach((el) => {
      el.reasons = { ...this._info?.core_reasons, ...m.reason_codes };
      el.item = m.status.items[Number(el.dataset.idx)];
    });
  }

  async _renderSetup(content) {
    const rows = this._modules.map((m) => `<tr><td><ha-icon icon="${escapeHtml(m.icon)}"></ha-icon> ${escapeHtml(m.name)}</td>
        <td>${escapeHtml(m.version)}</td><td>${escapeHtml(m.contract_version)}</td>
        <td><select data-mode-for="${escapeHtml(m.module_id)}" aria-label="Operating mode for ${escapeHtml(m.name)}">
          ${(this._info?.allowed_modes || []).map((mode) => `<option value="${mode}" ${mode === m.mode ? "selected" : ""}>${MODE_LABELS[mode] || mode}</option>`).join("")}
        </select></td>
        <td><strong>${escapeHtml(m.health || "pending")}</strong>
          ${m.last_error ? `<div class="error">${escapeHtml(this._reason(m, m.last_error))}</div>` : ""}
          <div class="muted small">Last success ${m.last_evaluated ? escapeHtml(new Date(m.last_evaluated).toLocaleString()) : "Never"}</div>
          ${m.diagnostics ? `<div class="small">Errors ${Number(m.diagnostics.errors)} · Timeouts ${Number(m.diagnostics.timeouts)} · Consecutive faults ${Number(m.diagnostics.consecutive_faults)}</div>
          <div class="small">Equipment ${escapeHtml(m.diagnostics.equipment.join(", ") || "None")}</div>` : ""}</td></tr>`).join("");
    const tariff = this._info?.tariff;
    content.innerHTML = `
      <section class="card"><h3>Modules</h3>
        ${this._modules.length ? `<div class="table-wrap"><table><thead><tr><th>Module</th><th>Version</th><th>Contract</th><th>Mode</th><th>Health</th></tr></thead>
        <tbody>${rows}</tbody></table></div>
        <p class="muted small">${Object.entries(MODE_HELP).map(([k, v]) => `<strong>${MODE_LABELS[k]}:</strong> ${v}`).join(" · ")} Active control is not available in this build.</p>`
        : `<p class="muted">No modules installed.</p>`}</section>
      <section class="card"><h3>Tariff${tariff?.estimate ? ' <span class="pill">Estimate</span>' : ""}</h3>
        <p class="muted">Standard ${tariff ? (tariff.standard_price * 100).toFixed(2) : "–"}p/kWh${(tariff?.windows || [])
          .map((w) => ` · ${escapeHtml(w.label || "Window")} ${escapeHtml(w.start)}–${escapeHtml(w.end)} ${(w.price * 100).toFixed(2)}p/kWh`).join("")}</p></section>
      <section class="card"><div class="row"><h3>Recent decisions</h3><span class="spacer"></span>
        <button class="secondary" data-action="refresh-audit">Refresh</button></div><div class="audit">Loading…</div></section>`;
    await this._loadAudit();
  }

  async _loadAudit() {
    const box = this.shadowRoot.querySelector(".audit");
    if (!box) return;
    try {
      const entries = (await this._hass.callWS({ type: "zeal/core/audit", limit: 50 })).reverse();
      box.innerHTML = entries.length ? `<ul class="audit-list">${entries.map((e) => {
        const m = this._modules.find((x) => x.module_id === e.source);
        const reasons = (e.reason_codes || []).map((c) => this._reason(m, c).replace("{mode}", e.mode || "read-only")).join(" ");
        return `<li><time>${escapeHtml(new Date(e.when).toLocaleString())}</time>
          <strong>${escapeHtml(m?.name || e.source)}</strong> ${escapeHtml(this._eventText(e))}
          ${reasons ? `<div class="muted">${escapeHtml(reasons)}</div>` : ""}</li>`;
      }).join("")}</ul>` : `<p class="muted">No decisions recorded yet.</p>`;
    } catch (err) {
      box.innerHTML = `<p class="error">${escapeHtml(err?.message || "Could not load decisions")}</p>`;
    }
  }

  _eventText(e) {
    switch (e.event) {
      case "intent.outcome": {
        const result = {confirmed: "applied in simulation", would_have: "preview only", rejected: "rejected"};
        const change = e.requested && e.requested !== e.action ? e.requested + " → " : "";
        return `${e.target} · ${result[e.outcome] || e.outcome} · ${change}${e.action} (${e.priority})`;
      }
      case "intent.superseded": return `${e.target} · superseded · ${e.action}`;
      case "module.recovered": return "controller recovered";
      case "module.recovery_monitor": return "started in Monitor after a settings problem";
      case "module.registered": return `registered, mode ${MODE_LABELS[e.mode] || e.mode}`;
      case "module.unregistered": return `removed (${e.reason})`;
      case "module.mode_changed": return `mode changed to ${MODE_LABELS[e.mode] || e.mode}`;
      case "module.fault": return "skipped this cycle";
      default: return e.event;
    }
  }

  _reason(module, code) {
    return module?.reason_codes?.[code] || this._info?.core_reasons?.[code] || code;
  }

  // --------------------------------------------------------- module views
  _viewElement(module, view) {
    const key = `${module.module_id}:${view.view_id}`;
    let el = this._elements.get(key);
    if (!el) {
      el = document.createElement("div");
      el.className = "view-host";
      el.innerHTML = `<p class="muted">Loading ${escapeHtml(view.title)}…</p>`;
      this._elements.set(key, el);
      this._load(view.module_url).then(() => {
        if (!customElements.get(view.element)) throw new Error(`${view.element} is not defined`);
        const inner = document.createElement(view.element);
        el.replaceChildren(inner);
        el._inner = inner;
        this._setProps(inner, module);
      }).catch((err) => {
        el.innerHTML = `<p class="error">Could not load ${escapeHtml(view.title)}: ${escapeHtml(err.message)}</p>`;
      });
    } else if (el._inner) {
      this._setProps(el._inner, module);
    }
    return el;
  }

  _load(url) {
    if (!this._loaded.has(url)) this._loaded.set(url, import(url));
    return this._loaded.get(url);
  }

  _setProps(el, module) {
    el.hass = this._hass;
    el.narrow = this._narrow;
    el.zeal = this._client(module);
  }

  _client(module) {
    const hass = this._hass;
    return {
      module,
      reasons: { ...this._info?.core_reasons, ...module.reason_codes },
      isAdmin: !!this._info?.is_admin,
      callWS: (name, payload = {}) => hass.callWS({ type: `zeal/${module.module_id}/${name}`, ...payload }),
      openModule: (tab) => this._navigate(module.module_id, tab),
      openDiagnose: () => {},  // reserved (DGN-001)
    };
  }

  _updateElements() {
    for (const [key, host] of this._elements) {
      const module = this._modules.find((m) => m.module_id === key.split(":")[0]);
      if (host._inner && module) this._setProps(host._inner, module);
    }
  }

  // ----------------------------------------------------------------- events
  _onClick(ev) {
    const target = ev.target.closest("button, .overview-item");
    if (!target) return;
    if (target.dataset.module && target.classList.contains("chip")) {
      this._navigate(target.dataset.module, null);
    } else if (target.dataset.tab) {
      this._navigate(target.dataset.module, target.dataset.tab);
    } else if (target.dataset.action === "refresh-audit") {
      this._loadAudit();
    } else if (target.dataset.openModule && !ev.target.closest("button, a, input, select")) {
      this._navigate(target.dataset.openModule, null);
    }
  }

  async _onChange(ev) {
    const select = ev.target.closest("select[data-mode-for]");
    if (!select) return;
    const moduleId = select.dataset.modeFor;
    select.disabled = true;
    try {
      await this._hass.callWS({ type: "zeal/core/set_mode", module_id: moduleId, mode: select.value });
    } catch (err) {
      alert(err?.message || "Could not change mode");  // eslint-disable-line no-alert
    } finally {
      select.disabled = false;
      this._loadAudit();
    }
  }
}

const STYLES = `
  :host { min-height:100%; background:var(--primary-background-color); }
  main { padding:24px 18px 110px; }
  .shell { max-width:1500px; margin:0 auto; }
  header { display:flex; align-items:center; justify-content:space-between; gap:24px; margin-bottom:14px; }
  .identity { display:flex; align-items:center; gap:14px; }
  .identity ha-icon { --mdc-icon-size:44px; color:var(--primary-color); }
  h1 { font-size:30px; line-height:1; margin:0 0 6px; letter-spacing:.02em; }
  .identity p { margin:0; }
  .dev-banner { display:flex; gap:13px; align-items:center; padding:12px 16px; margin:0 0 16px; border:1px solid var(--warning-color, #f4b400);
    border-radius:10px; background:color-mix(in srgb, var(--warning-color, #f4b400) 12%, var(--card-background-color)); }
  .dev-banner p { margin:3px 0 0; color:var(--secondary-text-color); }
  .switcher { display:flex; gap:8px; overflow-x:auto; padding:2px 0 10px; scrollbar-width:thin; }
  .chip { display:inline-flex; align-items:center; gap:7px; flex:none; min-height:36px; border-radius:999px; padding:0 14px;
    background:var(--card-background-color); border:1px solid var(--divider-color); color:var(--primary-text-color); }
  .chip ha-icon { --mdc-icon-size:18px; }
  .chip.active { background:var(--primary-color); border-color:var(--primary-color); color:var(--text-primary-color, white); }
  .tabs { display:flex; gap:8px; margin-bottom:22px; border-bottom:1px solid var(--divider-color); overflow-x:auto; }
  .tab { appearance:none; background:transparent; border:0; border-bottom:3px solid transparent; border-radius:0; color:var(--secondary-text-color); padding:12px 18px; flex:none; }
  .tab.active { border-bottom-color:var(--primary-color); color:var(--primary-color); font-weight:600; }
  .content > .card, .content section.card { margin-bottom:16px; }
  .overview-item { cursor:pointer; }
  .table-wrap { overflow-x:auto; }
  table { width:100%; border-collapse:collapse; }
  th, td { text-align:left; padding:9px 8px; border-bottom:1px solid var(--divider-color); vertical-align:middle; }
  th { color:var(--secondary-text-color); font-weight:500; font-size:13px; }
  .small { font-size:12px; line-height:1.5; margin-top:10px; }
  .audit-list { list-style:none; margin:0; padding:0; }
  .audit-list li { padding:8px 0; border-bottom:1px solid var(--divider-color); }
  .audit-list time { color:var(--secondary-text-color); font-size:12px; margin-right:8px; }
  @media (max-width: 600px) { main { padding:16px 10px 90px; } .tab { padding:12px 10px; } h1 { font-size:24px; } }
`;

if (!customElements.get("zeal-core-panel")) customElements.define("zeal-core-panel", ZealCorePanel);
