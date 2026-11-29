const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

// Load the real browser script with a minimal Angular registration stub.
const context = {
  angular: {module: () => ({controller: () => {}})},
  io: {connect: () => ({})},
  document: {getElementById: () => ({style: {}})},
};
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(__dirname, '../views/app.js'), 'utf8'), context);

test('empty vote totals display equal percentages', () => {
  const p = context.getPercentages(0, 0);
  assert.equal(p.a, 50);
  assert.equal(p.b, 50);
});
test('percentages reflect votes and total one hundred', () => {
  const p = context.getPercentages(2, 1);
  assert.equal(p.a, 67);
  assert.equal(p.b, 33);
});
test('all votes for one option display one hundred percent', () => {
  const p = context.getPercentages(0, 5);
  assert.equal(p.a, 0);
  assert.equal(p.b, 100);
});
