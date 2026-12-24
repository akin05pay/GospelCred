import { test } from "node:test";
import assert from "node:assert/strict";
import { initial, post, totals, cents } from "./account.js";
test("reais e valores inválidos", () => {
  assert.equal(cents("13,70"), 1370);
  for (const s of ["1e4", "-1", "1,109", "", "1.000,1"])
    assert.equal(cents(s), 0);
});
test("Pix duplicado e saldo insuficiente mantêm o saldo", () => {
  const s = initial(),
    item = { type: "pix", ref: "1", amount: 110 };
  post(s, item);
  assert.throws(() => post(s, item));
  assert.throws(() => post(s, { type: "pix", amount: 126750 }));
  assert.equal(totals(s).balance, 126640);
});
test("guardar e resgatar conserva recursos", () => {
  const s = initial();
  post(s, { type: "guardar", amount: 2500 });
  assert.equal(totals(s).saved, 2500);
  assert.throws(() => post(s, { type: "resgatar", amount: 2501 }));
  post(s, { type: "resgatar", amount: 2500 });
  assert.deepEqual(totals(s), totals(initial()));
});
test("bloqueio por cartão e fatura sem duplicar limite", () => {
  const s = initial();
  s.blocked = true;
  assert.throws(() => post(s, { type: "debito", amount: 100 }));
  const buy = { type: "credito", amount: 5000, virtual: true };
  assert.throws(() => post(s, buy));
  s.limit = 20000;
  post(s, buy);
  assert.equal(totals(s).available, 15000);
  post(s, { type: "fatura", amount: 5000 });
  assert.equal(totals(s).available, 20000);
  assert.equal(totals(s).balance, 121750);
  assert.throws(() => post(s, { type: "fatura", amount: 1 }));
});
