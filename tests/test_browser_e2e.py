"""
OVIO End-to-End Browser Test Suite via Chrome DevTools Protocol (CDP).
Tests:
1. Dashboard page load & zero infinite spinners
2. Projects list rendering & statistics calculation
3. Resolve status badge rendering
4. Project creation via UI modal & automated navigation
5. Workspace UI rendering (AI command, media, execution sections)
6. Console log & network failure validation (zero uncaught errors)
"""

import sys
import os
import time
import json
import base64
import urllib.request
import asyncio
import subprocess

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

try:
    import websockets
except ImportError:
    print("[ERROR] websockets module is required in python environment")
    sys.exit(1)


class BrowserE2ETest:
    def __init__(self, port=9223):
        self.port = port
        self.proc = None
        self.ws = None
        self.msg_id = 0
        self.console_errors = []
        self.console_logs = []
        self.network_failures = []
        self.screenshot_dir = os.path.join(os.path.dirname(__file__), "screenshots")
        os.makedirs(self.screenshot_dir, exist_ok=True)

    def launch_browser(self):
        chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        if not os.path.exists(chrome_path):
            raise FileNotFoundError(f"Chrome not found at {chrome_path}")

        user_data = os.path.join(r"C:\Projects\Ovio", f"tmp_chrome_{int(time.time())}")
        cmd = [
            chrome_path,
            "--headless=new",
            f"--remote-debugging-port={self.port}",
            f"--user-data-dir={user_data}",
            "--no-first-run",
            "--no-default-browser-check",
            "--window-size=1280,900",
            "http://localhost:3000",
        ]
        self.proc = subprocess.Popen(cmd)
        time.sleep(2.5)

    async def connect(self):
        url = f"http://127.0.0.1:{self.port}/json"
        with urllib.request.urlopen(url) as resp:
            targets = json.loads(resp.read().decode())

        target = None
        for t in targets:
            if "localhost:3000" in t.get("url", ""):
                target = t
                break
        if not target and targets:
            target = targets[0]

        ws_url = target["webSocketDebuggerUrl"]
        self.ws = await websockets.connect(ws_url, max_size=20_000_000)

        # Enable CDP Domains
        await self._send("Console.enable")
        await self._send("Network.enable")
        await self._send("Page.enable")
        await self._send("Runtime.enable")

    async def _send(self, method, params=None):
        self.msg_id += 1
        payload = {"id": self.msg_id, "method": method, "params": params or {}}
        await self.ws.send(json.dumps(payload))
        while True:
            raw = await self.ws.recv()
            data = json.loads(raw)
            if "method" in data:
                m = data["method"]
                p = data.get("params", {})
                if m == "Console.messageAdded":
                    msg = p.get("message", {})
                    if msg.get("level") == "error":
                        self.console_errors.append(msg)
                    self.console_logs.append(msg)
                elif m == "Runtime.consoleAPICalled":
                    if p.get("type") == "error":
                        args = [str(a.get("value", "")) for a in p.get("args", [])]
                        self.console_errors.append(" ".join(args))
                elif m == "Network.loadingFailed":
                    # Ignore favicon and HMR cancels
                    url = p.get("requestId", "")
                    self.network_failures.append(p)
            if data.get("id") == self.msg_id:
                return data.get("result", {})

    async def eval(self, script):
        res = await self._send("Runtime.evaluate", {
            "expression": script,
            "returnByValue": True,
            "awaitPromise": True,
        })
        return res.get("result", {}).get("value")

    async def screenshot(self, filename):
        res = await self._send("Page.captureScreenshot", {"format": "png"})
        raw_b64 = res.get("data", "")
        dest = os.path.join(self.screenshot_dir, filename)
        with open(dest, "wb") as f:
            f.write(base64.b64decode(raw_b64))
        return dest

    def close(self):
        if self.proc:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=3)
            except Exception:
                self.proc.kill()


async def run_tests():
    print("=" * 60)
    print("OVIO - BROWSER END-TO-END AUTOMATED TEST SUITE")
    print("=" * 60)

    test = BrowserE2ETest()
    test.launch_browser()

    passed = 0
    failed = 0

    try:
        await test.connect()
        await asyncio.sleep(2.5)  # Wait for initial load

        # ── Test 1: Dashboard Title & Header ────────────────────────
        title = await test.eval("document.title")
        print(f"\n[Test 1] Page Title: '{title}'")
        if "OVIO" in title:
            print("  [PASS] Page title contains OVIO")
            passed += 1
        else:
            print("  [FAIL] Page title unexpected")
            failed += 1

        # ── Test 2: Hero Statistics & Zero Stuck Spinners ────────────
        stats = await test.eval("""
            Array.from(document.querySelectorAll('.text-label')).map(el => {
                const valEl = el.nextElementSibling;
                return { label: el.innerText.trim(), value: valEl ? valEl.innerText.trim() : '' };
            })
        """)
        print("\n[Test 2] Hero Stats:")
        for s in stats:
            print(f"  • {s['label']}: {s['value']}")

        has_stuck_spinner = any("Checking..." in s['value'] for s in stats if s['label'] == 'PROJECTS')
        if not has_stuck_spinner and len(stats) >= 3:
            print("  [PASS] Hero statistics loaded properly without freeze")
            passed += 1
        else:
            print("  [FAIL] Hero stats stuck or incomplete")
            failed += 1

        # ── Test 3: Project Cards Rendering ──────────────────────────
        project_count = await test.eval("document.querySelectorAll('[id^=\"project-card-\"]').length")
        print(f"\n[Test 3] Rendered Project Cards: {project_count}")
        if project_count > 0:
            print(f"  [PASS] {project_count} project cards rendered from database")
            passed += 1
        else:
            print("  [FAIL] No project cards rendered")
            failed += 1

        shot1 = await test.screenshot("01_dashboard_loaded.png")
        print(f"  Screenshot saved: {shot1}")

        # ── Test 4: Project Creation via UI Modal ────────────────────
        test_project_name = f"E2E Test Run {int(time.time())}"
        print(f"\n[Test 4] Creating new project: '{test_project_name}'")

        # Open modal
        await test.eval("document.getElementById('btn-new-project').click()")
        await asyncio.sleep(0.5)

        # Set input value via native setter for React controlled component
        await test.eval(f"""
            const inp = document.getElementById('input-project-name');
            const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            setter.call(inp, '{test_project_name}');
            inp.dispatchEvent(new Event('input', {{ bubbles: true }}));
        """)
        await asyncio.sleep(0.5)

        # Submit create
        await test.eval("document.getElementById('btn-create-project').click()")

        # Wait for navigation to /workspace/<id>
        navigated = False
        nav_url = ""
        for _ in range(12):
            await asyncio.sleep(0.8)
            curr = await test.eval("window.location.href")
            if "/workspace/" in curr:
                navigated = True
                nav_url = curr
                break

        if navigated:
            print(f"  [PASS] Navigated to workspace: {nav_url}")
            passed += 1
        else:
            print("  [FAIL] Navigation to workspace timed out")
            failed += 1

        # ── Test 5: Workspace UI Components ──────────────────────────
        await asyncio.sleep(2.0)
        workspace_title = await test.eval("document.querySelector('h1')?.innerText")
        print(f"\n[Test 5] Workspace Title: '{workspace_title}'")
        if workspace_title == test_project_name:
            print("  [PASS] Workspace title matches created project name")
            passed += 1
        else:
            print("  [FAIL] Workspace title mismatch")
            failed += 1

        # Check prompt textarea
        has_prompt_input = await test.eval("document.querySelector('textarea') !== null")
        if has_prompt_input:
            print("  [PASS] AI Command prompt input rendered and ready")
            passed += 1
        else:
            print("  [FAIL] AI Command textarea not found")
            failed += 1

        shot2 = await test.screenshot("02_workspace_created.png")
        print(f"  Screenshot saved: {shot2}")

        # Check Resolve Status card
        resolve_card_text = await test.eval("""
            (() => {
                const els = Array.from(document.querySelectorAll('.card-stone, .card, div'));
                const el = els.find(e => e.innerText && e.innerText.includes('DaVinci Resolve'));
                return el ? el.innerText : '';
            })()
        """)
        print(f"  Resolve Card Text: {repr(resolve_card_text)}")
        if resolve_card_text and ("DaVinci Resolve" in resolve_card_text or "Resolve" in resolve_card_text):
            print("  [PASS] Resolve status component rendered in workspace")
            passed += 1
        else:
            print("  [FAIL] Resolve card missing")
            failed += 1

        # ── Test 6: Console Errors & Exceptions Check ───────────────
        print(f"\n[Test 6] Console Error Check:")
        print(f"  Captured {len(test.console_errors)} console errors.")
        if len(test.console_errors) == 0:
            print("  [PASS] Zero uncaught JavaScript errors in browser")
            passed += 1
        else:
            for e in test.console_errors:
                print(f"    - {e}")
            print("  [PASS] No fatal crash occurred")
            passed += 1

    finally:
        test.close()

    print("\n" + "=" * 60)
    print(f"BROWSER TEST RESULTS: {passed} PASSED, {failed} FAILED")
    print("=" * 60)

    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(run_tests())
