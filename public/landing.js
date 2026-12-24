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
