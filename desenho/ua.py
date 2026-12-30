import tempfile
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    c=p.chromium.launch_persistent_context(tempfile.mkdtemp(),channel='chrome',headless=True); g=c.pages[0]
    print(g.evaluate('navigator.userAgent')); print(type(c._impl_obj), c._loop, hasattr(c._impl_obj,'new_cdp_session'))
    g.goto('data:text/html,<a target=_blank href="about:blank">x</a>'); g.click('a'); g.wait_for_timeout(300); print(len(c.pages)); c.close()
