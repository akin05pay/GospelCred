const button = document.querySelector('header button')
function resize(large) {
  document.documentElement.classList.toggle('grande', large)
  button.setAttribute('aria-pressed', String(large))
  button.querySelector('b').textContent = large ? 'A−' : 'A+'
  button.querySelector('span').textContent = large ? 'Letra normal' : 'Aumentar letra'
}
button.hidden = false
button.onclick = () => {
  const large = button.getAttribute('aria-pressed') !== 'true'
  resize(large)
  try { localStorage.setItem('letraGrande', String(large)) } catch {}
}
try { resize(localStorage.getItem('letraGrande') === 'true') } catch {}

const form = document.querySelector('#lista form')
const statusText = document.querySelector('#status')
const phone = document.querySelector('#whatsapp')
const submit = form.querySelector('button')
async function request(options = {}) {
  const response = await fetch('/api/interesse', {...options, signal: AbortSignal.timeout(15000)})
  if (!response.ok || (await response.json()).ok !== true) throw new Error()
}
request().then(() => {
  form.hidden = false
  statusText.textContent = ''
}).catch(() => {
  statusText.textContent = 'A lista está indisponível no momento. Por favor, volte mais tarde.'
})
phone.oninput = () => phone.setCustomValidity('')
form.onsubmit = async event => {
  event.preventDefault()
  const number = phone.value.replace(/[ ()-]/g, '')
  if (!/^(?:\+?55)?[1-9]{2}9\d{8}$/.test(number)) {
    phone.setCustomValidity('Digite o DDD e os 9 números do celular. Exemplo: (11) 91234-5678.')
    phone.reportValidity()
    return
  }
  submit.disabled = true
  statusText.textContent = 'Salvando seu contato…'
  try {
    await request({
      method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({email:form.elements.email.value, whatsapp:number,
        consent:form.elements.consent.checked, website:form.elements.website.value})
    })
    form.reset()
    form.hidden = true
    statusText.textContent = 'Pronto! Você está na lista de interesse do Gospel Cred.'
  } catch {
    statusText.textContent = 'Não conseguimos confirmar sua inscrição. Confira os dados e tente novamente.'
  } finally {
    submit.disabled = false
    statusText.focus()
  }
}
