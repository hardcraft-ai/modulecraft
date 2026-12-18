// SPDX-License-Identifier: Apache-2.0
// The Grove Sunlight Sensor's widget: the calibrated lux, and calibration against a light meter. Plain DOM, any host.
//
//   import widget from "./widget.js"
//   const stop = widget(el, host)
//   host = {
//     subscribe(cb) -> unsubscribe   cb({ reading, enriched }) on every reading (`++si1151 json`, and the enricher's result)
//     settings                       this device's settings as saved (calibration points)
//     save(settings) -> Promise      keep them; the host's enricher uses them from the next reading on
//     enrich                         enrich.js's default export (optional: to show a result before the host sends one)
//     lang                           "en" (default) or "fi"; decimal: "," or "." (default by lang)
//     readonly                       true: no calibration (a public page shows the owner's)
//   }

const TEXT = {
  en: { lux: "lx", raw: "uncalibrated", over: "brighter than it measures", none: "no reading yet",
        cal: "Calibrate", ref: "A light meter beside it reads", add: "Add point", points: "Points",
        model: { datasheet: "datasheet's typical response", factor: "one factor", two: "factor and infrared share" },
        forget: "remove", hint: "Hold a light meter beside the sensor, both facing the light. Points under different lights (daylight, LED, a bulb) also fit the infrared share.",
        saved: "saved", wait: "Wait for a reading first." },
  fi: { lux: "lx", raw: "kalibroimaton", over: "kirkkaampi kuin se mittaa", none: "ei vielä lukemaa",
        cal: "Kalibroi", ref: "Vieressä oleva luksimittari näyttää", add: "Lisää piste", points: "Pisteet",
        model: { datasheet: "datalehden tyypillinen vaste", factor: "yksi kerroin", two: "kerroin ja infrapunaosuus" },
        forget: "poista", hint: "Pidä luksimittaria anturin vieressä, molemmat valoa kohti. Eri valoissa (päivänvalo, LED, hehkulamppu) otetut pisteet sovittavat myös infrapunaosuuden.",
        saved: "tallennettu", wait: "Odota ensin lukemaa." },
};

export default function widget(el, host) {
  const t = TEXT[host.lang] ?? TEXT.en;
  const comma = (host.decimal ?? (host.lang === "fi" ? "," : ".")) === ",";
  const num = (v, d = 1) => (v == null ? "–" : (+v).toFixed(d).replace(".", comma ? "," : "."));
  let settings = structuredClone(host.settings ?? {}), last = null;

  el.innerHTML = `
<div style="font: 14px/1.4 system-ui, sans-serif">
  <div><span data-k="lux" style="font-size: 2.4em; font-weight: 600">–</span> <span>${t.lux}</span></div>
  <div data-k="sub" style="opacity: .7"></div>
  <details style="margin-top: .6em"${host.readonly ? " hidden" : ""}>
    <summary>${t.cal}</summary>
    <p style="opacity: .7; margin: .4em 0">${t.hint}</p>
    <label>${t.ref} <input data-k="ref" type="text" inputmode="decimal" size="7"> ${t.lux}</label>
    <button data-k="add">${t.add}</button> <span data-k="msg"></span>
    <div data-k="model" style="margin-top: .4em"></div>
    <table data-k="points" style="margin-top: .3em; border-collapse: collapse"></table>
  </details>
</div>`;
  const $ = (k) => el.querySelector(`[data-k="${k}"]`);

  function result(reading, enriched) {
    return enriched ?? (host.enrich && reading ? host.enrich.enrich(reading, settings) : null);
  }

  function show() {
    const e = last && result(last.reading, last.enriched);
    if (!last) { $("lux").textContent = "–"; $("sub").textContent = t.none; }
    else if (e?.over) { $("lux").textContent = "–"; $("sub").textContent = t.over; }
    else if (e) { $("lux").textContent = num(e.lux); $("sub").textContent = `${t.raw} ${num(e.raw)} ${t.lux}`; }
    const m = host.enrich?.fit(settings.points ?? []);
    $("model").textContent = m ? `${t.model[m.kind]}: ×${num(m.a / host.enrich.fit([]).a, 3)}, IR ${num(m.b / m.a, 3)}` : "";
    const pts = settings.points ?? [];
    $("points").innerHTML = pts.length ? `<tr><th colspan="3" style="text-align: left">${t.points}</th></tr>` : "";
    pts.forEach((p, i) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td style="padding-right: 1em">${num(p.ref)} ${t.lux}</td><td style="padding-right: 1em; opacity: .7">${p.at ? new Date(p.at).toLocaleString(host.lang === "fi" ? "fi-FI" : "en-GB", { dateStyle: "short", timeStyle: "short" }) : ""}</td><td><button>${t.forget}</button></td>`;
      tr.querySelector("button").onclick = () => keep(host.enrich ? host.enrich.forget(settings, i) : { ...settings, points: pts.filter((_, j) => j !== i) });
      $("points").append(tr);
    });
  }

  async function keep(next) {
    settings = next;
    show();
    try { await host.save(settings); $("msg").textContent = t.saved; } catch (e) { $("msg").textContent = e.message; }
  }

  $("add").onclick = () => {
    const ref = parseFloat($("ref").value.replace(",", "."));
    if (!last?.reading || !(ref >= 0)) { $("msg").textContent = t.wait; return; }
    keep(host.enrich.calibrate(settings, last.reading, ref));
    $("ref").value = "";
  };

  const off = host.subscribe((x) => { last = x; show(); });
  show();
  return () => { off?.(); el.innerHTML = ""; };
}
