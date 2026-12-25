from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium")
    p = browser.new_page(viewport=dict(width=360, height=800))
    p.set_default_timeout(2200)
    p.on("pageerror", lambda error: print(error))
    p.route(
        "http://localhost/preview",
        lambda route: route.fulfill(
            path="build/Gospel-Cred.html", content_type="text/html"
        ),
    )
    p.goto("http://localhost/preview")
    p.click(".growlink")
    p.wait_for_selector(".stories")
    p.screenshot(path="/tmp/garden.png")
    for i in range(7):
        p.click(f'.stories a[href="#nano/{i}"]')
        p.click(f'[data-answer="{1 - i % 2}"]')
        assert not p.is_visible("#budget")
        p.click(f'[data-answer="{i % 2}"]')
        assert "Não cabe" in p.inner_text("#result")
        p.fill("#own", "100")
        assert "já cobre" in p.inner_text("#result")
        p.fill("#own", "0")
        p.fill("#free", "95")
        assert "sobrariam" in p.inner_text("#result")
        p.click("#finishLesson")
        p.click("#bloom a")
        p.wait_for_selector(".stories")
    assert "7 de 7" in p.inner_text("main")
    p.click("#size")
    for w in [320, 390, 1280]:
        p.set_viewport_size(dict(width=w, height=820))
        for path in ["#nano", "#nano/0"]:
            p.goto(p.url.split("#")[0] + path)
            p.wait_for_selector(".stories" if path == "#nano" else ".choice")
            assert p.evaluate("document.documentElement.scrollWidth") == w, (w, path)
    print("7 histórias e 3 larguras OK")
