import test from "node:test";
import assert from "node:assert/strict";
import { plan, stories } from "./nano.js";
test("Nanocrédito preserva centavos e distingue sobra, falta e gasto coberto", () => {
  assert.equal(stories.length, 7);
  assert.deepEqual(plan(900, 150, 600), { gap: 750, rest: -150, fee: 300 });
  assert.equal(plan(1800, 0, 1800).rest, 0);
  assert.equal(plan(1200, 200, 1100).rest, 100);
  assert.deepEqual(plan(3500, 3600, 0), { gap: 0, rest: 0, fee: 0 });
  assert.throws(() => plan(48, -1, 12));
});
