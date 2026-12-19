// Run with Node 18+. Only simulate the DOM the readout touches.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
let next, age = 0, lines = [];
let reading = {sample: 1, rpm: 3125, pwm: 29};
const cell = {
  firstElementChild: {textContent: 'Raspberry Pi'},
  querySelector: () => lines[0],
  append: line => lines.push(line),
};
const context = {
  window: {},
  document: {querySelectorAll: () => [cell], createElement: () => ({style: {}})},
  setTimeout: fn => { next = fn; }, performance, AbortSignal,
  fetch: async () => ({ok: true, json: async () => reading,
    headers: {get: name => new Date(name === 'Date' ? age : 0).toUTCString()}}),
};
(async () => {
  await vm.runInNewContext(fs.readFileSync('pi-fan.js', 'utf8'), context);
  await next();
  assert.equal(lines[0].textContent, '3,125 RPM · 29% PWM');
  age = 20000;
  await next();
  assert.equal(lines[0].textContent, 'Fan unavailable');
  age = 0;
  reading = {sample: 2, rpm: 0, pwm: 0};
  await next();
  assert.equal(lines[0].textContent, '0 RPM · 0% PWM');
  context.fetch = async () => { throw Error('offline'); };
  await next();
  assert.equal(lines[0].textContent, 'Fan unavailable');
  assert.equal(lines.length, 1);
})().catch(err => { console.error(err); process.exitCode = 1; });
