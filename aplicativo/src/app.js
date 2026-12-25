import { nano, bindNano, restart } from "./nano.js";
import {
  createIcons,
  BriefcaseBusiness,
  Sandwich,
  Armchair,
  Wrench,
  BusFront,
  Fuel,
  Stethoscope,
  Sprout,
  CircleDashed,
  Volume2,
  House,
  WalletCards,
  ArrowDownLeft,
  ArrowUpRight,
  ArrowLeft,
  Eye,
  EyeOff,
  ChevronRight,
  ReceiptText,
  HeartHandshake,
  Menu,
  BookOpen,
  PiggyBank,
  Lock,
  LockOpen,
  ShieldCheck,
  Copy,
  Barcode,
  Smartphone,
  Check,
  Download,
  HelpCircle,
  ShoppingBasket,
  QrCode,
  RefreshCw,
  CalendarDays,
  ChartPie,
  Church,
} from "lucide";
import QRCode from "qrcode";
import { initial, cents, totals, post, check } from "./account.js";
const icons = {
  BriefcaseBusiness,
  Sandwich,
  Armchair,
  Wrench,
  BusFront,
  Fuel,
  Stethoscope,
  Sprout,
  CircleDashed,
  Volume2,
  House,
  WalletCards,
  ArrowDownLeft,
  ArrowUpRight,
  ArrowLeft,
  Eye,
  EyeOff,
  ChevronRight,
  ReceiptText,
  HeartHandshake,
  Menu,
  BookOpen,
  PiggyBank,
  Lock,
  LockOpen,
  ShieldCheck,
  Copy,
  Barcode,
  Smartphone,
  Check,
  Download,
  HelpCircle,
  ShoppingBasket,
  QrCode,
  RefreshCw,
  CalendarDays,
  ChartPie,
  Church,
};
const $ = (s) => document.querySelector(s),
  main = $("main"),
  key = "gc:conta1";
const account = JSON.parse($("#account")?.textContent || "null");
const safeName =
  account?.name.replace(/[^\p{L}\p{M} .'-]/gu, "").trim() || "Visitante";
if (account) {
  $(".avatar").textContent = safeName[0].toUpperCase();
  $(".avatar").href = "/perfil";
  $(".brand").href = "/";
  window.addEventListener("pageshow", (e) => {
    if (e.persisted) location.reload();
  });
}
let state = account
    ? account.state || { ...initial(), items: [] }
    : JSON.parse(localStorage.getItem(key) || "null") || initial(),
  pending,
  virtual = false,
  filter = "todos",
  install;
const svg = (name) =>
  name === "Pix"
    ? '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M10 2Q12 0 14 2L22 10Q24 12 22 14L14 22Q12 24 10 22L2 14Q0 12 2 10Z M4 8H8L12 12L16 8H20M4 16H8L12 12L16 16H20"/></svg>'
    : '<i data-lucide="' + name + '"></i>';
const fmt = (n) =>
  new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(
    n / 100,
  );
const money = (n) => (state.hidden ? "••••" : fmt(n));
const date = (t) =>
  new Date(t).toLocaleString("pt-BR", {
    timeZone: "America/Sao_Paulo",
    dateStyle: "short",
    timeStyle: "short",
  }) + " BRT";
const nav = [
  ["inicio", "House", "Início"],
  ["pix", "Pix", "Pix"],
  ["cartao", "WalletCards", "Cartões"],
  ["extrato", "ReceiptText", "Extrato"],
  ["mais", "Menu", "Mais"],
];
const kinds = {
  saldo: "Saldo inicial",
  pix: "Pix enviado",
  receber: "Pix recebido",
  guardar: "Depósito na reserva",
  resgatar: "Resgate",
  debito: "Compra no débito",
  credito: "Compra no crédito",
  fatura: "Pagamento de fatura",
  boleto: "Boleto pago",
};
const destinations = [
  "Ana Oliveira",
  "João Lima",
  "Mercado do Bairro",
  "Farmácia Central",
];
const verses = [
  [
    "O Senhor é o meu pastor, nada me faltará.",
    "Salmos 23:1",
    "Que Deus nos dê sabedoria para cuidar da nossa casa e partilhar o que temos.",
  ],
  [
    "Amai-vos uns aos outros.",
    "João 13:34",
    "Senhor, ajuda-nos a ouvir quem precisa e a oferecer ajuda sem esperar nada em troca.",
  ],
  [
    "Tudo tem o seu tempo determinado.",
    "Eclesiastes 3:1",
    "Que Deus nos dê serenidade para esperar e clareza para decidir.",
  ],
  [
    "Orai sem cessar.",
    "1 Tessalonicenses 5:17",
    "Senhor, dá-nos paz nas preocupações e coragem para pedir ajuda.",
  ],
];
const day = Math.floor((Date.now() - 10800000) / 86400000) % verses.length;
let verse = day;
const stages = [
  "Interesse registrado",
  "Lote de 2.000 confirmado",
  "Emissão aprovada",
  "Em produção",
  "Enviado",
  "Entregue",
];
async function save() {
  if (account) {
    state.version++;
    try {
      const res = await fetch("/estado", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRF": account.csrf },
        body: JSON.stringify(state),
      });
      if (res.status !== 204) throw Error();
      return;
    } catch {
      document.body.innerHTML =
        '<main class="wrap"><section><h1>Atualize sua conta</h1><p>Não foi possível confirmar a operação. Verifique o extrato antes de repetir.</p><a href="/conta#extrato">Consultar extrato</a><a class="primary" href="/">Voltar ao portal</a></section></main>';
      throw Error("Falha ao salvar");
    }
  }
  if (
    (JSON.parse(localStorage.getItem(key) || "null")?.version || 0) !==
    state.version
  ) {
    location.reload();
    throw Error("Conta atualizada em outra aba.");
  }
  state.version++;
  try {
    localStorage.setItem(key, JSON.stringify(state));
  } catch {
    location.reload();
    throw Error("Armazenamento indisponível");
  }
}
const go = (r) => (location.hash === "#" + r ? render() : (location.hash = r));
const btn = (action, label, icon = "", cls = "primary") =>
  '<button class="' +
  cls +
  '" data-action="' +
  action +
  '">' +
  (icon ? svg(icon) : "") +
  label +
  "</button>";
const link = (r, label, icon, desc = "") =>
  '<a class="row" href="#' +
  r +
  '"><span class="ico">' +
  svg(icon) +
  '</span><span class="grow">' +
  label +
  (desc ? "<small>" + desc + "</small>" : "") +
  "</span>" +
  svg("ChevronRight") +
  "</a>";
const box = (html) => "<section>" + html + "</section>";
const title = (s, back = "inicio") =>
  '<div class="title"><a href="#' +
  back +
  '" aria-label="Voltar">' +
  svg("ArrowLeft") +
  "</a><h1>" +
  s +
  "</h1></div>";
const info = (label, v) =>
  '<div class="line"><span>' + label + "</span><b>" + v + "</b></div>";
const totalInput =
  '<label>Valor em reais<input name="value" inputmode="decimal" placeholder="0,00" required maxlength="9"></label>';
const form = (type, html, submit = "Conferir dados") =>
  '<form data-type="' +
  type +
  '">' +
  html +
  '<button class="primary">' +
  submit +
  "</button></form>";
const msg = (s) => '<p class="notice">' + s + "</p>";
const option = (name, label, items) =>
  "<label>" +
  label +
  '<select name="' +
  name +
  '">' +
  items.map((v, i) => '<option value="' + i + '">' + v + "</option>").join("") +
  "</select></label>";
const credit = (t) => ["saldo", "receber", "resgatar"].includes(t);
function entries(items) {
  return (
    items
      .map(
        (i) =>
          '<a class="row" href="#recibo/' +
          i.id +
          '"><span class="ico">' +
          svg(
            credit(i.type)
              ? "ArrowDownLeft"
              : i.type === "pix"
                ? "ArrowUpRight"
                : "ReceiptText",
          ) +
          '</span><span class="grow">' +
          i.name +
          "<small>" +
          kinds[i.type] +
          '</small></span><b class="' +
          (credit(i.type) ? "positive" : "") +
          '">' +
          (state.hidden ? "" : credit(i.type) ? "+ " : "− ") +
          money(i.amount) +
          "</b></a>",
      )
      .join("") || "<p>Nenhuma movimentação.</p>"
  );
}
function word() {
  return (
    '<a class="word" href="#palavra"><small>' +
    svg("BookOpen") +
    " Palavra do dia</small><blockquote>“" +
    verses[day][0] +
    "”</blockquote><b>" +
    verses[day][1] +
    "</b></a>"
  );
}
function home(t) {
  const actions = [
    ["pix", "Pix", "Pix"],
    ["receber", "QrCode", "Receber"],
    ["pagar", "Barcode", "Pagar"],
    ["reserva", "PiggyBank", "Guardar"],
  ];
  return (
    '<div class="hello"><h1>A paz do Senhor, Maria!</h1><span>Minha conta</span></div><div class="grid"><div><div class="balance"><div>Saldo disponível <button data-action="hide" aria-label="' +
    (state.hidden ? "Mostrar" : "Ocultar") +
    ' valores">' +
    svg(state.hidden ? "EyeOff" : "Eye") +
    "</button></div><strong>" +
    money(t.balance) +
    '</strong><a href="#extrato">Ver extrato ' +
    svg("ChevronRight") +
    '</a></div><div class="actions">' +
    actions
      .map(
        ([r, i, l]) =>
          '<a href="#' + r + '"><span>' + svg(i) + "</span>" + l + "</a>",
      )
      .join("") +
    '</div><a class="growlink" href="#nano">' +
    svg("Sprout") +
    "<div>Nanocrédito<small>Aprenda com 7 histórias do dia a dia</small></div>" +
    svg("ChevronRight") +
    "</a>" +
    box(
      '<div class="line"><h2>Últimos movimentos</h2><a href="#extrato">Ver todos</a></div>' +
        entries(state.items.slice(0, 3)),
    ) +
    "</div><div>" +
    word() +
    box(
      '<a href="#cartao" class="mini"><img src="cartao.svg" alt=""><span class="grow"><b>Meu cartão</b><small>Final 0427 · ' +
        (state.blocked ? "Bloqueado" : "Ativo") +
        "</small></span>" +
        svg("ChevronRight") +
        "</a>",
    ) +
    box(
      link("orcamento", "Meu orçamento", "ChartPie") +
        link("comunidade", "Corrente do bem", "HeartHandshake"),
    ) +
    "</div></div>"
  );
}
function render() {
  const [r, id] = location.hash.slice(1).split("/");
  const t = totals(state);
  if (r !== "conferir") pending = null;
  const active = nav.some((a) => a[0] === r)
    ? r
    : !r
      ? "inicio"
      : ["enviar", "receber", "colar"].includes(r)
        ? "pix"
        : ["compra", "fatura", "pedido"].includes(r)
          ? "cartao"
          : "mais";
  $("nav").innerHTML = nav
    .map(
      ([path, i, l]) =>
        "<a " +
        (path === active ? 'aria-current="page"' : "") +
        ' href="#' +
        path +
        '">' +
        svg(i) +
        l +
        "</a>",
    )
    .join("");
  let html = "";
  const block = virtual ? "virtual" : "blocked";
  if (main.querySelector(".nano")) window.speechSynthesis?.cancel();
  switch (r) {
    case "nano":
      html = nano(id, { svg, fmt, title });
      break;
    case "pix":
      html =
        title("Área Pix") +
        box(
          link(
            "enviar",
            "Enviar Pix",
            "ArrowUpRight",
            "Escolher um contato de teste",
          ) +
            link(
              "receber",
              "Receber Pix",
              "QrCode",
              "Gerar código de demonstração",
            ) +
            link(
              "colar",
              "Pix copia e cola",
              "Copy",
              "Usar um código Gospel Cred",
            ),
        ) +
        msg(
          "Use somente os exemplos do aplicativo. Nenhuma chave real é necessária.",
        );
      break;
    case "enviar":
    case "receber":
      html =
        title(r === "enviar" ? "Enviar Pix" : "Receber Pix", "pix") +
        box(
          form(
            r,
            option(
              "to",
              r === "enviar" ? "Para quem?" : "Quem vai enviar?",
              destinations,
            ) + totalInput,
            r === "enviar" ? "Revisar envio" : "Gerar QR de teste",
          ),
        );
      break;
    case "colar":
      html =
        title("Pix copia e cola", "pix") +
        box(
          form(
            "colar",
            '<label>Código de demonstração<input required name="code" placeholder="GC-DEMO-…"></label>',
          ),
        ) +
        msg("Aceita somente códigos gerados em Receber Pix neste simulador.");
      break;
    case "pagar":
      html =
        title("Pagar conta") +
        box(
          form(
            "boleto",
            option("to", "Boleto de exemplo", [
              "Energia · R$ 96,30",
              "Água · R$ 48,50",
              "Internet · R$ 75,00",
            ]),
          ),
        );
      break;
    case "conferir":
      if (!pending) return go("inicio");
      html =
        title("Confira com calma") +
        box(
          "<h2>" +
            kinds[pending.type] +
            "</h2>" +
            info("Descrição", pending.name) +
            info("Valor", fmt(pending.amount)) +
            (pending.type === "receber"
              ? '<canvas id="qr" aria-label="QR fictício"></canvas><input aria-label="Código de teste" id="code" readonly value="' +
                pending.ref +
                '">' +
                btn("copy", "Copiar código", "Copy", "secondary")
              : "") +
            info(
              pending.type === "credito"
                ? "Limite após a compra"
                : "Saldo após a operação",
              fmt(
                pending.type === "credito"
                  ? t.available - pending.amount
                  : t.balance +
                      (credit(pending.type) ? 1 : -1) * pending.amount,
              ),
            ) +
            msg("Simulação sem valor financeiro.") +
            btn("confirm", "Confirmar simulação", "Check") +
            btn("cancel", "Cancelar", "", "secondary"),
        );
      break;
    case "extrato": {
      const opts = ["todos", "entradas", "saídas", "crédito"];
      const list = state.items.filter(
        (x) =>
          filter === "todos" ||
          (filter === "crédito"
            ? x.type === "credito"
            : x.type !== "credito" &&
              (filter === "entradas") === credit(x.type)),
      );
      html =
        title("Extrato") +
        box(
          info("Saldo", money(t.balance)) +
            '<div class="tabs">' +
            opts
              .map((x) => btn("filter:" + x, x, "", filter === x ? "on" : ""))
              .join("") +
            "</div>" +
            entries(list),
        );
      break;
    }
    case "recibo": {
      const i = state.items.find((x) => x.id === id);
      if (!i) return go("extrato");
      html =
        title("Comprovante de teste", "extrato") +
        box(
          "<h2>" +
            kinds[i.type] +
            "</h2>" +
            info("Valor", fmt(i.amount)) +
            info("Descrição", i.name) +
            info("Data", date(i.time)) +
            info("Registro", i.id) +
            msg("Exemplo fictício. Não comprova pagamento real.") +
            link("inicio", "Voltar ao início", "House"),
        );
      break;
    }
    case "cartao":
      html =
        title("Meus cartões") +
        box(
          '<div class="tabs">' +
            btn("physical", "Físico", "", virtual ? "" : "on") +
            btn("virtual", "Virtual", "", virtual ? "on" : "") +
            '</div><img class="plastic ' +
            (virtual ? "other" : "") +
            '" src="cartao.svg" alt="Cartão Gospel Cred">' +
            info(
              virtual ? "Virtual • 0612" : "Físico • 0427",
              state[block] ? "Bloqueado" : "Ativo",
            ) +
            btn(
              "block",
              state[block] ? "Desbloquear" : "Bloquear",
              state[block] ? "LockOpen" : "Lock",
              "secondary",
            ) +
            link("compra", "Simular compra", "ShoppingBasket") +
            link(
              "fatura",
              "Limite e fatura",
              "ReceiptText",
              money(t.bill) + " em aberto",
            ) +
            link("pedido", "Acompanhar entrega", "Smartphone"),
        );
      break;
    case "compra":
      html =
        title("Simular compra", "cartao") +
        box(
          state[block]
            ? msg("Cartão bloqueado. Volte aos cartões para desbloquear.")
            : form(
                "compra",
                option("mode", virtual ? "Cartão virtual" : "Cartão físico", [
                  "Débito",
                  "Crédito",
                ]) +
                  option("to", "Loja fictícia", destinations.slice(2)) +
                  totalInput,
              ),
        );
      break;
    case "fatura":
      html =
        title("Limite e fatura", "cartao") +
        box(
          info("Saldo da conta", money(t.balance)) +
            info("Garantia do titular", money(0)) +
            info("Limite adicional", money(state.limit)) +
            info("Fatura aberta", money(t.bill)) +
            info("Crédito disponível", money(t.available)) +
            (state.limit
              ? msg("Pagar a fatura recompõe o limite existente.")
              : msg(
                  "Sem limite aprovado. Apenas o emissor pode conceder crédito. A fé e as indicações não influenciam a decisão.",
                ) + btn("limit", "Simular limite de R$ 200")) +
            (t.bill ? form("fatura", totalInput, "Revisar pagamento") : "") +
            entries(
              state.items.filter((x) => ["credito", "fatura"].includes(x.type)),
            ),
        );
      break;
    case "pedido":
      html =
        title("Meu pedido", "cartao") +
        box(
          "<h2>Primeiro lote • Exemplo</h2><p>Meta de 2.000 participantes. Previsão de 45 dias após o início da implantação.</p><ol>" +
            stages
              .map(
                (s, i) =>
                  '<li class="' +
                  (i <= state.stage ? "done" : "") +
                  '">' +
                  s +
                  "</li>",
              )
              .join("") +
            "</ol>" +
            btn(
              "next",
              state.stage === 5 ? "Reiniciar exemplo" : "Simular próxima etapa",
            ),
        );
      break;
    case "reserva":
      html =
        title("Minha reserva") +
        box(
          info("Saldo disponível", money(t.balance)) +
            info("Já guardei", money(t.saved)) +
            info("Minha meta", money(state.goal)) +
            '<progress aria-label="Meta de economia" value="' +
            t.saved +
            '" max="' +
            state.goal +
            '"></progress>' +
            form(
              "guardar",
              option("mode", "O que deseja fazer?", [
                "Guardar",
                "Resgatar",
                "Alterar a meta",
              ]) + totalInput,
            ) +
            msg(
              "O valor fica separado do saldo. Sem rendimento ou uso como garantia.",
            ),
        );
      break;
    case "orcamento": {
      const expenses = state.items.filter((x) =>
        ["pix", "boleto", "debito", "credito"].includes(x.type),
      );
      const sum = (a) => a.reduce((n, x) => n + x.amount, 0);
      html =
        title("Meu orçamento") +
        box(
          "<h2>Gastos desde o início</h2>" +
            ["pix", "boleto", "debito", "credito"]
              .map((k) =>
                info(
                  kinds[k],
                  money(sum(expenses.filter((x) => x.type === k))),
                ),
              )
              .join("") +
            info("Total", money(sum(expenses))) +
            msg(
              "A compra no crédito entra uma vez. O pagamento da fatura não conta como outra compra.",
            ) +
            link("reserva", "Planejar minha reserva", "PiggyBank"),
        );
      break;
    }
    case "palavra":
      html =
        title("Momento com Deus") +
        '<img class="photo" src="oracao.webp" alt="Irmãs em oração">' +
        box(
          "<blockquote>“" +
            verses[verse][0] +
            "”</blockquote><b>" +
            verses[verse][1] +
            "</b><h2>Vamos orar?</h2><p>" +
            verses[verse][2] +
            " Amém.</p>" +
            btn("verse", "Outra leitura", "BookOpen", "secondary"),
        );
      break;
    case "comunidade":
      html =
        title("Corrente do bem") +
        box(
          '<h2>Uma oficina para as famílias</h2><p>De R$ 10 de um serviço fictício, R$ 4 cobrem custos, R$ 2 a operação e R$ 1 a comissão de indicação. Escolha como dividir os R$ 3 restantes.</p><label>Minha parte<input type="range" min="0" max="300" step="10" value="100" id="part"></label><div id="split"></div>' +
            info("Limite concedido", fmt(0)) +
            msg(
              "Exemplo sem contratação. A participação é livre. A igreja poderá receber comissão por adesões elegíveis, sem acesso ao seu extrato.",
            ) +
            link("nano", "Nanocrédito", "Sprout") +
            link("palavra", "Momento com Deus", "BookOpen"),
        );
      break;
    case "tarifas":
      html =
        title("Planos e tarifas", "mais") +
        box(
          "<h2>Plano básico gratuito</h2><p>Pix, cartão, reserva e extrato de teste sem tarifas.</p><h2>Oficinas de orçamento</h2>" +
            info("Mensal · exemplo", fmt(1490)) +
            info("Anual · exemplo", fmt(14990)) +
            msg(
              "Planos opcionais em estudo. Sem cobrança, contratação ou garantia de crédito. A igreja poderá receber uma comissão por indicação elegível.",
            ) +
            link("comunidade", "Simular benefício", "HeartHandshake"),
        );
      break;
    case "mais":
      html =
        title("Mais opções") +
        box(
          (account
            ? '<a class="row" href="/planos">Planos e tarifas →</a><a class="row" href="/mensagens">Atendimento →</a>'
            : link("tarifas", "Planos e tarifas", "ReceiptText")) +
            link("nano", "Nanocrédito", "Sprout") +
            link("palavra", "Momento com Deus", "BookOpen") +
            link("comunidade", "Corrente do bem", "Church") +
            link("orcamento", "Meu orçamento", "ChartPie") +
            link("reserva", "Minha reserva", "PiggyBank") +
            link("pedido", "Meu pedido", "Smartphone") +
            link("ajuda", "Ajuda e segurança", "ShieldCheck") +
            (!account &&
            location.protocol === "https:" &&
            !document.documentElement.hasAttribute("data-standalone") &&
            location.hostname !== "demo.invalid"
              ? '<a class="row" href="Gospel-Cred-Demo.apk" download>' +
                svg("Download") +
                " Baixar APK de demonstração</a>"
              : "") +
            (install ? btn("install", "Instalar aplicativo", "Download") : "") +
            link("reset", "Recomeçar a demonstração", "RefreshCw"),
        );
      break;
    case "ajuda":
      html =
        title("Ajuda e segurança") +
        box(
          "<h2>Esta é uma conta fictícia</h2><p>Maria é uma personagem. Os valores ficam neste dispositivo. Não informe dados pessoais. Você pode apagar as simulações em Mais.</p><h2>Cuide da sua segurança</h2><p>Nunca pague Pix para liberar crédito. Não compartilhe senhas, códigos ou fotos do cartão.</p><p>Use A+ para ampliar o texto. Toque no olho para ocultar valores no resumo.</p>" +
            link("mais", "Mais opções", "Menu"),
        );
      break;
    case "reset":
      html =
        title("Recomeçar", "mais") +
        box(
          "<p>Apagar os movimentos e as configurações de teste deste aparelho?</p>" +
            btn("reset", "Sim, recomeçar") +
            btn("cancel", "Cancelar", "", "secondary"),
        );
      break;
    default:
      html = home(t);
  }
  if (account) {
    html = html
      .replaceAll('src="cartao.svg"', 'src="/assets/cartao.svg"')
      .replaceAll('src="oracao.webp"', 'src="/assets/oracao.webp"')
      .replace(
        "A paz do Senhor, Maria!",
        "A paz do Senhor, " + safeName.split(" ")[0] + "!",
      )
      .replace(
        "Maria é uma personagem. Os valores ficam neste dispositivo.",
        "Os dados de teste ficam no servidor desta conta.",
      );
    html = '<a class="row" href="/">← Meu portal</a>' + html;
  }
  main.innerHTML = html + '<p id="error" role="alert" tabindex="-1"></p>';
  createIcons({ icons });
  if ($("[data-story]")) bindNano($("[data-story]"), fmt);
  if ($("#qr")) QRCode.toCanvas($("#qr"), pending.ref, { width: 230 });
  if ($("#part")) {
    const split = () =>
      ($("#split").innerHTML =
        info("Meu benefício", fmt(+$("#part").value)) +
        info("Para a comunidade", fmt(300 - $("#part").value)));
    $("#part").oninput = split;
    split();
  }
  main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}
function warn(s) {
  $("#error").textContent = s;
  $("#error").focus();
}
main.onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target,
    d = Object.fromEntries(new FormData(f));
  let type = f.dataset.type,
    amount = cents(d.value || ""),
    name = destinations[d.to],
    ref;
  if (type === "colar") {
    const m = /^GC-DEMO-([0-3])-(\d{1,8})-(\d{13})$/.exec(d.code.trim());
    if (!m) return warn("Cole um código de teste válido.");
    type = "pix";
    name = destinations[m[1]];
    amount = +m[2];
    ref = m[0];
  }
  if (type === "enviar") type = "pix";
  if (type === "receber")
    ref = "GC-DEMO-" + d.to + "-" + amount + "-" + Date.now();
  if (type === "boleto") {
    name = ["Energia", "Água", "Internet"][d.to];
    amount = [9630, 4850, 7500][d.to];
    ref = "boleto-" + d.to;
  }
  if (type === "compra") {
    type = +d.mode ? "credito" : "debito";
    name = destinations[2 + Number(d.to)] + " · " + (virtual ? "0612" : "0427");
  }
  if (type === "guardar") {
    if (d.mode === "2") {
      if (!amount) return warn("Informe uma meta válida.");
      state.goal = amount;
      await save();
      return render();
    }
    if (+d.mode) type = "resgatar";
  }
  const item = {
    type,
    amount,
    name: name || (account ? "Minha conta" : "Maria Lima"),
    ref,
    virtual,
  };
  const error = check(state, item);
  if (error) return warn(error);
  if (ref && state.items.some((x) => x.ref === ref))
    return warn("Este código já foi usado.");
  pending = item;
  go("conferir");
};
main.onclick = async (e) => {
  const el = e.target.closest("[data-action]");
  if (!el) return;
  const [a, b] = el.dataset.action.split(":");
  if (a === "confirm" && pending) {
    el.disabled = true;
    try {
      post(state, pending);
      pending = null;
      await save();
      return location.replace("#recibo/" + state.items[0].id);
    } catch (err) {
      if (!$("#error")) return;
      return warn(err.message);
    }
  }
  if (a === "cancel") {
    pending = null;
    return go("inicio");
  }
  if (a === "copy") {
    const code = $("#code");
    try {
      await navigator.clipboard.writeText(code.value);
      el.textContent = "Código copiado";
    } catch {
      code.select();
      el.textContent = "Use Copiar no celular";
    }
    return;
  }
  if (a === "install" && install) {
    install.prompt();
    install = null;
    return;
  }
  if (a === "physical" || a === "virtual") virtual = a === "virtual";
  else if (a === "verse") verse = (verse + 1) % verses.length;
  else if (a === "filter") filter = b;
  else {
    if (a === "hide") state.hidden = !state.hidden;
    if (a === "block") {
      const k = virtual ? "virtual" : "blocked";
      state[k] = !state[k];
    }
    if (a === "limit") state.limit = 20000;
    if (a === "next") state.stage = (state.stage + 1) % stages.length;
    if (a === "reset") {
      restart();
      state = {
        ...initial(),
        ...(account ? { items: [] } : {}),
        version: state.version,
      };
      filter = "todos";
      virtual = false;
      await save();
      return go("inicio");
    }
    await save();
  }
  render();
};
function resize() {
  document.documentElement.classList.toggle("large", !!state.large);
  $("#size").textContent = state.large ? "A−" : "A+";
  $("#size").ariaLabel = state.large ? "Letra normal" : "Aumentar letra";
}
$("#size").onclick = async () => {
  state.large = !state.large;
  await save();
  resize();
};
window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  install = e;
  if (location.hash === "#mais") render();
});
window.addEventListener("storage", (e) => {
  if (!account && e.key === key) location.reload();
});
window.onhashchange = render;
if (
  !account &&
  "serviceWorker" in navigator &&
  location.protocol !== "file:" &&
  !document.documentElement.hasAttribute("data-standalone") &&
  location.hostname !== "demo.invalid"
)
  navigator.serviceWorker.register("./sw.js");
resize();
render();
