// ZEAL Simulation module views (reference for module authors, ZEAL-020 IF-010).
// Uses only the Core component library and the scoped `zeal` client.
import { ZealViewElement, escapeHtml } from "/zeal_static/core/components.js";

const EQUIPMENT = "sim.water_heater";

const heater = (zeal) => zeal?.module?.equipment?.[EQUIPMENT] || {};
const item = (zeal, id) => (zeal?.module?.status?.items || []).find((i) => i.item_id === id);

function outdoorWarning(live) {
  const warning = live?.attributes?.outdoor_warning;
  if (!warning) return "";
  const prefix = live.state === "Stale" ? "Last known warning · data stale. " : "";
  return `<div role="alert" style="margin:12px 0;padding:12px;border-radius:8px;background:#fff3cd;color:#563b00">
    <strong>⚠ Outdoor temperature fallback</strong><br>${prefix}${escapeHtml(warning)}</div>`;
}

function measuredDhw(live) {
  const a = live?.state !== "Stale" ? live?.attributes : null;
  const tank = Number.isFinite(a?.tank) ? `${a.tank.toFixed(1)} °C` : "Unavailable";
  const boost = a?.boost === "on" ? "On" : a?.boost === "off" ? "Off" : "Unavailable";
  return { tank, boost };
}

function boostControls(zeal) {
  const readiness = item(zeal, "boost_readiness");
  if (!readiness) return "";
  const active = readiness.reason_codes.includes("sim.bath_boost");
  const paused = readiness.reason_codes.includes("sim.holiday");
  const button = zeal.isAdmin && zeal.module.cylinder_boost
    ? `<button class="secondary" data-boost="${active ? "off" : "on"}" ${paused && !active ? "disabled" : ""}>${active ? "Cancel boost" : "Boost now"}</button>` : "";
  return `<div class="row" style="margin-top:10px"><strong>Simulated bath boost · ${active ? "On" : "Off"}</strong> ${button}</div>
    <div class="muted">${escapeHtml(readiness.detail)}</div><p class="error" role="status" data-boost-error hidden></p>`;
}

function bindBoost(view) {
  const button = view.shadowRoot.querySelector("[data-boost]");
  button?.addEventListener("click", async () => {
    button.disabled = true;
    try { await view.zeal.callWS("set_bath_boost", { active: button.dataset.boost === "on" }); }
    catch (err) {
      const feedback = view.shadowRoot.querySelector("[data-boost-error]");
      if (feedback) { feedback.hidden = false; feedback.textContent = err?.message || "Could not update boost."; }
    }
    finally { button.disabled = false; }
  });
}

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
    const live = measuredDhw(this._hass?.states?.["sensor.zeal_dhw_shadow"]);
    return `<section class="card">
      <div class="head"><ha-icon icon="mdi:water-boiler"></ha-icon><h3 style="margin:0">Hot water</h3>
        <span class="spacer"></span><span class="pill">Simulation</span></div>
      <div class="row"><span class="temp">${escapeHtml(live.tank)}</span> <span class="muted">Measured tank</span></div>
      <div class="row">Vaillant boost · ${live.boost}</div>
      <div class="row muted">Simulated cylinder · ${h.temperature != null ? h.temperature.toFixed(1) + " °C" : "Unavailable"} · ${h.charging ? "Heating" : "Not heating"}</div>
      ${outdoorWarning(this._hass?.states?.["sensor.zeal_dhw_shadow"])}
      ${bath ? `<div class="row"><zeal-status-chip state="${escapeHtml(bath.state)}"></zeal-status-chip>${escapeHtml(bath.label)}</div>
                <div class="muted">${escapeHtml(bath.detail)}</div>` : ""}
      ${charge ? `<div class="muted" style="margin-top:6px">${escapeHtml((charge.reason_codes || []).map((c) => this.zeal.reasons[c] || c).join(" "))}</div>` : ""}
      ${boostControls(this.zeal)}
    </section>`;
  }
  afterRender() { bindBoost(this); }
}

/** Status tab: readiness cards plus simulation controls. */
class ZealSimStatus extends ZealViewElement {
  styles() { return `.actions { display:flex; gap:10px; flex-wrap:wrap; margin-top:12px; } .grid { margin-bottom:16px; }`; }
  render() {
    const items = (this.zeal?.module?.status?.items || []).filter(item => item.item_id !== "boost_readiness");
    const h = heater(this.zeal);
    const live = this._hass?.states?.["sensor.zeal_dhw_shadow"];
    const a = live?.attributes || {};
    const measured = measuredDhw(live);
    const panel = `<section class="card" style="margin-bottom:16px"><h3>Domestic hot water · Read only</h3>
      ${outdoorWarning(live)}
      <p>${Number.isFinite(a.tank) ? "Measured tank " + a.tank + " °C" : "Tank reading unavailable"}
      · ${Number.isFinite(a.setpoint) ? "Reported target " + a.setpoint + " °C" : "Target unavailable"}</p>
      <p>Vaillant boost · ${measured.boost}</p>
      <p class="muted">Production controls the cylinder. The figures below describe the simulation.</p></section>`;
    return `${panel}<div class="grid">${items.map((item) => `<zeal-readiness-card data-item="${escapeHtml(item.item_id)}"></zeal-readiness-card>`).join("")}</div>
      <section class="card"><h3>Simulated cylinder</h3>
        <p class="muted">${h.temperature != null ? `${h.temperature.toFixed(1)} °C` : "–"} · target ${escapeHtml(h.target_temperature ?? "–")} °C ·
          ${h.charging ? "heating" : "idle"} · ${escapeHtml(h.energy_kwh ?? 0)} kWh heat added</p>
        ${boostControls(this.zeal)}
        <div class="actions"><button class="secondary" data-bath="10">Simulate a bath (−10 °C)</button>
          <button class="secondary" data-bath="3">Simulate washing up (−3 °C)</button>
          <button class="secondary" data-reset>Reset simulation</button></div>
        <p class="muted">Reset restores the virtual cylinder to 45 °C and clears simulated energy and draws. Your settings are kept.</p>
        <p class="error" hidden></p></section>`;
  }
  afterRender() {
    this.shadowRoot.querySelectorAll("zeal-readiness-card").forEach((el) => {
      el.reasons = this.zeal.reasons;
      el.item = item(this.zeal, el.dataset.item);
    });
    bindBoost(this);
    this.shadowRoot.querySelectorAll("button[data-bath], button[data-reset]").forEach((b) => b.addEventListener("click", async () => {
      b.disabled = true;
      try {
        if (b.hasAttribute("data-reset")) await this.zeal.callWS("reset_simulation");
        else await this.zeal.callWS("simulate_bath", { drop: Number(b.dataset.bath) });
      }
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

const HELP = {
  storage_target: "The usual cylinder target during a charge.",
  comfort_floor: "The minimum temperature the simulator tries to maintain during the day.",
  bath_time: "Time used for the simulation’s readiness forecast.",
  bath_required: "Cylinder temperature required at the forecast time.",
  expected_daytime_drop: "Estimated temperature lost through normal hot-water use before the bath.",
  protected_start: "Routine bath top-ups pause at this time so the heat pump can serve space heating. The minimum-temperature and safety rules still apply.",
  protected_end: "Routine scheduling can resume after this time, subject to its normal rules.",
};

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
      <p class="muted">Ordinary simulated heating is limited to 52 °C.</p>
      <form>${FIELDS.map(([k, label, type]) => `<label class="field"><span>${escapeHtml(label)}</span>
        <input name="${k}" type="${type}" ${type === "number" ? 'step="0.5"' : ""} value="${escapeHtml(this._config[k])}"></label><details class="muted"><summary>Help for ${escapeHtml(label)}</summary>${escapeHtml(HELP[k])}</details>`).join("")}
        <h3>ASHP baseline · comparison only</h3>
        <p>04:00 boost 48–52 °C · 06:01 daytime 40–44 °C · 16:01 evening 41–45 °C · 19:01 night 35 °C</p>
        <label class="field"><span>Simulated 7-day outdoor mean (°C)</span>
          <input required type="number" min="-50" max="60" step="0.1" name="baseline_outdoor_mean" value="${escapeHtml(this._config.baseline_outdoor_mean)}"></label>
        <p class="muted">The original schedule requests 60 °C from 00:30 until 06:01 on the first Sunday. It allows three hours to reach target and checks again one hour after reaching it.</p>
        <fieldset style="border:1px solid var(--divider-color);border-radius:12px;padding:16px;margin:20px 0;min-width:0">
          <legend><strong>Legionella cycle</strong></legend>
            <p role="note" style="background:#fff0bd;color:#321b06;border:2px solid #a52812;border-left-width:6px;border-radius:10px;padding:12px 16px;line-height:1.5"><strong style="display:block;color:#8f190c;font-size:1.15em;margin-bottom:4px">WARNING! Scalding risk</strong>During and after a Legionella cycle, water from any hot tap without a thermostatic mixing valve can cause serious burns.</p>
          <label><input type="checkbox" name="legionella_enabled" ${this._config.legionella_enabled ? "checked" : ""}> Enable simulated Legionella cycle</label>
          <p>Only the virtual cylinder can exceed 52 °C during the scheduled cycle, from 00:30 until 06:01. No live heating or manufacturer settings change.</p>
          <label class="field"><span>Repeat at 00:30</span>
            <select name="legionella_schedule" style="padding:10px;font:inherit;color:inherit;background:var(--card-background-color)">
              <option value="first_sunday">First Sunday of every month</option>
              <option value="interval">Every N days</option>
            </select></label>
          <label class="field anchor"><span>First cycle date</span><input type="date" name="legionella_start" value="${escapeHtml(this._config.legionella_start || '')}"></label>
        <label class="field interval"><span>Interval in days (1–28)</span>
            <input required type="number" name="legionella_interval_days" step="1" min="1" max="28" value="${escapeHtml(this._config.legionella_interval_days)}"></label>
          <label class="field"><span>Cycle temperature (60–65 °C)</span>
            <input required type="number" name="legionella_target" step="1" min="60" max="65" value="${escapeHtml(this._config.legionella_target)}"></label>
          <p class="muted">These are simulator ranges. HSE guidance for temperature control calls for storage at 60 °C or above. A periodic cycle alone does not verify protection.</p>
          <output aria-live="polite"></output>
        </fieldset>
        <div class="row"><button class="primary" type="submit">Save</button><span class="status muted"></span></div></form></section>`;
  }
  afterRender() {
    const form = this.shadowRoot.querySelector("form");
    const enabled = form.elements.legionella_enabled;
    const anchor = form.elements.legionella_start;
    const schedule = form.elements.legionella_schedule;
    schedule.value = this._config.legionella_schedule;
    const interval = form.elements.legionella_interval_days;
    const target = form.elements.legionella_target;
    const preview = () => {
      const days = interval.valueAsNumber;
      const monthly = schedule.value === "first_sunday";
      anchor.disabled = monthly;
      anchor.required = enabled.checked && !monthly;
      form.querySelector(".anchor").style.display = monthly ? "none" : "";
      interval.disabled = monthly;
      form.querySelector(".interval").style.display = monthly ? "none" : "";
      const period = monthly ? "First Sunday of every month" : days === 1 ? "Daily" : "Every " + days + " days";
      form.querySelector("output").textContent = (monthly || interval.validity.valid) && target.validity.valid
        ? period + " at 00:30 · " + target.valueAsNumber + " °C" + (enabled.checked ? " · Simulation enabled" : " · Disabled")
        : "Enter whole numbers within both ranges.";
    };
    form.addEventListener("input", () => {
      preview();
      this.shadowRoot.querySelector(".status").textContent = "Unsaved changes";
    });
    preview();
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const status = this.shadowRoot.querySelector(".status");
      const values = {
        baseline_outdoor_mean: form.elements.baseline_outdoor_mean.valueAsNumber,
        legionella_enabled: enabled.checked,
        legionella_start: anchor.value,
        legionella_schedule: schedule.value,
        legionella_interval_days: interval.disabled ? this._config.legionella_interval_days : interval.valueAsNumber,
        legionella_target: target.valueAsNumber,
      };
      for (const [k, , type] of FIELDS) values[k] = type === "number" ? Number(form.elements[k].value) : form.elements[k].value;
      status.className = "status muted"; status.textContent = "Saving…";
      try { this._config = { ...this._config, ...(await this.zeal.callWS("set_config", { values })) }; status.textContent = "Saved."; }
      catch (err) { status.className = "status error"; status.textContent = err?.message || "Could not save"; }
    });
  }
}

class ZealSimDiagnostics extends ZealViewElement {
  render() {
    const live = this._hass?.states?.['sensor.zeal_dhw_shadow'];
    const a = live?.attributes || {};
    const temp = v => Number.isFinite(v) ? v + ' °C' : '—';
    const panel = !live ? '' : `<section class="card" style="margin-bottom:16px">
      <h3>DHW shadow · read only</h3>
      ${outdoorWarning(live)}
      <strong>${escapeHtml(live.state)}</strong>
      ${a.timestamp ? ` · ${escapeHtml(a.timestamp.slice(0,19).replace('T',' '))} UK
      <p>Reference ${temp(a.reference)} · Reported setpoint ${temp(a.setpoint)} · Difference ${temp(a.delta)}</p>
      <p>Tank ${temp(a.tank)} · ${escapeHtml(a.mode)} · Boost ${escapeHtml(a.boost)}</p>
      <p>7-day mean ${temp(a.mean)} · Outdoor ${temp(a.outdoor)}${a.source && a.source !== "7-day mean" ? ` · ${escapeHtml(a.source)}` : ""}</p>` : '<p>Waiting for fresh production data.</p>'}
      <a style="color:var(--primary-color)" href="/history?entity_id=sensor.zeal_shadow_reference,sensor.zeal_shadow_setpoint,sensor.zeal_shadow_tank,sensor.zeal_shadow_delta,sensor.zeal_dhw_shadow">View comparison history</a>
    </section>`;
    const m = this.zeal?.module || {};
    const d = m.diagnostics;
    return panel + `<section class="card"><h3>DHW diagnostics</h3>
      <p>Module ${escapeHtml(m.version || "—")} · ${escapeHtml(m.mode || "—")} · ${escapeHtml(m.health || "pending")}</p>
      ${d ? `<p>Errors ${Number(d.errors)} · Timeouts ${Number(d.timeouts)} · Consecutive faults ${Number(d.consecutive_faults)}</p>` : ""}
      ${!live ? "<p>Shadow comparison is unavailable.</p>" : ""}</section>`;
  }
}

class ZealSimLearning extends ZealViewElement {
  render() {
    const sensor = this._hass?.states?.["sensor.zeal_dhw_learning"];
    const a = sensor?.attributes || {};
    const metric = (value, unit) => Number.isFinite(value) ? value + unit : "No estimate yet";
    return `<section class="card"><h3>Cylinder learning · Read only</h3>
      <strong>${escapeHtml(sensor?.state || "Unavailable")}</strong>
      <p>Time to reported target · ${metric(a.warming_minutes," min")}</p>
      <p>Natural cooling · ${metric(a.loss_c_per_hour," °C per hour")}</p>
      <p>Current temperature band · ${Number(a.rise_samples || 0)} heating samples · ${Number(a.loss_samples || 0)} cooling samples</p>
      <p class="muted">Estimates need at least three samples in each relevant band. Learning does not control the cylinder.</p>
      <a href="/history?entity_id=sensor.zeal_dhw_learning" style="color:var(--primary-color)">View learning history</a></section>`;
  }
}

const define = (n, c) => { if (!customElements.get(n)) customElements.define(n, c); };
define("zeal-sim-card", ZealSimCard);
define("zeal-sim-status", ZealSimStatus);
define("zeal-sim-setup", ZealSimSetup);
define("zeal-sim-learning", ZealSimLearning);
define("zeal-sim-diagnostics", ZealSimDiagnostics);
