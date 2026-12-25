"""Teste de ponta a ponta em memória. Nenhuma requisição sai para os fornecedores."""

import os
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from test_integrated import URL, Contracts

test = Contracts()
test.setUp()
test.c = test.app.test_client()


def handle(route):
    req = route.request
    if not req.url.startswith(URL + "/"):
        return route.abort()
    path = urlsplit(req.url)
    r = test.c.open(
        path.path + "?" + path.query,
        method=req.method,
        base_url=URL,
        data=req.post_data,
        headers={"Origin": URL, "Content-Type": "application/json"},
    )
    route.fulfill(
        status=r.status_code,
        body=r.data,
        headers={
            "content-type": r.content_type,
            "content-security-policy": r.headers["Content-Security-Policy"],
        },
    )


with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium")
    )
    page = browser.new_page(viewport={"width": 320, "height": 850})
    page.set_default_timeout(3000)
    page.route("**/*", handle)
    page.goto(URL + "/entrar")
    for op in ("signup", "login"):
        for k, v in test.creds.items():
            page.fill("[name=" + k + "]", v)
        page.click("button[value=" + op + "]")
        if op == "signup":
            page.get_by_text("Se aplicável", exact=False).wait_for()
    page.fill("[name=name]", "Teste")
    page.check("[name=terms]")
    page.click("#profile button")
    page.wait_for_selector("#profile", state="hidden")
    page.fill("[name=phone]", "11900000000")
    page.click("[value=send]")
    page.wait_for_selector("#resend:disabled")
    page.fill("#phone [name=code]", "123456")
    page.click("[value=verify]")
    page.get_by_text("Telefone confirmado").wait_for()
    for w in (320, 390, 1280):
        page.set_viewport_size(dict(width=w, height=820))
        assert page.evaluate("document.documentElement.scrollWidth") == w
    page.click("#exit")
    page.wait_for_selector("#credentials")
    browser.close()
test.doCleanups()
print("OK")
