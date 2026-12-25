import { cents } from "./account.js";
export const stories = [
  [
    "Entrevista de emprego",
    "BriefcaseBusiness",
    18,
    "Rute foi chamada para uma entrevista amanhã. Ela tem a roupa pronta, mas falta o dinheiro da ida e da volta.",
    "Uma contratação ainda é incerta. Conte apenas com o dinheiro que já tem data para chegar.",
    "Perguntar se a primeira conversa pode ser por vídeo.",
    "Contar com o primeiro salário antes da contratação.",
    "Pedir uma conversa por vídeo ou combinar uma carona.",
  ],
  [
    "Lanche",
    "Sandwich",
    9,
    "João saiu cedo para trabalhar e ficou sem dinheiro para comer até o fim do turno.",
    "Se o lanche faltar todo dia, várias dívidas pequenas podem consumir a renda da semana.",
    "Pedir um empréstimo novo a cada turno.",
    "Buscar uma refeição solidária hoje e planejar a semana.",
    "Consultar uma cozinha comunitária ou pedir ajuda para a refeição.",
  ],
  [
    "Móvel quebrado",
    "Armchair",
    65,
    "A dobradiça do armário de Ana soltou. Uma porta ficou pendurada.",
    "Primeiro, afaste as pessoas do móvel. Um reparo seguro pode custar menos que a troca.",
    "Pedir um orçamento para a peça e a mão de obra.",
    "Comprar outro armário sem saber o custo do reparo.",
    "Verificar a garantia e buscar uma indicação de marceneiro.",
  ],
  [
    "Conserto",
    "Wrench",
    48,
    "A bicicleta de Paulo furou. É com ela que ele faz entregas no bairro.",
    "Compare o conserto com o que sobra das entregas depois das despesas. Nem todo dinheiro recebido é ganho.",
    "Contar o valor bruto de todas as entregas como sobra.",
    "Confirmar o preço na oficina e calcular o ganho líquido.",
    "Combinar uma bicicleta emprestada enquanto faz o orçamento.",
  ],
  [
    "Passagem de ônibus",
    "BusFront",
    12,
    "Ester precisa ir ao curso e voltar para casa. A passagem de ida custa seis reais.",
    "Planejar o retorno evita ficar sem condução. Confira também se há tarifa social.",
    "Separar o valor das duas passagens.",
    "Comprar só a ida e deixar a volta para depois.",
    "Verificar o passe estudantil ou uma carona segura.",
  ],
  [
    "Combustível do dia",
    "Fuel",
    35,
    "Davi tem um serviço confirmado do outro lado da cidade. Precisa abastecer para ir e voltar.",
    "Desconte o combustível e os outros gastos do serviço antes de planejar a devolução.",
    "Usar todo o limite para encher o tanque.",
    "Calcular a distância e abastecer só o necessário.",
    "Combinar um adiantamento de transporte com o contratante.",
  ],
  [
    "Consulta ou exame",
    "Stethoscope",
    90,
    "Lia precisa de uma consulta de rotina. O orçamento do mês já está apertado.",
    "Procure a unidade básica de saúde para conhecer as opções do SUS. Em urgência, procure atendimento imediato.",
    "Verificar o atendimento público e o prazo indicado para o cuidado.",
    "Deixar de comprar os remédios para pagar uma parcela.",
    "Consultar a UBS sobre atendimento e encaminhamento.",
  ],
];
export function plan(cost, own, free) {
  if (![cost, own, free].every((x) => Number.isSafeInteger(x) && x >= 0))
    throw Error("Valor inválido");
  const gap = Math.max(0, cost - own);
  return { gap, rest: free - gap, fee: gap ? 300 : 0 };
}
const completed = new Set();
export function restart() {
  completed.clear();
}
export function nano(id, { svg, fmt, title }) {
  const index = stories.findIndex((_, i) => String(i) === id);
  const progress = `<div class="sprouts" aria-hidden="true">${stories.map((_, i) => (completed.has(i) ? svg("Sprout") : svg("CircleDashed"))).join("")}</div><b>${completed.size} de 7 histórias concluídas</b>`;
  if (index < 0)
    return (
      title("Nanocrédito") +
      `<div class="nano">
 <section class="garden"><small>Jardim do cuidado</small><h2>O que você precisa hoje?</h2>
 <p>Escolha uma história e veja se a devolução cabe no bolso.</p>${progress}</section>
 <p>A cada lição, brota uma muda. Não é preciso pedir dinheiro.</p>
 <div class="stories">${stories.map(([name, icon, v], i) => `<a href="#nano/${i}"><span>${svg(icon)}</span><div>${name}<small>${completed.has(i) ? "Concluída · " : ""}Exemplo de ${fmt(v * 100)}</small></div>${svg(completed.has(i) ? "Check" : "ChevronRight")}</a>`).join("")}</div>
 <section><h2>Um cuida do outro</h2><p>Gálatas 6:2 nos convida a levar as cargas uns dos outros. Nossa proposta é ajudar sem explorar a necessidade de ninguém.</p><p>Num fundo comunitário, o que volta pode ajudar outra pessoa. Quem passa por dificuldade merece acolhimento e privacidade.</p><small>Exercício fictício. Nenhuma escolha altera seu limite ou é enviada à igreja. As mudas duram até recarregar a página.</small></section></div>`
    );
  const [name, icon, v, story, lesson, a, b, help] = stories[index];
  return (
    title(name, "nano") +
    `<div class="nano" data-story="${index}">
 <section class="garden"><small>História ${index + 1} de 7 · Simulação</small><h2>${svg(icon)} ${fmt(v * 100)}</h2><p>${story}</p>
 <button type="button" id="listen" hidden>${svg("Volume2")} Ouvir história</button></section>
 <section><h2>1. Qual escolha traz mais cuidado?</h2>
 ${[a, b].map((s, i) => `<button class="choice" data-answer="${i}">${s}</button>`).join("")}
 <p id="lesson" role="status"></p></section>
 <section id="budget" hidden><h2>2. Quanto realmente falta?</h2>
 <p>Use valores inventados. Preserve primeiro alimentação, moradia, remédios e outras contas.</p>
 <label>Quanto já tem para esse gasto, em reais?<input id="own" inputmode="decimal" value="0"></label>
 <label>Quanto sobrará em 30 dias, depois das contas, em reais?<input id="free" inputmode="decimal" value="${v - 2}"></label>
 <div id="result" aria-live="polite"></div>
 <h2>3. Há outro caminho?</h2><p>${help}</p>
 <button class="primary" id="finishLesson">Concluir aprendizado</button></section>
 <section id="bloom" tabindex="-1" hidden><h2>${svg("Sprout")} Uma semente de cuidado</h2><p>Você comparou o custo e pensou em outra saída. Nenhuma dívida foi criada.</p><h2>Como o cuidado circula?</h2><p>Imagine R$ 100 no fundo da comunidade. Se o fundo emprestar ${fmt(v * 100)} para esta história, ficam ${fmt((100 - v) * 100)} para outras necessidades.</p><p>Com a devolução integral sem juros, o fundo volta a R$ 100. Se a pessoa precisar de mais tempo, a comunidade pode combinar um novo prazo em particular, sem expor ninguém.</p><a class="primary" href="#nano">Ver meu jardim</a></section></div>`
  );
}
export function bindNano(root, fmt) {
  const q = (s) => root.querySelector(s);
  const i = Number(root.dataset.story),
    [, , v, story, lesson, , , help] = stories[i];
  const audio = q("#listen");
  if (window.speechSynthesis && window.SpeechSynthesisUtterance) {
    audio.hidden = false;
    audio.onclick = () => {
      if (speechSynthesis.speaking) {
        speechSynthesis.cancel();
        return;
      }
      const voice = new SpeechSynthesisUtterance(
        story +
          " O gasto é de " +
          v +
          " reais. " +
          (q("#budget").hidden
            ? "Escolha uma das duas opções."
            : lesson + " " + q("#result").innerText + " " + help),
      );
      voice.lang = "pt-BR";
      voice.rate = 0.88;
      audio.textContent = "Parar leitura";
      voice.onend = voice.onerror = () =>
        (audio.textContent = "Ouvir história");
      speechSynthesis.speak(voice);
    };
  }
  const result = q("#result"),
    finish = q("#finishLesson");
  function update() {
    const fields = [q("#own"), q("#free")].map((el) => el.value.trim());
    finish.disabled = true;
    if (fields.some((x) => !/^\d{1,6}([.,]\d{1,2})?$/.test(x))) {
      result.textContent =
        "Digite um valor em reais nos dois campos. Use 0 se não houver sobra.";
      return;
    }
    const { gap, rest, fee } = plan(v * 100, ...fields.map(cents));
    finish.disabled = false;
    result.innerHTML = gap
      ? `<h2>Faltam ${fmt(gap)}</h2>
  <p>Exemplo solidário com juros de 0% e sem tarifas. Em 30 dias, devolveria <b>${fmt(gap)}</b> de uma vez.</p>
  <p class="notice">${rest < 0 ? "Não cabe no orçamento. Faltariam " + fmt(-rest) + ". Procure uma alternativa sem dívida." : rest === 0 ? "A devolução usaria toda a sobra. Não haveria margem para imprevistos." : "Depois de devolver, sobrariam " + fmt(rest) + ". Pense nos imprevistos antes de decidir."}</p>
  <h2>Juro zero pode ter custo?</h2><p>Se outra proposta cobrasse uma tarifa de R$ 3, o total seria ${fmt(gap + fee)}. Isso equivale a ${((100 * fee) / gap).toLocaleString("pt-BR", { maximumFractionDigits: 1 })}% a mais em 30 dias. Compare o total e o Custo Efetivo Total (CET).</p>`
      : "<p>O valor já cobre o gasto. Não precisa pedir emprestado.</p>";
  }
  for (const el of root.querySelectorAll("[data-answer]"))
    el.onclick = () => {
      const ok = Number(el.dataset.answer) === i % 2;
      for (const option of root.querySelectorAll("[data-answer]"))
        option.setAttribute("aria-pressed", String(option === el));
      q("#lesson").textContent =
        (ok ? "Boa escolha! " : "Pense mais um pouco. ") + lesson;
      q("#budget").hidden = !ok;
      q("#bloom").hidden = true;
      if (ok) update();
    };
  q("#own").oninput = q("#free").oninput = update;
  finish.onclick = () => {
    completed.add(i);
    q("#budget").hidden = true;
    q("#bloom").hidden = false;
    q("#bloom").focus();
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches)
      navigator.vibrate?.(35);
  };
}
