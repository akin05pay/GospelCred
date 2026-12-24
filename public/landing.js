const steps = [
  ['Cadastro recebido','Seu interesse foi registrado neste exemplo. Acompanhe a formação do lote.'],
  ['Lote confirmado','Neste cenário, a meta foi atingida e as condições de produção foram confirmadas.'],
  ['Em produção','O emissor aprovou a emissão neste exemplo e o fornecedor iniciou a produção.'],
  ['A caminho','O fornecedor confirmou o envio do cartão fictício.'],
  ['Cartão entregue','Fim da demonstração. Nenhum pedido real foi criado.']
]
let index = 0
document.getElementById('advance').onclick = event => {
  index = (index + 1) % steps.length
  document.querySelector('#count').textContent = 'ETAPA ' + (index + 1) + ' DE ' + steps.length
  document.querySelector('progress').value = index + 1
  document.querySelector('#label').textContent = steps[index][0]
  document.querySelector('#detail').textContent = steps[index][1]
  event.currentTarget.textContent = index === steps.length - 1 ? 'Reiniciar demonstração' : 'Próxima etapa →'
}
