// SPDX-License-Identifier: Apache-2.0
// The Grove Sunlight Sensor's lux, calibrated: an enricher a host runs on every reading of `++si1151 json`, with
// settings the host keeps for each device (the calibration points the widget adds). Plain functions, no I/O.
//
//   import si1151 from "./enrich.js"
//   si1151.enrich(reading, settings)        -> { lux, raw, white, ir, model, points } or null
//   si1151.calibrate(settings, reading, ref) -> new settings with a point: the reading against a light meter's ref lux
//   si1151.forget(settings, index)           -> new settings without that point
//
// The part counts two photodiodes. The white one sees infrared too; its own infrared is what the small IR one sees
// times a share that depends on the light (daylight, an LED, a filament bulb). The driver's lux takes the datasheet's
// typical share, 0.087. Here one point against a light meter fixes a factor; two or more points under different
// lights fix the factor and the share both, by least squares: lux = a * white - b * ir, the counts scaled to range 0.

const SHARE = 0.087;                                     // the datasheet's typical IR share of the white photodiode
const LUX_PER_COUNT = 540 / (320 - SHARE * 260);         // the driver's estimate at range 0: lux per visible count

// The counts as at HW_GAIN 0, HSIG 0, so that readings of different ranges compare.
function scaled(r) {
  const k = 2 ** r.gain / (r.hsig ? 14.5 : 1);
  return { white: r.white / k, ir: r.ir / k };
}

function fit(points) {
  if (!points.length) return { a: LUX_PER_COUNT, b: LUX_PER_COUNT * SHARE, kind: "datasheet" };
  const one = () => {                                    // the factor alone, the share as the datasheet's
    let num = 0, den = 0;
    for (const p of points) { const v = p.white - SHARE * p.ir; num += p.ref * v; den += v * v; }
    const f = den > 0 ? num / den : LUX_PER_COUNT;
    return { a: f, b: f * SHARE, kind: "factor" };
  };
  if (points.length < 2) return one();
  let ww = 0, wi = 0, ii = 0, wr = 0, ir = 0;           // normal equations of ref = a * w - b * i
  for (const p of points) { ww += p.white * p.white; wi += p.white * p.ir; ii += p.ir * p.ir; wr += p.white * p.ref; ir += p.ir * p.ref; }
  const det = ww * ii - wi * wi;
  if (Math.abs(det) < 1e-6 * ww * ii) return one();      // lights alike: the share cannot be told apart
  const a = (wr * ii - ir * wi) / det, b = -(ww * ir - wi * wr) / det;
  if (!(a > 0) || b < 0 || b > a) return one();          // the share must be between 0 and 1
  return { a, b, kind: "two" };
}

function enrich(reading, settings = {}) {
  const r = reading && "si1151" in reading ? reading.si1151 : reading;
  if (!r || typeof r.white !== "number" || r.over) return r?.over ? { over: true } : null;
  const s = scaled(r), m = fit(settings.points ?? []);
  const lux = Math.max(0, m.a * s.white - m.b * s.ir);
  return {
    lux: Math.round(lux * 10) / 10,
    raw: r.lux,                                          // the driver's own estimate
    white: Math.round(s.white * 100) / 100, ir: Math.round(s.ir * 100) / 100,
    model: { kind: m.kind, factor: +(m.a / LUX_PER_COUNT).toFixed(4), share: +(m.b / m.a).toFixed(4) },
    points: (settings.points ?? []).length,
  };
}

function calibrate(settings = {}, reading, ref) {
  const r = reading && "si1151" in reading ? reading.si1151 : reading;
  if (!r || r.over || typeof r.white !== "number" || !(ref >= 0)) throw new Error("a reading of the sensor and a reference lux are needed");
  const s = scaled(r);
  const point = { ref: +ref, white: s.white, ir: s.ir, at: new Date().toISOString() };
  return { ...settings, points: [...(settings.points ?? []), point] };
}

function forget(settings = {}, index) {
  return { ...settings, points: (settings.points ?? []).filter((_, i) => i !== index) };
}

export default { id: "si1151", version: "0.1.0", command: "++si1151 json", enrich, calibrate, forget, fit };
