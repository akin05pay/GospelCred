const $ = (id) => document.getElementById(id);
const labels = {
  NOT_STARTED: "A iniciar",
  SESSION_CREATED: "Sessão criada",
  IN_PROGRESS: "Em andamento",
  MANUAL_REVIEW: "Revisão manual",
  APPROVED: "Identidade aprovada",
  DECLINED: "Recusada",
  EXPIRED: "Expirada",
  PROCESSING: "Em análise",
  SUBMITTED: "Enviada",
  CANCELED: "Cancelada",
  ERROR: "Erro",
  welcome: "Cadastro criado",
  identity: "Atualização da identidade",
  access: "Acesso detectado",
};
let factor, timer;
function message(text) {
  $("feedback").textContent = text;
}
async function api(path, data, method = data ? "POST" : "GET") {
  const r = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: data ? JSON.stringify(data) : undefined,
  });
  const out = await r.json();
  if (r.status === 401) {
    $("login").hidden = false;
    $("customer").hidden = true;
    $("instruction").textContent = "";
  }
  if (!r.ok) throw new Error(out.erro || "Serviço indisponível.");
  return out;
}
function list(id, rows) {
  $(id).replaceChildren();
  for (const [text, label, cb] of rows.length ? rows : [["Nenhum registro."]]) {
    const li = document.createElement("li");
    li.textContent = text;
    if (cb) {
      const btn = document.createElement("button");
      btn.textContent = label;
      btn.onclick = run(cb);
      li.append(btn);
    }
    $(id).append(li);
  }
}
function run(fn) {
  return async (e) => {
    e.preventDefault();
    const btn = e.submitter || e.currentTarget;
    btn.disabled = true;
    message("Aguarde…");
    try {
      const msg = await fn(e);
      message(typeof msg === "string" ? msg : "Atualizado.");
    } catch (err) {
      message(
        err instanceof TypeError
          ? "Confira sua conexão e tente novamente."
          : err.message,
      );
    } finally {
      btn.disabled = false;
      $("feedback").focus();
    }
  };
}
function countdown(seconds) {
  clearInterval(timer);
  const end = Date.now() + seconds * 1000;
  function tick() {
    let left = Math.max(0, Math.ceil((end - Date.now()) / 1000));
    $("resend").disabled = left > 0;
    $("resend").textContent = left
      ? "Reenviar em " + left + " segundos"
      : "Reenviar";
    if (!left) clearInterval(timer);
  }
  timer = setInterval(tick, 1000);
  tick();
}
const date = (t) => new Date(t * 1000).toLocaleString("pt-BR");
async function load() {
  const p = await api("auth/session");
  $("login").hidden = true;
  $("customer").hidden = false;
  list("progress", [
    ["E-mail confirmado"],
    [p.terms ? "Termos aceitos" : "Confira os termos"],
    [p.phone_verified ? "Telefone confirmado" : "Confirme o telefone"],
    [p.mfa ? "Autenticação reforçada" : "Valide o autenticador"],
    [labels[p.identity.status]],
  ]);
  const steps = [
    p.email_verified,
    p.terms && !!p.name,
    p.phone_verified,
    p.mfa,
    p.identity.status === "APPROVED",
  ];
  $("completion").value = steps.filter(Boolean).length;
  Array.from($("progress").children).forEach((li, i) =>
    li.classList.toggle("done", steps[i]),
  );
  $("profile").hidden = !!(p.terms && p.name);
  $("phone").hidden = p.phone_verified;
  $("factor").hidden = p.mfa;
  $("verify").hidden = !(
    p.name &&
    p.terms &&
    p.phone_verified &&
    p.mfa &&
    ["NOT_STARTED", "EXPIRED", "CANCELED", "ERROR"].includes(p.identity.status)
  );
  countdown(p.resend_after);
  const [mfa, history, notices, prefs, sessions, events] = await Promise.all(
    [
      "security/mfa",
      "kyc/history",
      "notifications",
      "notifications/preferences",
      "security/sessions",
      "security/events",
    ].map((x) => api(x)),
  );
  factor = mfa.factors[0] || mfa.pending[0];
  $("enroll").hidden = !!factor;
  $("cancelFactor").hidden = !!mfa.factors.length || !factor;
  if (!$("cancelFactor").hidden && !$("instruction").textContent)
    $("instruction").textContent =
      "Já adicionou a conta ao autenticador? Digite o código. Se perdeu a chave, cancele a configuração e comece de novo.";
  for (const name of ["sms", "whatsapp"])
    $("channels").elements[name].checked = prefs[name];
  list(
    "history",
    history.map((x) => [date(x.at) + " • " + x.type]),
  );
  list(
    "messages",
    notices.map((x) => [
      (labels[x.event] || x.event) + " • " + x.channel + " • " + x.status,
      "Marcar como lida",
      x.read
        ? null
        : async () => {
            await api("notifications/read", { id: x.id });
            await load();
          },
    ]),
  );
  list(
    "sessions",
    sessions.map((x) => [
      (x.current ? "Este acesso" : "Outro acesso") +
        " • até " +
        date(x.expires),
      "Revogar",
      async () => {
        await api("security/sessions/" + x.id, {}, "DELETE");
        location.reload();
      },
    ]),
  );
  list(
    "events",
    events.map((x) => [date(x.at) + " • " + x.type]),
  );
}
const values = (id) => Object.fromEntries(new FormData($(id)));
$("size").onclick = () => document.documentElement.classList.toggle("large");
$("credentials").onsubmit = run(async (e) => {
  const op = e.submitter.value,
    data = values("credentials");
  $("credentials").reset();
  if (op === "recovery") delete data.password;
  const r = await api("auth/" + op, data);
  if (r.authenticated) await load();
  return r.message;
});
$("exit").onclick = run(async () => {
  await api("auth/logout", {});
  location.replace("/entrar");
});
$("profile").onsubmit = run(async () => {
  await api(
    "customers/me",
    { name: values("profile").name, terms: true },
    "PATCH",
  );
  await load();
});
$("phone").onsubmit = run(async (e) => {
  const op = e.submitter.value,
    d = values("phone");
  $("phone").elements.code.value = "";
  if (op !== "verify") delete d.code;
  const r = await api("auth/otp/" + op, d);
  if (r.verified) await load();
  else {
    countdown(60);
    return "Se autorizado, confira o SMS.";
  }
});
$("cancelFactor").onclick = run(async () => {
  await api("security/step-up", { cancel: factor });
  $("instruction").textContent = "";
  $("factor").reset();
  await load();
});
$("enroll").onclick = run(async () => {
  const r = await api("security/step-up", { enroll: true });
  factor = r.id;
  $("enroll").hidden = true;
  $("cancelFactor").hidden = false;
  $("instruction").textContent =
    "Digite esta chave apenas no aplicativo autenticador. " + r.secret;
});
$("factor").onsubmit = run(async () => {
  const d = values("factor");
  $("factor").reset();
  await api("security/step-up", { factor, code: d.code });
  $("instruction").textContent = "";
  await load();
});
$("channels").onsubmit = run(async () => {
  let d = values("channels");
  await api(
    "notifications/preferences",
    { sms: !!d.sms, whatsapp: !!d.whatsapp },
    "PATCH",
  );
});
$("refresh").onclick = run(load);
for (const id of ["verify", "company"])
  $(id).onclick = run(async () => {
    const r = await api(
      id === "verify"
        ? "kyc/session"
        : "kyb/session?org=" + encodeURIComponent($("org").value),
      {},
    );
    if (r.url) location.assign(r.url);
    else {
      await load();
      return labels[r.status];
    }
  });
$("integrations").onclick = run(async () =>
  list(
    "services",
    Object.entries(await api("admin/integrations/status")).map(([k, v]) => [
      k + " • " + v.status,
    ]),
  ),
);
const scope = () => "?org=" + encodeURIComponent($("scope").value);
$("queue").onclick = run(async () =>
  list(
    "cases",
    (await api("compliance/cases" + scope())).map((x) => [
      x.id + " • " + labels[x.status] + " • " + x.review,
    ]),
  ),
);
$("review").onsubmit = run(async () => {
  let d = values("review");
  await api(
    "compliance/cases/" + encodeURIComponent(d.id) + "/review" + scope(),
    d,
  );
  $("review").reset();
});
load()
  .then(() => message(""))
  .catch((e) => message($("login").hidden ? e.message : ""));
