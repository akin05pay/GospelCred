if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    import secrets

    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/chromium")
        p = b.new_page(viewport=dict(width=390, height=844))
        p.set_default_timeout(4000)
        p.on("pageerror", lambda e: print(e))
        p.on("console", lambda m: print(m.text[:140]) if m.type == "error" else None)
        cdp = p.context.new_cdp_session(p)
        cdp.send("WebAuthn.enable")
        cdp.send(
            "WebAuthn.addVirtualAuthenticator",
            {
                "options": {
                    "protocol": "ctap2",
                    "transport": "internal",
                    "hasResidentKey": True,
                    "hasUserVerification": True,
                    "isUserVerified": True,
                    "automaticPresenceSimulation": True,
                }
            },
        )
        base = "http://localhost:5180"
        p.goto(base + "/cadastro")
        test_password = secrets.token_hex(16)
        for k, v in dict(
            email=secrets.token_hex(6) + "@example.invalid",
            password=test_password,
            phone="11912345678",
            name="Rute Silva",
        ).items():
            p.fill("[name=" + k + "]", v)
        p.check("[name=accept]")
        p.click(".primary")
        p.click("a.primary")
        p.screenshot(path="/tmp/portal.png")
        p.click('a[href="/conta"]')
        p.get_by_text("A paz do Senhor, Rute!").wait_for()
        p.click('a[href="#receber"]')
        p.fill("[name=value]", "123,45")
        p.click("form button")
        p.click("[data-action=confirm]")
        p.get_by_text("Comprovante de teste").wait_for()
        p.reload()
        assert "123,45" in p.inner_text("main")
        p.goto(base + "/perfil")
        p.fill("#password", test_password)
        p.click(".pass")
        p.wait_for_url(base + "/")
        p.click('button:text("Sair")')
        p.click(".pass")
        p.get_by_text("A paz do Senhor, Rute!").wait_for()
        print("passkey OK")
        p.goto(base + "/financeiro")
        assert "123,45" not in p.inner_text("main")
        p.get_by_text("Iniciar verificação").click()
        p.get_by_text("pendente", exact=True).wait_for()
        for w in [320, 390, 1280]:
            p.set_viewport_size(dict(width=w, height=850))
            for path in [
                "/",
                "/perfil",
                "/mensagens",
                "/planos",
                "/conta",
                "/financeiro",
                "/transparencia",
            ]:
                p.goto(base + path)
                assert p.evaluate("document.documentElement.scrollWidth") == w, (
                    w,
                    path,
                )
        print("mobile OK")
