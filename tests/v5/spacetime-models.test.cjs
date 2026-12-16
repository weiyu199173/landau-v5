'use strict';

const assert = require('node:assert/strict');
const test = require('node:test');
const models = require('../../v5/spacetime/models.js');

const C = 299792458;
const light = models['L5-01'], charge = models['L4-15'];
const val = (sample, label) => {
  const item = sample.metrics.find(m => m.label === label);
  assert.ok(item, label);
  return item.value;
};
const close = (actual, expected, tol = 1e-6) =>
  assert.ok(Math.abs(actual - expected) <= tol, actual + ' != ' + expected);
const byLabel = (sample, search) => sample.points.find(p => p.label.includes(search));
const lightAt = (t, distance) => light.sample(t, { distance });
const chargeAt = (x, beta = 0.6) => charge.sample((x + 12) / (beta * C), { beta });
const box = '实验室：固定盒内电量';
const inward = '实验室：入口流入率（向内为正）';
const outward = '实验室：出口流出率（向外为正）';
const rate = '实验室：盒内电量变化率（流入−流出）';
const frameQ = '实验室同一 t：整团电量';

test('vacuum flight: fixed 1 light-second and adjustable 2 light-seconds do not arrive together', () => {
  let s = lightAt(0.999, 2);
  assert.match(byLabel(s, '探测器甲').label, /等待/);
  assert.match(byLabel(s, '探测器乙').label, /等待/);
  s = lightAt(1, 2);
  assert.ok(s.events.some(e => e.includes('甲首次收光')));
  assert.ok(!s.events.some(e => e.includes('乙首次收光')));
  assert.equal(val(s, '甲首次收光时刻'), 1);
  assert.equal(val(s, '乙首次收光时刻'), 2);
  s = lightAt(2, 2);
  assert.match(byLabel(s, '探测器乙').label, /已收光/);
  assert.ok(s.events.some(e => e.includes('乙首次收光')));
  assert.ok(s.events.some(e => e.includes('来自甲的回波')));
  assert.ok(!s.events.some(e => e.includes('来自乙的回波')));
});

test('vacuum pulse has finite support and outgoing/echo fronts travel at c without overshooting a detector', () => {
  const s = lightAt(1.67, 2);
  const head = byLabel(s, '乙·去程前缘');
  close(Math.hypot(...head.at), 1.67);
  close(Math.hypot(...byLabel(s, '探测器乙').at), 2);
  assert.ok(byLabel(s, '探测器乙').at[2] > 0);
  const beam = s.lines.find(item => item.width === 5);
  close(Math.hypot(...beam.points[1]) - Math.hypot(...beam.points[0]), 0.2);

  const overlap = lightAt(2.1, 2);
  const reflected = byLabel(overlap, '乙·回波前缘');
  close(Math.hypot(...reflected.at), 1.9);
  assert.ok(!byLabel(overlap, '乙·去程前缘'));
  for (const segment of overlap.lines.filter(item => item.width > 1)) {
    for (const p of segment.points) assert.ok(Math.hypot(...p) <= 2 + 1e-12);
  }

  const after = lightAt(light.duration, 3);
  assert.ok(!after.points.some(p => p.label.includes('前缘')));
  assert.ok(!after.lines.some(segment => segment.width > 1));
  assert.ok(after.events.some(e => e.startsWith('6.00 s') && e.includes('乙的回波')));
});

test('ideal receiver competition reverses under 1 light-second and ties at exactly 1', () => {
  let s = lightAt(0.5, 0.5);
  assert.ok(s.events.some(e => e.includes('乙首次收光')));
  assert.ok(!s.events.some(e => e.includes('甲首次收光')));
  assert.equal(val(s, '原点首次收到乙的回波'), 1);
  s = lightAt(1, 1);
  assert.equal(s.events.filter(e => e.includes('首次收光')).length, 2);
  assert.ok(s.events.every(e => !e.includes('回波')));
  assert.equal(val(lightAt(0, 3), '原点首次收到乙的回波'), 6);
});

test('charge: lab and proper equal-time specimens use paired length and density', () => {
  const s = chargeAt(-6);
  close(val(s, '洛伦兹因子 γ'), 1.25);
  close(val(s, '实验室同一 t：整团长度'), 8);
  close(val(s, '实验室同一 t：整团密度'), 2.5);
  close(val(s, frameQ), 20);
  close(val(s, '固有系同一 t′：整团长度'), 10);
  close(val(s, '固有系同一 t′：整团密度'), 2);
  close(val(s, '固有系同一 t′：整团电量'), 20);

  // Transform the two lab-simultaneous endpoint events independently.
  const b = .6, g = 1.25, t = 6 / (b * C);
  const transformTime = x => g * (t - b * x / C);
  const expected = (transformTime(2) - transformTime(-6)) * 1e9;
  assert.ok(expected < 0);
  close(val(s, '实验室同时测的两端事件：固有系 t′右−t′左'), expected);
});

test('charge: changing overlap gives 5, 10, 5 C in the fixed lab box at the specified inputs', () => {
  const s = [-6, -2, 2].map(x => chargeAt(x));
  s.forEach((current, index) => {
    close(val(current, box), [5, 10, 5][index]);
    close(val(current, frameQ), 20);
    close(val(current, '实验室：电荷团左端 x'), [-6, -2, 2][index]);
  });
  const expectedRate = 2.5 * 0.6 * C / 1e9; // area 1 m², time in ns
  close(val(s[0], inward), expectedRate);
  close(val(s[0], outward), 0);
  close(val(s[1], inward), expectedRate);
  close(val(s[1], outward), expectedRate);
  close(val(s[2], inward), 0);
  close(val(s[2], outward), expectedRate);
});

test('charge: central differences and integrated flux independently match box continuity', () => {
  const dt = 0.05e-9;
  for (const beta of [0.2, 0.6, 0.9]) {
    const v = beta * C;
    for (const x of [-11, -4.2, -2.4, -0.1, 1.25, 6.1]) {
      const t = (x + 12) / v, params = { beta };
      const s = charge.sample(t, params);
      const measured = (val(charge.sample(t + dt, params), box) -
        val(charge.sample(t - dt, params), box)) / (2 * dt * 1e9);
      close(val(s, rate), measured);
      close(val(s, rate), val(s, inward) - val(s, outward));
      close(val(s, box), val(s, '实验室：累计流入电荷') - val(s, '实验室：累计流出电荷'));
      close(val(s, frameQ), 20);
    }
  }
});

test('finite bunch yields four ordered boundary events and exits even for the slowest setting', () => {
  const v = 0.6 * C;
  const ts = [4 / v, 8 / v, 12 / v, 16 / v];
  const expected = ['开始流入', '开始流出', '流入结束', '盒内清空'];
  ts.forEach((t, i) => {
    const before = charge.sample(t - 1e-12);
    const after = charge.sample(t + 1e-12);
    assert.equal(before.events.length, i);
    assert.equal(after.events.length, i + 1);
    assert.ok(after.events.at(-1).includes(expected[i]));
  });
  const last = charge.sample(charge.duration, { beta: 0.2 });
  assert.equal(last.events.length, 4);
  close(val(last, box), 0);
  close(val(last, inward), 0);
  close(val(last, outward), 0);
  close(val(last, '实验室：累计流入电荷'), 20);
  close(val(last, '实验室：累计流出电荷'), 20);
});

test('both model shapes contain finite SI-derived metrics and do not mix camera or clock controls into state', () => {
  assert.equal(globalThis.LandauSpacetimeModels['L5-01'], light);
  assert.equal(globalThis.LandauSpacetimeModels['L4-15'], charge);
  for (const model of [light, charge]) {
    const setting = Object.fromEntries(model.params.map(p => [p.id, p.value]));
    const t = model.duration / 3;
    const baseline = model.sample(t, setting);
    assert.deepEqual(model.sample(t, { ...setting, yaw: 90, camera: { zoom: 3 }, playbackRate: 2 }), baseline);
    for (let i = 0; i < 30; i++) model.sample(t * (i + 1) / 30, setting);
    assert.deepEqual(model.sample(t, setting), baseline);
    for (let i = 60; i >= 0; i--) model.sample(t * i / 60, setting);
    assert.deepEqual(model.sample(t, setting), baseline);
    assert.deepEqual(model.sample(-999, setting), model.sample(0, setting));
    assert.deepEqual(model.sample(Infinity, setting), model.sample(0, setting));
    for (const s of [baseline, model.sample(model.duration, setting)]) {
      assert.ok(s.metrics.length && s.metrics.every(m => Number.isFinite(m.value) && typeof m.unit === 'string'));
      assert.ok(s.lines.every(l => l.points.every(p => p.length === 3 && p.every(Number.isFinite))));
    }
  }
  assert.equal(charge.timeDisplayUnit, 'ns');
  close(charge.step * charge.timeDisplayScale, 1);
});
