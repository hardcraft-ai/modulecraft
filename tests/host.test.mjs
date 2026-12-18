// SPDX-License-Identifier: Apache-2.0
// The modules' enrichers (module.toml [host]): node --test tests/*.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";

const si = (await import("../modules/seeed-grove-si1151/enrich.js")).default;
const at = (white, ir, gain = 7, hsig = 0) => ({ si1151: { lux: 0, white, ir, gain, hsig, over: false } });

test("si1151: without points, the driver's own estimate", () => {
  const r = { si1151: { lux: 363.7, white: 27830, ir: 25169, gain: 7, hsig: 0, over: false } };
  assert.equal(si.enrich(r, {}).lux, 363.7);
  assert.equal(si.enrich(r, {}).model.kind, "datasheet");
});

test("si1151: one point fixes a factor", () => {
  const r = at(27830, 25169), s = si.calibrate({}, r, 300);
  assert.equal(si.enrich(r, s).lux, 300);
  assert.equal(si.enrich(r, s).model.kind, "factor");
  assert.equal(si.enrich(r, s).model.share, 0.087);
});

test("si1151: points under two lights fit the infrared share too", () => {
  const a = 3, b = 0.6;                                   // a made-up sensor: lux = 3 * white - 0.6 * ir at range 0
  const lights = [[200, 180], [150, 20], [400, 50]].map(([w, i]) => [at(w * 128, i * 128), a * w - b * i]);
  const s = lights.reduce((s, [r, ref]) => si.calibrate(s, r, ref), {});
  for (const [r, ref] of lights) assert.ok(Math.abs(si.enrich(r, s).lux - ref) < 0.1);
  assert.equal(si.enrich(lights[0][0], s).model.kind, "two");
  assert.ok(Math.abs(si.enrich(lights[0][0], s).model.share - b / a) < 1e-3);
});

test("si1151: ranges compare: the same light in two ranges reads the same", () => {
  const s = si.calibrate({}, at(27830, 25169, 7), 300);
  assert.ok(Math.abs(si.enrich(at(27830 / 4, 25169 / 4, 5), s).lux - 300) < 0.1);
  assert.ok(Math.abs(si.enrich(at(27830 / 128 * 2 / 14.5, 25169 / 128 * 2 / 14.5, 1, 1), s).lux - 300) < 0.1);
});

test("si1151: lights alike fall back to a factor; a point can be taken away", () => {
  let s = si.calibrate({}, at(1000, 500), 10);
  s = si.calibrate(s, at(2000, 1000), 20);
  assert.equal(si.enrich(at(1000, 500), s).model.kind, "factor");
  s = si.forget(s, 0);
  assert.equal(s.points.length, 1);
  assert.equal(si.enrich(at(2000, 1000), s).lux, 20);
});

test("si1151: over, nothing and no reading", () => {
  assert.deepEqual(si.enrich({ si1151: { over: true } }, {}), { over: true });
  assert.equal(si.enrich({ si1151: null }, {}), null);
  assert.throws(() => si.calibrate({}, { si1151: null }, 10));
});
