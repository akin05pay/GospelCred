const $ = (s) => document.querySelector(s);
function resize() {
  const large = localStorage.getItem("gc:size") === "1";
  document.documentElement.classList.toggle("large", large);
  $("#resize").textContent = large ? "A−" : "A+";
}
resize();
$("#resize").onclick = () => {
  localStorage.setItem(
    "gc:size",
    localStorage.getItem("gc:size") === "1" ? "0" : "1",
  );
  resize();
};
if ($("#copy"))
  $("#copy").onclick = async () => {
    $("#invite").select();
    try {
      await navigator.clipboard.writeText($("#invite").value);
      $("#copy").textContent = "Link copiado";
    } catch {
      $("#copy").textContent = "Use a opção Copiar";
    }
  };
if (
  $(".pass") &&
  window.PublicKeyCredential?.parseRequestOptionsFromJSON &&
  PublicKeyCredential.parseCreationOptionsFromJSON
) {
  const button = $(".pass"),
    mode = button.dataset.mode;
  button.hidden = false;
  async function send(step, data) {
    const res = await fetch("/chave/" + mode + "/" + step, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF": $("meta[name=csrf]").content,
      },
      body: JSON.stringify(data),
    });
    if (!res.ok) throw Error();
    return res.json();
  }
  button.onclick = async () => {
    try {
      const opt = await send("inicio", { password: $("#password")?.value });
      const cred =
        mode === "criar"
          ? await navigator.credentials.create({
              publicKey: PublicKeyCredential.parseCreationOptionsFromJSON(opt),
            })
          : await navigator.credentials.get({
              publicKey: PublicKeyCredential.parseRequestOptionsFromJSON(opt),
            });
      await send("fim", cred.toJSON());
      location.replace("/");
    } catch {
      $("#alert").textContent =
        "Não foi possível usar a chave. Confira a senha ou tente novamente em aparelho compatível.";
    }
  };
}
window.addEventListener("pageshow", (e) => {
  if (e.persisted) location.reload();
});
