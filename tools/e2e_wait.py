"""Waiting for a condition in a DesMou page from the browser checks (D130).

DesMou's pages have a strict Content-Security-Policy (`script-src 'self'`, no 'unsafe-eval').
Playwright 1.51 (the version the CI installs) evaluates a `wait_for_function` predicate
with `eval` inside the page: the first check runs inside the DevTools call, where Chrome
allows it, but every later check runs from `requestAnimationFrame`, where the page's CSP
refuses it ("Refused to evaluate a string as JavaScript because 'unsafe-eval' …"). A
condition that was not already true at the first check therefore failed in CI and passed
with the newer local Playwright. `wait_js` asks the page again from Python instead: each
check is its own `page.evaluate` (a DevTools call, no eval by the page), on every version.
"""
import time

POLL_MS = 50


def wait_js(page, expression, arg=None, timeout=30000, debug=None):
    """Return the first truthy value of `expression` (a JS function, as for page.evaluate)
    evaluated in `page` with `arg`; TimeoutError after `timeout` milliseconds, with the value
    of the `debug` expression (what the page showed then) when one is given."""
    deadline = time.monotonic() + timeout / 1000
    while True:
        value = page.evaluate(expression, arg)
        if value:
            return value
        if time.monotonic() >= deadline:
            seen = ''
            if debug:
                try:
                    seen = ' · the page: %r' % (page.evaluate(debug),)
                except Exception as error:  # the page itself may be what failed
                    seen = ' · the page could not be read: %s' % error
            raise TimeoutError('condition not met within %d ms: %s%s' % (timeout, expression[:200], seen))
        page.wait_for_timeout(POLL_MS)
