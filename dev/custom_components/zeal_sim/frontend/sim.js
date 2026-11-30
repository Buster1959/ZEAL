// ZEAL Simulation module views (reference for module authors, ZEAL-020 IF-010).
// Uses only the Core component library and the scoped `zeal` client.
import { ZealViewElement, escapeHtml } from "/zeal_static/core/components.js";

const EQUIPMENT = "sim.water_heater";

const heater = (zeal) => zeal?.module?.equipment?.[EQUIPMENT] || {};
const item = (zeal, id) => (zeal?.module?.status?.items || []).find((i) => i.item_id === id);

/** Home overview card. */
class ZealSimCard extends ZealViewElement {
  styles() {
    return `.temp { font-size:34px; font-weight:600; line-height:1; } .row { margin-top:8px; }
            .head { display:flex; align-items:center; gap:10px; } ha-icon { color:var(--primary-color); }`;
  }
  render() {
    const h = heater(this.zeal);
    const bath = item(this.zeal, "bath");
    const charge = item(this.zeal, "charge");
    return `<section class="card">
      <div class="head"><ha-icon icon="mdi:water-boiler"></ha-icon><h3 style="margin:0">Hot water</h3>
        <span class="spacer"></span><span class="pill">Simulation</span></div>
      <div class="row"><span class="temp">${h.temperature != null ? escapeHtml(h.temperature.toFixed(1)) : "–"} °C</span>
        <span class="muted">${h.charging ? "Heating" : "Not heating"}</span></div>
      ${bath ? `<div class="row"><zeal-status-chip state="${escapeHtml(bath.state)}"></zeal-status-chip>${escapeHtml(bath.label)}</div>
                <div class="muted">${escapeHtml(bath.detail)}</div>` : ""}
      ${charge ? `<div class="muted" style="margin-top:6px">${escapeHtml((charge.reason_codes || []).map((c) => this.zeal.reasons[c] || c).join(" "))}</div>` : ""}
    </section>`;
  }
}

/** Status tab: readiness cards plus simulation controls. */
class ZealSimStatus extends ZealViewElement {
  styles() { return `.actions { display:flex; gap:10px; flex-wrap:wrap; margin-top:12px; } .grid { margin-bottom:16px; }`; }
  render() {
    const items = this.zeal?.module?.status?.items || [];
    const h = heater(this.zeal);
    return `<div class="grid">${items.map((_, i) => `<zeal-readiness-card data-idx="${i}"></zeal-readiness-card>`).join("")}</div>
      <section class="card"><h3>Simulated cylinder</h3>
        <p class="muted">${h.temperature != null ? `${h.temperature.toFixed(1)} °C` : "–"} · target ${escapeHtml(h.target_temperature ?? "–")} °C ·
          ${h.charging ? "heating" : "idle"} · ${escapeHtml(h.energy_kwh ?? 0)} kWh heat added</p>
        <div class="actions"><button class="secondary" data-bath="10">Simulate a bath (−10 °C)</button>
          <button class="secondary" data-bath="3">Simulate washing up (−3 °C)</button></div>
        <p class="error" hidden></p></section>`;
  }
  afterRender() {
    this.shadowRoot.querySelectorAll("zeal-readiness-card").forEach((el) => {
      el.reasons = this.zeal.reasons;
      el.item = this.zeal.module.status.items[Number(el.dataset.idx)];
    });
    this.shadowRoot.querySelectorAll("button[data-bath]").forEach((b) => b.addEventListener("click", async () => {
      b.disabled = true;
      try { await this.zeal.callWS("simulate_bath", { drop: Number(b.dataset.bath) }); }
      catch (err) { this._error(err); }
      finally { b.disabled = false; }
    }));
  }
  _error(err) {
    const p = this.shadowRoot.querySelector(".error");
    p.hidden = false; p.textContent = err?.message || "Request failed";
  }
}

/** Admin setup tab: edits module configuration through Core. */
const FIELDS = [
  ["storage_target", "Storage target (°C)", "number"],
  ["comfort_floor", "Daytime minimum (°C)", "number"],
  ["bath_time", "Bath time", "time"],
  ["bath_required", "Stored temperature needed at bath time (°C)", "number"],
  ["expected_daytime_drop", "Typical daytime use (°C)", "number"],
  ["protected_start", "Protected period starts", "time"],
  ["protected_end", "Protected period ends", "time"],
];

class ZealSimSetup extends ZealViewElement {
  update() {
    // Load once; avoid wiping the form on every status refresh.
    if (this._config || this._loading) return;
    this._loading = true;
    this.zeal.callWS("get_config").then((cfg) => { this._config = cfg; super.update(); })
      .catch((err) => { this.shadowRoot.innerHTML = `<p>${escapeHtml(err.message)}</p>`; })
      .finally(() => { this._loading = false; });
  }
  render() {
    return `<section class="card"><h3>Simulation settings</h3>
      <p class="muted">The storage target is capped by Core's safety limit (52 °C, no mixing valve).</p>
      <form>${FIELDS.map(([k, label, type]) => `<label class="field"><span>${escapeHtml(label)}</span>
        <input name="${k}" type="${type}" ${type === "number" ? 'step="0.5"' : ""} value="${escapeHtml(this._config[k])}"></label>`).join("")}
        <div class="row"><button class="primary" type="submit">Save</button><span class="status muted"></span></div></form></section>`;
  }
  afterRender() {
    const form = this.shadowRoot.querySelector("form");
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const status = this.shadowRoot.querySelector(".status");
      const values = {};
      for (const [k, , type] of FIELDS) values[k] = type === "number" ? Number(form.elements[k].value) : form.elements[k].value;
      status.className = "status muted"; status.textContent = "Saving…";
      try { this._config = { ...this._config, ...(await this.zeal.callWS("set_config", { values })) }; status.textContent = "Saved."; }
      catch (err) { status.className = "status error"; status.textContent = err?.message || "Could not save"; }
    });
  }
}

const define = (n, c) => { if (!customElements.get(n)) customElements.define(n, c); };
define("zeal-sim-card", ZealSimCard);
define("zeal-sim-status", ZealSimStatus);
define("zeal-sim-setup", ZealSimSetup);
