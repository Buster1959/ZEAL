// ZEAL Core shared UI components (ZEAL-020 IF-010).
// Native Web Components, no build step, Home Assistant theme variables.
// Visual language carried over from the ZEAL-Heat panel.

export const escapeHtml = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

export const STATE_LABELS = { ok: "OK", at_risk: "At risk", fault: "Fault", unknown: "Unknown" };
export const STATE_ICONS = { ok: "mdi:check-circle", at_risk: "mdi:alert", fault: "mdi:alert-octagon", unknown: "mdi:help-circle" };

export const ZEAL_BASE_STYLES = `
  :host { display:block; color:var(--primary-text-color); font-family:var(--paper-font-body1_-_font-family, Roboto, sans-serif); }
  * { box-sizing:border-box; }
  button, input, select { font:inherit; }
  h1,h2,h3,h4,p { margin-top:0; }
  button { border-radius:6px; border:0; min-height:40px; padding:0 16px; cursor:pointer; }
  button:disabled { opacity:.5; cursor:not-allowed; }
  .primary { background:var(--primary-color); color:var(--text-primary-color, white); }
  .secondary { background:var(--secondary-background-color); color:var(--primary-text-color); border:1px solid var(--divider-color); }
  .text-button { background:transparent; color:var(--primary-color); }
  .card { background:var(--card-background-color); border:1px solid var(--divider-color); box-shadow:var(--ha-card-box-shadow, 0 2px 6px rgba(0,0,0,.08)); border-radius:12px; padding:18px; }
  .muted { color:var(--secondary-text-color); }
  .pill { white-space:nowrap; border-radius:999px; padding:5px 9px; font-size:12px; background:var(--secondary-background-color); }
  .grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(280px, 1fr)); gap:16px; }
  .row { display:flex; align-items:center; gap:12px; }
  .spacer { flex:1; }
  form { max-width:560px; }
  label.field { display:grid; gap:6px; margin-bottom:14px; }
  label.field span { color:var(--secondary-text-color); font-size:13px; }
  input, select { min-height:40px; padding:0 10px; border-radius:6px; border:1px solid var(--divider-color); background:var(--card-background-color); color:var(--primary-text-color); }
  .error { color:var(--error-color); }
`;

const STATE_COLOURS = `
  .ok { --zeal-state:var(--success-color, #2e7d32); }
  .at_risk { --zeal-state:var(--warning-color, #ef6c00); }
  .fault { --zeal-state:var(--error-color, #db4437); }
  .unknown { --zeal-state:var(--secondary-text-color); }
`;

/** Base class for module views: re-renders when hass/zeal/narrow change. */
export class ZealViewElement extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._zeal = null;
    this._narrow = false;
    this._queued = false;
  }
  set hass(v) { this._hass = v; this._queue(); }
  get hass() { return this._hass; }
  set zeal(v) { this._zeal = v; this._queue(); }
  get zeal() { return this._zeal; }
  set narrow(v) { this._narrow = v; this._queue(); }
  get narrow() { return this._narrow; }
  connectedCallback() { this._queue(); }
  _queue() {
    if (this._queued) return;
    this._queued = true;
    queueMicrotask(() => { this._queued = false; if (this.isConnected && this._zeal) this.update(); });
  }
  /** Override: called when data changes. Default renders render() into the shadow root. */
  update() { this.shadowRoot.innerHTML = `<style>${ZEAL_BASE_STYLES}${STATE_COLOURS}${this.styles?.() ?? ""}</style>${this.render()}`; this.afterRender?.(); }
  render() { return ""; }
}

/** Small coloured state indicator. Usage: <zeal-status-chip state="at_risk" label="At risk"> */
class ZealStatusChip extends HTMLElement {
  static get observedAttributes() { return ["state", "label"]; }
  constructor() { super(); this.attachShadow({ mode: "open" }); }
  connectedCallback() { this._render(); }
  attributeChangedCallback() { this._render(); }
  _render() {
    const state = this.getAttribute("state") || "unknown";
    const label = this.getAttribute("label") || STATE_LABELS[state] || state;
    this.shadowRoot.innerHTML = `<style>${STATE_COLOURS}
      span { display:inline-flex; align-items:center; gap:5px; border-radius:999px; padding:4px 9px; font-size:12px; font-weight:600;
             color:var(--zeal-state); background:color-mix(in srgb, var(--zeal-state) 14%, transparent); }
      ha-icon { --mdc-icon-size:15px; }</style>
      <span class="${escapeHtml(state)}"><ha-icon icon="${STATE_ICONS[state] || STATE_ICONS.unknown}"></ha-icon>${escapeHtml(label)}</span>`;
  }
}

/**
 * Readiness card for a ModuleStatus item: label, state, detail, plain-English
 * reasons and a reserved Diagnose button (DGN-001: clearly not yet available).
 * Properties: item {item_id,label,state,reason_codes,detail}, reasons {code: text}
 */
class ZealReadinessCard extends HTMLElement {
  constructor() { super(); this.attachShadow({ mode: "open" }); this._item = null; this._reasons = {}; }
  set item(v) { this._item = v; this._render(); }
  set reasons(v) { this._reasons = v || {}; this._render(); }
  connectedCallback() { this._render(); }
  _render() {
    const item = this._item;
    if (!item) { this.shadowRoot.innerHTML = ""; return; }
    const reasons = (item.reason_codes || []).map((c) => this._reasons[c] || c);
    this.shadowRoot.innerHTML = `<style>${ZEAL_BASE_STYLES}${STATE_COLOURS}
        .ready { border-left:4px solid var(--zeal-state); display:grid; gap:8px; }
        .ready h3 { margin:0; font-size:16px; }
        .ready ul { margin:0; padding-left:18px; color:var(--secondary-text-color); font-size:13px; }
        .diagnose { min-height:32px; padding:0 10px; font-size:12px; }
      </style>
      <section class="card ready ${escapeHtml(item.state)}">
        <div class="row"><h3>${escapeHtml(item.label)}</h3><span class="spacer"></span>
          <zeal-status-chip state="${escapeHtml(item.state)}"></zeal-status-chip></div>
        ${item.detail ? `<div class="muted">${escapeHtml(item.detail)}</div>` : ""}
        ${reasons.length ? `<ul>${reasons.map((r) => `<li>${escapeHtml(r)}</li>`).join("")}</ul>` : ""}
        <div><button class="secondary diagnose" disabled title="Diagnose will explain this decision step by step. Coming in a later release.">
          Diagnose (coming soon)</button></div>
      </section>`;
  }
}

/** Empty / unavailable state. Attributes: icon, heading; slot: message */
class ZealEmptyState extends HTMLElement {
  constructor() { super(); this.attachShadow({ mode: "open" }); }
  connectedCallback() {
    this.shadowRoot.innerHTML = `<style>${ZEAL_BASE_STYLES}
      .empty { text-align:center; padding:36px 18px; } ha-icon { --mdc-icon-size:40px; color:var(--secondary-text-color); }</style>
      <section class="card empty"><ha-icon icon="${escapeHtml(this.getAttribute("icon") || "mdi:information-outline")}"></ha-icon>
      <h3>${escapeHtml(this.getAttribute("heading") || "")}</h3><div class="muted"><slot></slot></div></section>`;
  }
}

const define = (name, cls) => { if (!customElements.get(name)) customElements.define(name, cls); };
define("zeal-status-chip", ZealStatusChip);
define("zeal-readiness-card", ZealReadinessCard);
define("zeal-empty-state", ZealEmptyState);
