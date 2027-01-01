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
        (msg) => { this._installed = msg.modules || []; this._modules = this._installed.filter(m=>m.enabled !== false); this._render(); },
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
    if (module === HOME && parts[1] === "schedule") {
      const owners = this._modules.filter(m => Object.keys(m.schedule_labels || {}).length);
      if (owners.length === 1) module = owners[0].module_id;
      else parts[1] = "holidays";
    }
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
      if (this._info?.is_admin) tabs.push({ id: "holidays", title: "Holidays" }, { id: "setup", title: "Setup" });
      return tabs;
    }
    const module = this._modules.find((m) => m.module_id === moduleId);
    const views = (module?.views || []).filter((v) => v.placement === "tab");
    const tabs = views.map(v => ({id:v.view_id,title:v.title,view:v}));
    if (!tabs.length) tabs.push({id:"status",title:"Overview"});
    if (this._info?.is_admin && Object.keys(module?.schedule_labels || {}).length) {
      tabs.splice(1, 0, {id:"schedule",title:"Schedule"}, {id:"overrides",title:"Overrides"});
    }
    return tabs;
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

    $(".switcher").setAttribute("aria-label", "ZEAL modules");
    $(".switcher").innerHTML = [{ module_id: HOME, name: "Home", icon: "mdi:home" }, ...this._modules]
      .map(m => `<button class="chip ${m.module_id === module ? "active" : ""}" data-module="${escapeHtml(m.module_id)}"
          aria-pressed="${m.module_id === module}"><ha-icon icon="${escapeHtml(m.icon)}"></ha-icon>${escapeHtml(m.name)}</button>`).join("");
    const tabs = this._tabs(module).map(t => ({ ...t, module }));
    $(".tabs").innerHTML = tabs.map((t) => `<button class="tab ${t.module === module && t.id === tab ? "active" : ""}"
        role="tab" aria-selected="${t.id === tab}" data-module="${escapeHtml(t.module)}" data-tab="${escapeHtml(t.id)}">${escapeHtml(t.title)}</button>`).join("");

    const content = $(".content");
    if (module === HOME && tab === "holidays" && this._info?.is_admin) {
      if (!content.querySelector("[data-holidays]")) {
        const schedule = controls(this._hass, false);
        schedule.dataset.holidays = "true";
        content.replaceChildren(schedule);
      }
    }
    else if (module === HOME && tab === "overview") this._renderOverview(content);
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
    if (this._info?.is_admin && ["schedule","overrides"].includes(tabId) && Object.keys(m.schedule_labels || {}).length) {
      const key = moduleId + "/" + tabId;
      if (content.firstElementChild?.dataset.editor === key) return;
      const editor = weeklyEditor(this._hass, m, tabId === "overrides");
      editor.dataset.editor = key;
      content.replaceChildren(editor);
      if (tabId === "overrides" && m.cylinder_boost) {
        const boost = controls(this._hass, true);
        boost.addEventListener("saved", () => editor.reload());
        editor.addEventListener("saved", () => boost.reload());
        content.append(boost);
      }
      return;
    }
    const view = this._tabs(moduleId).find((t) => t.id === tabId)?.view;
    if (view && view.module_url) { content.replaceChildren(this._viewElement(m, view)); return; }
    content.innerHTML = `<div class="grid">${(m.status?.items || []).map((_, idx) => `<zeal-readiness-card data-idx="${idx}"></zeal-readiness-card>`).join("")}</div>`;
    content.querySelectorAll("zeal-readiness-card").forEach((el) => {
      el.reasons = { ...this._info?.core_reasons, ...m.reason_codes };
      el.item = m.status.items[Number(el.dataset.idx)];
    });
  }

  async _renderSetup(content) {
    const installed = this._installed || [];
    const rows = installed.map((m) => `<tr><td><label><input type="checkbox" data-enable="${escapeHtml(m.module_id)}" ${m.enabled ? "checked" : ""}> Enabled</label>
          <div role="status" class="small"></div></td><td><ha-icon icon="${escapeHtml(m.icon)}"></ha-icon> ${escapeHtml(m.name)}</td>
        <td>${escapeHtml(m.version)}</td><td>${escapeHtml(m.contract_version)}</td>
        <td><select ${m.enabled ? "" : "disabled"} data-mode-for="${escapeHtml(m.module_id)}" aria-label="Operating mode for ${escapeHtml(m.name)}">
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
        ${installed.length ? `<div class="table-wrap"><table><thead><tr><th>Use in ZEAL</th><th>Module</th><th>Version</th><th>Contract</th><th>Mode</th><th>Health</th></tr></thead>
        <tbody>${rows}</tbody></table></div>
        <p class="muted small">${Object.entries(MODE_HELP).map(([k, v]) => `<strong>${MODE_LABELS[k]}:</strong> ${v}`).join(" · ")} Active control is not available in this build.</p>`
        : `<p class="muted">No modules installed.</p>`}</section>
      <section class="card"><h3>Tariff${tariff?.estimate ? ' <span class="pill">Estimate</span>' : ""}</h3>
        <p class="muted">Standard ${tariff ? (tariff.standard_price * 100).toFixed(2) : "–"}p/kWh${(tariff?.windows || [])
          .map((w) => ` · ${escapeHtml(w.label || "Window")} ${escapeHtml(w.start)}–${escapeHtml(w.end)} ${(w.price * 100).toFixed(2)}p/kWh`).join("")}</p></section>
      <section class="card"><div class="row"><h3>Recent decisions</h3><span class="spacer"></span>
        <button class="secondary" data-action="refresh-audit">Refresh</button></div><div class="audit">Loading…</div></section>`;
    if (tariff) {
      this._tariffEditor ??= tariffEditor(this._hass, tariff, saved => {
        this._info.tariff = saved;
        this._render();
      });
      content.querySelectorAll("section")[1].append(this._tariffEditor);
    }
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
      this._load(view.module_url + (view.module_url.includes("?") ? "&" : "?") + "v=" + encodeURIComponent(module.version)).then(() => {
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
      setCylinderBoost: module.cylinder_boost ? async (on) => {
        const type = "zeal/core/schedule";
        const plan = await hass.callWS({ type });
        return hass.callWS({ type, change: {
          action: on ? "boost" : "cancel_boost", revision: plan.revision || 0,
        }});
      } : null,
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
    const toggle = ev.target.closest("input[data-enable]");
    if (toggle) {
      const id = toggle.dataset.enable;
      const enabled = toggle.checked;
      const module = this._installed.find(m=>m.module_id === id);
      if (!enabled && !confirm("Disable " + module.name + " in ZEAL? Virtual activity will stop and temporary target selections will end. Weekly schedules, settings and history will be kept.")) {
        toggle.checked = true;
        return;
      }
      toggle.disabled = true;
      const feedback = toggle.closest("td").querySelector("[role=status]");
      feedback.textContent = "Saving…";
      try {
        await this._hass.callWS({type:"zeal/core/set_enabled",module_id:id,enabled});
        if (enabled) this._navigate(id,"setup");
      } catch (err) {
        toggle.checked = !enabled;
        feedback.textContent = err.message || "Could not save module state.";
        feedback.className = "error";
      } finally { toggle.disabled = false; }
      return;
    }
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

// Administrative simulation controls. All dates use the site clock.
function controls(hass, compact) {
  const root = document.createElement('section');
  root.className = 'card';
  root.style.cssText = 'margin:12px 0;max-width:720px';
  const options = (count, step) => Array.from({length:count}, (_,i)=>'<option>'+String(i*step).padStart(2,'0')+'</option>').join('');
  const time = (id,title) => '<fieldset style="border:0;padding:8px 0;min-width:0" id="'+id+'"><legend>'+title+'</legend><div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap"><input aria-label="'+title+' date" type="date" required><select aria-label="'+title+' hour">'+options(24,1)+'</select> : <select aria-label="'+title+' minute">'+options(12,5)+'</select></div></fieldset>';
  root.innerHTML = '<h3>'+(compact?'Hot water boost':'Holiday schedule')+' · Simulation</h3>' +
    (compact ? '<p id="summary"></p><button id="boost" disabled>Boost now</button>' :
    '<p>One schedule for heating and hot water. Routine DHW pauses while away. Hygiene cycles remain independent. No commands go to Vaillant.</p><div id="list"></div><form><h4 id="title">New holiday</h4><p id="zone"></p><label><input id="now" type="checkbox"> Start now</label>'+time('start','Departure')+time('end','Return')+'<label>Heating minimum (°C) <input id="floor" type="number" min="5" max="25" step="0.5" value="12" required></label><p class="muted">Heating minimum is a planning value. No room heating is controlled.</p><button type="submit" disabled>Save holiday</button> <button type="reset" class="secondary">Clear form</button></form>')+'<div role="status" hidden></div>';
  const q = s=>root.querySelector(s), output=q('[role=status]'), form=q('form');
  root.querySelectorAll('select,input:not([type=checkbox])').forEach(el=>el.style.cssText='padding:9px;border-radius:6px;color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);font:inherit;max-width:100%');
  let data, editing, busy=false;
  const notice=(message,error=false)=>{output.hidden=false;output.textContent=message;output.style.cssText='padding:12px;margin-top:10px;border-radius:8px;'+(error?'background:#ffe1de;color:#861609':'background:#d8f6e3;color:#11542b');if(error)output.scrollIntoView({block:'nearest'});};
  function parts(ts) {
    const dt = new Intl.DateTimeFormat('en-GB',{timeZone:data.zone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
    const v=Object.fromEntries(dt.formatToParts(new Date(ts*1000)).map(p=>[p.type,p.value]));
    return [v.year+'-'+v.month+'-'+v.day,v.hour,v.minute];
  }
  const fmt=ts=>{const [d,h,m]=parts(ts);return d.split('-').reverse().join('/')+' '+h+':'+m;};
  const fields=id=>Array.from(q('#'+id).querySelectorAll('input,select'));
  function render(){
    if(compact){
      const on=data.boost_until>data.now;
      q('#summary').textContent=data.active?'Holiday active until '+fmt(data.active.end)+' · Boost unavailable':on?'Boost requested until '+fmt(data.boost_until):'Up to one hour at the normal cylinder target.';
      q('#boost').textContent=on?'Cancel boost':'Boost now';
      q('#boost').disabled=!!data.active;
      q('#boost').onclick=()=>send({action:on?'cancel_boost':'boost'});
      return;
    }
    q('#zone').textContent=data.zone+' · Five-minute intervals';
    q('[type=submit]').disabled=false;
    q('#list').textContent=data.holidays.length?'':'No upcoming holidays.';
    for(const row of data.holidays){
      const live=row.start<=data.now;
      const div=document.createElement('div');div.style.cssText='padding:14px 0;border-bottom:1px solid var(--divider-color)';
      const p=document.createElement('p');p.textContent=(live?'Active':'Scheduled')+' · '+fmt(row.start)+' – '+fmt(row.end)+' · '+row.floor+' °C';div.append(p);
      function btn(label,fn){const b=document.createElement('button');b.className='secondary';b.textContent=label;b.onclick=fn;div.append(b);}
      btn('Edit',()=>{editing=row.key;q('#title').textContent='Edit holiday';q('#now').checked=false;q('#now').disabled=live;q('#start').disabled=live;for(const k of ['start','end'])fields(k).forEach((el,i)=>el.value=parts(row[k])[i]);q('#floor').value=row.floor;output.hidden=true;});
      btn(live?'End now':'Cancel holiday',()=>{if(confirm('Remove this simulated holiday?'))send({action:'remove',key:row.key});});q('#list').append(div);
    }
  }
  async function send(change){
    if(busy)return;busy=true;
    if(change)notice('Saving…');
    try{
      data=await hass.callWS({type:'zeal/core/schedule',...(change?{change:{...change,revision:data.revision||0}}:{})});
      if(change){root.dispatchEvent(new Event('saved'));form?.reset();notice('Saved in simulation. No live equipment changed.');}
      render();
    }catch(e){notice((change?'Not saved. ':'Unable to load. ')+(e.message||String(e)),true);}finally{busy=false;}
  }
  if(form){
    q('#now').onchange=()=>q('#start').disabled=q('#now').checked;
    form.onreset=()=>{editing=undefined;q('#title').textContent='New holiday';q('#now').disabled=q('#start').disabled=false;output.hidden=true;};
    form.addEventListener('invalid',e=>notice('Not saved. '+(e.target.getAttribute('aria-label')||'Heating minimum')+' — '+e.target.validationMessage,true),true);
    form.onsubmit=e=>{e.preventDefault();const read=id=>{const [d,h,m]=fields(id).map(el=>el.value);return d+'T'+h+':'+m;};send({action:'save',key:editing,now:q('#now').checked||q('#now').disabled,start:read('start'),end:read('end'),floor:q('#floor').valueAsNumber});};
  }
  const timer=setInterval(()=>{
    if(!root.isConnected){clearInterval(timer);return;}
    if(!data||busy||compact||editing)return;
    const now=Date.now()/1000;
    if(data.holidays.some(r=>(r.start>data.now&&r.start<=now)||(r.end>data.now&&r.end<=now)))send();
  },15000);
  root.reload = () => { if (!editing) send(); };
  send();return root;
}

// Independent drafts keep the revision they were loaded from, even if another
// editor changes the shared schedule while a user is editing.
function weeklyEditor(hass, module, overrides) {
  const root = document.createElement("section");
  root.className = "card";
  root.style.maxWidth = "720px";
  const days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
  const clock = (n, step = 1) => Array.from({length:n}, (_, i) =>
    `<option>${String(i * step).padStart(2, "0")}</option>`).join("");
  root.innerHTML = `<h3 id="editorTitle"></h3>
    <label id="targetLabel">Target <select id="target"></select></label>
    <p id="preview"></p><div id="weekly">
    <p class="muted">Each setting lasts until the next change, including across empty days.
    Enabling a profile replaces routine optimisation for this target. Safety limits, holiday,
    boost and comfort protection still apply.</p>
    <fieldset disabled style="border:0;padding:0;min-width:0">

      <label><input type="checkbox" id="enabled"> Enable schedule</label>

      <div id="days" style="display:flex;flex-wrap:wrap;gap:4px"></div>
      <h4 id="day"></h4><div id="timeline"></div>
      <h4>Edit changes</h4><div id="rows"></div>
      <button class="secondary" id="add">Add change</button>
      <p><label>Copy this day to <select id="copyTo"></select></label>
      <button id="copy" class="secondary">Copy</button></p>
      <button id="save">Save week</button>
    </fieldset>
    </div><div role="status" style="padding:10px 0"></div>
    <button id="reload" class="secondary">Reload saved week</button>
    <fieldset id="temporary" disabled style="border:0;padding:0;min-width:0">
      <h4>Temporary schedule</h4>
      <p>Applies to this target only. Home Day follows a weekend timetable. Working from home takes precedence over Home Day. Manual changes take precedence over both. Away takes priority over routine schedules.</p>
      <div id="active"></div>
      <label>Use <select id="kind"><option value="home">Home Day</option>
        <option value="wfh">Working from home</option><option value="manual">Manual temperature</option></select></label>
      <label id="whichDay"><select aria-label="Day" id="when"><option value="today">Today from now</option><option value="tomorrow">Tomorrow</option></select></label>
      <label id="reference">Follow <select id="source"><option value="sunday">Sunday</option><option value="saturday">Saturday</option><option value="normal">Normal day</option><option value="fixed">Fixed temperature</option></select></label>
      <label id="fixed" hidden>Target °C <input id="degrees" type="number" step="0.1"></label>
      <label id="length" hidden>Duration <select id="duration"><option value="1">1 hour</option><option value="2">2 hours</option><option value="4">4 hours</option><option value="next">Until next weekly change</option></select></label>
      <label id="until" hidden>End <select aria-label="End hour" id="hour">${clock(24)}</select> : <select aria-label="End minute" id="minute">${clock(12,5)}</select></label>
      <p><button id="apply">Apply temporary schedule</button></p>
      <div id="feedback" role="status"></div>
    </fieldset>`;
  const q = s => root.querySelector(s);
  const message = (text, error=false) => {
    const box = q("[role=status]");
    box.textContent = text;
    box.style.cssText = error ? "padding:12px;background:#ffe1de;color:#861609;border-radius:6px" : "padding:10px 0";
  };
  q("#weekly").hidden = overrides;
  q("#temporary").hidden = !overrides;
  q("#editorTitle").textContent = module.name + (overrides ? " · Overrides" : " · Weekly schedule");
  q("#reload").textContent = overrides ? "Refresh overrides" : "Reload saved week";
  let data, target, week, day, dirty = false;
  const mark = () => { dirty = true; message("Unsaved changes"); drawTimeline(); };
  const discard = () => !dirty || confirm("Discard unsaved weekly changes?");
  function drawTimeline() {
    const box = q("#timeline");
    box.replaceChildren();
    const [min,max] = data.targets[target];
    const sorted = i => [...week[i]].sort((a,b)=>a.at.localeCompare(b.at));
    const rows = sorted(day);
    if (!week.some(d=>d.length)) {
      box.textContent = "No weekly temperatures have been set. Add a change below or copy another day.";
      return;
    }
    if (week.some(d=>d.some(r=>!Number.isFinite(r.value) || r.value<min || r.value>max) ||
        new Set(d.map(r=>r.at)).size !== d.length)) {
      box.textContent = "Complete each temperature and use a different time for every change to preview the day.";
      return;
    }
    if (rows[0]?.at !== "00:00") {
      for(let offset=1;offset<=7;offset++) {
        const i=(day+7-offset)%7, previous=sorted(i).at(-1);
        if (previous) { rows.unshift({at:"00:00",value:previous.value,from:days[i]}); break; }
      }
    }
    const caption=document.createElement("p");
    caption.textContent = dirty ? "Unsaved weekly preview" : q("#enabled").checked ?
      "Requested weekly temperatures before overrides and equipment limits" : "Saved week · inactive";
    const bar=document.createElement("div");
    bar.style.cssText="display:flex;height:24px;overflow:hidden;border-radius:6px";
    bar.setAttribute("aria-hidden","true");
    const ticks=document.createElement("div");
    ticks.style.cssText="display:flex;justify-content:space-between;font-size:12px;margin:5px 0 12px";
    for (const time of ["00:00","06:00","12:00","18:00","24:00"]) {
      const label=document.createElement("span"); label.textContent=time; ticks.append(label);
    }
    const table=document.createElement("table");
    table.innerHTML="<thead><tr><th>From</th><th>Until</th><th>Target</th><th>Source</th></tr></thead>";
    const body=table.createTBody();
    const minutes=t=>Number(t.slice(0,2))*60+Number(t.slice(3));
    rows.forEach((row,index)=>{
      const end=rows[index+1]?.at || "24:00";
      const color="hsl("+Math.round(210-195*(row.value-min)/(max-min))+" 72% 42%)";
      const segment=document.createElement("div");
      segment.style.cssText="background:"+color+";flex:"+ (minutes(end)-minutes(row.at)) +";box-shadow:inset 1px 0 #ffffffaa";
      bar.append(segment);
      const tr=body.insertRow();
      for (const value of [row.at,end,row.value+" °C",row.from ? "From "+row.from : "Weekly"]) tr.insertCell().textContent=value;
      tr.cells[0].style.borderLeft="5px solid "+color;
    });
    const scroll=document.createElement("div");
    scroll.className="table-wrap";scroll.append(table);
    box.append(caption,bar,ticks,scroll);
  }
  function renderDay() {
    const [min, max] = data.targets[target];
    q("#day").textContent = days[day];
    drawTimeline();
    q("#days").replaceChildren();
    q("#copyTo").replaceChildren();
    days.forEach((name, i) => {
      const b = document.createElement("button");
      b.className = i === day ? "" : "secondary";
      b.textContent = name.slice(0,3) + " (" + week[i].length + ")";
      b.setAttribute("aria-pressed", String(i === day));
      b.onclick = () => { day = i; renderDay(); };
      q("#days").append(b);
      if (i !== day) q("#copyTo").add(new Option(name, i));
    });
    q("#rows").replaceChildren();
    week[day].forEach((row, i) => {
      const line = document.createElement("div");
      line.style.cssText = "display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:10px 0";
      line.innerHTML = `<select aria-label="Hour ${i+1}">${clock(24)}</select> :
        <select aria-label="Minute ${i+1}">${clock(12,5)}</select>
        <input aria-label="Temperature ${i+1}" type="number" step="0.1" style="width:6em"> °C <small class="muted">Allowed ${min}–${max} °C</small>
        <button class="secondary">Remove</button>`;
      const [h,m] = line.querySelectorAll("select");
      [h.value, m.value] = row.at.split(":");
      h.onchange = m.onchange = () => { row.at = h.value + ":" + m.value; mark(); };
      const input = line.querySelector("input");
      Object.assign(input, {min, max, value:row.value ?? ""});
      input.oninput = () => { row.value = Number.isFinite(input.valueAsNumber) ? input.valueAsNumber : null; mark(); };
      line.querySelector("button").onclick = () => { week[day].splice(i,1); mark(); renderDay(); };
      q("#rows").append(line);
    });
    root.querySelectorAll("select,input[type=number]").forEach(el => {
      el.style.cssText += ";padding:8px;color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:6px";
    });
  }
  const kinds = {home:"Home Day",wfh:"Working from home",manual:"Manual"};
  const temporaryFields = () => {
    const kind = q("#kind").value;
    q("#length").hidden = kind !== "manual";
    q("#until").hidden = kind !== "wfh";
    q("#reference").hidden = q("#whichDay").hidden = kind === "manual";
    q("#fixed").hidden = kind !== "manual" && q("#source").value !== "fixed";
  };
  q("#hour").value = "18";
  q("#kind").onchange = () => {
    q("#source").value = q("#kind").value === "home" ? "sunday" : "normal";
    temporaryFields();
  };
  q("#source").onchange = temporaryFields;
  q("#apply").onclick = () => {
    const kind = q("#kind").value;
    if (data.selections?.[target]?.[kind]?.end > data.now && !confirm("Replace the existing " + kinds[kind] + " period?")) return;
    const duration = q("#duration").value;
    sync(false, {kind, source:q("#source").value, value:q("#degrees").valueAsNumber,
      duration:duration === "next" ? duration : Number(duration),
      tomorrow:q("#when").value === "tomorrow", until:q("#hour").value + ":" + q("#minute").value});
  };
  function selectTarget() {
    target = q("#target").value;
    if (day == null) day = days.indexOf(new Intl.DateTimeFormat("en-GB",{weekday:"long",timeZone:data.zone}).format(new Date(data.now*1000)));
    const saved = data.profiles?.[target];
    week = structuredClone(saved?.days || days.map(() => []));
    q("#enabled").checked = !!saved?.enabled;
    const state = data.weekly_state[target];
    q("#feedback").textContent = "";
    q("#feedback").style.cssText = "";
    q("#temporary").disabled = !saved?.enabled;
    q("#degrees").value = "";
    const [min, max] = data.targets[target];
    Object.assign(q("#degrees"),{min,max,placeholder:min+"–"+max});
    q("#active").replaceChildren();
    const fmt = ts => new Date(ts*1000).toLocaleString("en-GB", {timeZone:data.zone,weekday:"short",hour:"2-digit",minute:"2-digit"});
    for (const [kind,row] of Object.entries(data.selections?.[target] || {})) {
      if (row.end <= data.now) continue;
      const line = document.createElement("p");
      line.textContent = kinds[kind]+" · "+(row.source === "fixed" ? row.value+" °C" : row.source)+" · "+fmt(row.start)+" – "+fmt(row.end)+" ";
      const cancel = document.createElement("button");
      cancel.className = "secondary";
      cancel.textContent = "Cancel " + kinds[kind];
      cancel.onclick = () => sync(false, {kind,cancel:true});
      line.append(cancel);
      q("#active").append(line);
    }
    q("#preview").textContent = data.zone + " · " + (state?.error || (state?.next ?
      `Saved profile at ${fmt(data.now)}: ${state.value} °C · Next ${fmt(state.next.at)} → ${state.next.value} °C` :
      (overrides ? "Enable and save a week under Schedule to use temporary temperatures." : "Weekly schedule disabled")));
    if (data.active) q("#preview").textContent += " · Away is active. Routine targets are paused.";
    dirty = false;
    renderDay();
  }
  q("#target").onchange = () => {
    if (!discard()) { q("#target").value = target; return; }
    selectTarget(); message("");
  };
  q("#enabled").onchange = mark;
  q("#add").onclick = () => {
    const rows = week[day];
    const used = new Set(rows.map(r => r.at));
    for(let i=0; i<288; i++) {
      const t = (360+i*5)%1440;
      const at = [Math.floor(t/60),t%60].map(n=>String(n).padStart(2,"0")).join(":");
      if (!used.has(at)) {
        rows.push({at, value:rows.at(-1)?.value ?? null});
        mark(); renderDay(); return;
      }
    }
    message("All five-minute slots are in use.",true);
  };
  q("#copy").onclick = () => {
    const dest = Number(q("#copyTo").value);
    if (week[dest].length && !confirm("Replace " + days[dest] + " with " + days[day] + "?")) return;
    week[dest] = structuredClone(week[day]);
    mark(); renderDay(); message("Copied to " + days[dest] + ". Save week to apply.");
  };
  async function sync(save=false, temporary=null) {
    const feedback = q("#feedback");
    if (temporary && dirty) {
      feedback.textContent = "Save or reload your weekly edits first.";
      return;
    }
    q("#target").disabled = q("#temporary").disabled = true;
    q("fieldset").disabled = q("#reload").disabled = true;
    message(save ? "Saving…" : "Loading…");
    try {
      const request = {type:"zeal/core/schedule"};
      if (save) request.change = {action:"weekly", target, revision:data.revision || 0,
        profile:{enabled:q("#enabled").checked, days:week}};
      if (temporary) request.change = {action:"temporary",target,revision:data.revision||0,...temporary};
      data = await hass.callWS(request);
      if (request.change) root.dispatchEvent(new Event("saved"));
      q("#target").replaceChildren();
      for (const [key,label] of Object.entries(module.schedule_labels)) {
        if (Object.hasOwn(data.targets,key)) q("#target").add(new Option(label,key));
      }
      q("#targetLabel").hidden = q("#target").length < 2;
      if (!q("#target").length) { message("No installed module offers weekly temperatures."); return; }
      if (Object.hasOwn(module.schedule_labels,target) && Object.hasOwn(data.targets,target)) q("#target").value = target;
      selectTarget();
      message(save ? "Week saved in simulation." : "");
      if (temporary) feedback.textContent = temporary.cancel ? "Cancelled. Schedule recalculated." : "Temporary schedule saved.";
    } catch (err) {
      if (temporary) {
        message("");
        feedback.textContent = "Not saved. " + (err.message || String(err));
        feedback.style.cssText = "background:#ffe1de;color:#861609;padding:12px";
        return;
      }
      message((save ? "Not saved. " : "Unable to load. ") + (err.message || String(err)), true);
    } finally {
      q("#temporary").disabled = !data?.profiles?.[target]?.enabled;
      q("#target").disabled = false;
      q("fieldset").disabled = !q("#target").length;
      q("#reload").disabled = false;
    }
  }
  root.reload = () => { if (!dirty && !q("#reload").disabled) sync(); };
  q("#save").onclick = () => {
    if (!q("#enabled").checked && Object.values(data.selections?.[target] || {}).some(r=>r.end>data.now)
        && !confirm("Disabling this week will also end its temporary selections. Continue?")) return;
    sync(true);
  };
  q("#reload").onclick = () => { if (discard()) sync(); };
  sync();
  return root;
}

function tariffEditor(hass, initial, onSaved) {
  const root = document.createElement("details");
  root.innerHTML = `<summary>Edit fixed electricity rates</summary>
    <fieldset style="border:0;min-width:0;padding:10px 0">
      <label>Standard p/kWh <input type="number" step="any" id="standard"></label>
      <p>Enter cheaper periods in local time. An end earlier than the start means the next day. Leave the list empty for a flat rate.</p>
      <div id="periods"></div>
      <button class="secondary" id="addRate">Add off-peak period</button>
      <button id="saveRate">Save tariff</button>
    </fieldset><div role="status"></div>`;
  const q = s => root.querySelector(s);
  const status = q("[role=status]");
  let revision = initial.revision || 0;
  const pennies = n => Number((n * 100).toFixed(6));
  q("#standard").value = pennies(initial.standard_price);
  function add(window) {
    const row = document.createElement("div");
    row.style.cssText = "display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:12px 0";
    for (const [key, title] of [["start","Start"],["end","End"]]) {
      const label = document.createElement("label");
      label.textContent = title + " ";
      const select = document.createElement("select");
      for (let m=0; m<1440; m+=5) {
        const t = [Math.floor(m/60),m%60].map(x=>String(x).padStart(2,"0")).join(":");
        select.add(new Option(t,t));
      }
      select.value = window[key];
      label.append(select);
      row.append(label);
    }
    const price = document.createElement("input");
    price.type = "number";
    price.step = "any";
    price.style.width = "7em";
    price.setAttribute("aria-label","Off-peak price in pence");
    if (window.price != null) price.value = pennies(window.price);
    const remove = document.createElement("button");
    remove.textContent = "Remove";
    remove.className = "secondary";
    remove.onclick = () => { row.remove(); status.textContent = "Unsaved changes"; };
    row.append(price, "p/kWh", remove);
    q("#periods").append(row);
  }
  initial.windows.forEach(add);
  root.oninput = () => { status.textContent = "Unsaved changes"; };
  q("#addRate").onclick = () => { add({start:"00:00",end:"06:00"}); status.textContent = "Unsaved changes"; };
  q("#saveRate").onclick = async () => {
    const windows = Array.from(q("#periods").children, row => {
      const [start,end] = row.querySelectorAll("select");
      return {start:start.value, end:end.value, price:row.querySelector("input").valueAsNumber / 100};
    });
    const tariff = {standard_price:q("#standard").valueAsNumber / 100, windows};
    q("fieldset").disabled = true;
    status.textContent = "Saving…";
    try {
      const saved = await hass.callWS({type:"zeal/core/set_tariff",revision,tariff});
      revision = saved.revision;
      status.className = "";
      status.textContent = "Tariff saved for simulation.";
      onSaved(saved);
    } catch (err) {
      status.className = "error";
      status.textContent = "Not saved. " + (err.message || String(err));
    } finally { q("fieldset").disabled = false; }
  };
  return root;
}
