export function initial() {
  const now = Date.now();
  return {
    version: 0,
    blocked: false,
    virtual: false,
    limit: 0,
    goal: 50000,
    stage: 0,
    hidden: false,
    items: [
      {
        id: "GC03",
        type: "debito",
        name: "Mercado do Bairro",
        amount: 8250,
        time: now - 3600000,
      },
      {
        id: "GC02",
        type: "receber",
        name: "Ana Oliveira",
        amount: 35000,
        time: now - 7200000,
      },
      {
        id: "GC01",
        type: "saldo",
        name: "Saldo inicial",
        amount: 100000,
        time: now - 86400000,
      },
    ],
  };
}
export function cents(value) {
  const v = value.trim();
  if (!/^\d{1,6}([.,]\d{1,2})?$/.test(v)) return 0;
  const [a, b = ""] = v.split(/[.,]/);
  return Number(a) * 100 + Number(b.padEnd(2, "0"));
}
export function totals(state) {
  let balance = 0,
    saved = 0,
    bill = 0;
  for (const { amount: n, type: t } of state.items) {
    if (["saldo", "receber", "resgatar"].includes(t)) balance += n;
    else if (t !== "credito") balance -= n;
    if (t === "guardar") saved += n;
    if (t === "resgatar") saved -= n;
    if (t === "credito") bill += n;
    if (t === "fatura") bill -= n;
  }
  return { balance, saved, bill, available: state.limit - bill };
}
export function check(state, { type, amount, virtual }) {
  const { balance, saved, bill, available } = totals(state);
  if (!Number.isSafeInteger(amount) || amount <= 0 || amount > 99999999)
    return "Informe um valor positivo com até duas casas decimais.";
  if (
    ![
      "receber",
      "pix",
      "guardar",
      "resgatar",
      "debito",
      "credito",
      "fatura",
      "boleto",
    ].includes(type)
  )
    return "Operação inválida.";
  if (
    ["debito", "credito"].includes(type) &&
    state[virtual ? "virtual" : "blocked"]
  )
    return "Este cartão está bloqueado.";
  if (type === "credito" && amount > available)
    return "Limite insuficiente. Escolha débito ou reduza o valor.";
  if (type === "resgatar" && amount > saved)
    return "Valor maior que sua reserva.";
  if (type === "fatura" && amount > bill) return "Valor maior que a fatura.";
  if (!["receber", "credito"].includes(type) && amount > balance)
    return "Saldo insuficiente. Confira o valor.";
}
export function post(state, item) {
  const err = check(state, item);
  if (err) throw Error(err);
  if (item.ref && state.items.some((x) => x.ref === item.ref))
    throw Error("Este código já foi usado.");
  state.items.unshift({
    ...item,
    time: Date.now(),
    id: "GC" + String(state.items.length + 1).padStart(2, "0"),
  });
}
