// Run with Node and jsdom installed in the development environment.
const { JSDOM } = require("jsdom");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const w = new JSDOM("<body/>").window;
Object.assign(global, {document:w.document, HTMLElement:w.HTMLElement, customElements:w.customElements,
  Event:w.Event, Option:w.Option, confirm:()=>true});
const source = fs.readFileSync("custom_components/zeal/frontend/zeal-panel.js","utf8");
const Panel = Function("ZEAL_BASE_STYLES","escapeHtml",source.replace(/^import .*$/m,"")+";return ZealCorePanel")("", String);
const key = "sim.water_heater";
const mod = {module_id:"sim",name:"DHW",icon:"mdi:water",schedule_labels:{[key]:"Cylinder"},
  views:["Overview","Learning","Diagnostics","Setup"].map(title=>({title,view_id:title.toLowerCase(),placement:"tab"}))};
const plan = {zone:"Europe/London",now:Date.parse("2026-12-24T10:00Z")/1000,
  targets:{[key]:[35,52],"heat.room":[5,25]},weekly_state:{},revision:0};
const panel = new Panel();
panel._info = {is_admin:true};
panel._modules = [mod];
let fail = true;
panel._hass = {callWS:async req=>{
  if (req.change) {
    assert.equal(req.change.target,key);
    if (fail) throw Error("Storage failed");
    plan.profiles = {[key]:structuredClone(req.change.profile)};
    plan.revision++;
  }
  return structuredClone(plan);
}};
const q=s=>panel.shadowRoot.querySelector(s);
const wait=()=>new Promise(r=>setImmediate(r));
(async()=>{
  panel.route={path:"/sim/schedule"};
  await wait();
  assert.deepEqual([...q(".switcher").children].map(b=>b.textContent),["Home","DHW"]);
  assert.deepEqual([...q(".tabs").children].map(b=>b.textContent),
    ["Overview","Schedule","Overrides","Learning","Diagnostics","Setup"]);
  assert.equal(q("#target").length,1);
  assert.equal(q("#day").textContent,"Thursday");
  assert.match(q("#timeline").textContent,/No weekly/);
  assert.equal(q("#temporary").hidden,true);
  q("#enabled").click();
  q("#add").click();
  assert.equal(q("#rows select:nth-of-type(2)").options.length,12);
  const temp=q("#rows input"); temp.value="48";temp.oninput();
  q("#save").click();await wait();
  assert.match(q("[role=status]").textContent,/Storage failed/);
  assert.equal(q("#rows input").value,"48");
  fail=false;q("#save").click();await wait();
  const days=plan.profiles[key].days;
  days[2]=[{at:"22:00",value:37}];
  days[3].push({at:"19:00",value:42});
  q("#reload").click();await wait();
  const periods=()=>[...q("#timeline tbody").rows].map(r=>[...r.cells].map(c=>c.textContent));
  assert.deepEqual(periods(),[["00:00","06:00","37 °C","From Wednesday"],
    ["06:00","19:00","48 °C","Weekly"],["19:00","24:00","42 °C","Weekly"]]);
  q("#days button:nth-child(5)").click();
  assert.deepEqual(periods(),[["00:00","24:00","42 °C","From Thursday"]]);
  panel.route={path:"/sim/overrides"};await wait();
  assert.equal(q("#weekly").hidden,true);
  assert.equal(q("#temporary").hidden,false);
  panel._modules=[];panel.route={path:"/home/overview"};
  assert.equal(q(".switcher").children.length,1);
  console.log("Navigation, scoping, validation, save, empty day and overnight timeline passed.");
})().catch(err=>{console.error(err);process.exitCode=1;});
