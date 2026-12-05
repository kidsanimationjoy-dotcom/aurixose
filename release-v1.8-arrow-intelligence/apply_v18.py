from pathlib import Path
import base64
import gzip

ROOT = Path("source/AURIXOSE")
OVERLAY = Path("release-v1.8-arrow-intelligence")

def unpack(name: str, target: str) -> None:
    encoded = (OVERLAY / name).read_text(encoding="ascii").strip()
    data = gzip.decompress(base64.b64decode(encoded, validate=True))
    (ROOT / target).write_bytes(data)

def replace_once(path: str, old: str, new: str) -> None:
    p = ROOT / path
    source = p.read_text(encoding="utf-8")
    if old not in source:
        raise SystemExit(f"Missing v1.8 patch anchor in {path}: {old[:90]!r}")
    p.write_text(source.replace(old, new, 1), encoding="utf-8")

unpack("agent_brain.py.gz.b64", "aurixose/agent_brain.py")
unpack("test_agent_brain.py.gz.b64", "tests/test_agent_brain_v18.py")
unpack("test_automation_v18.py.gz.b64", "tests/test_automation_v18.py")

replace_once(
    "aurixose/automation.py",
    "SURVEY_TERMS = (",
    "MAX_BROWSER_TABS = 30\n\ndef limit_site_tabs(sites):\n    \"\"\"Keep bulk browser launches bounded to the supported 30-tab workspace.\"\"\"\n    return list(sites)[:MAX_BROWSER_TABS]\n\nSURVEY_TERMS = (",
)
replace_once(
    "aurixose/automation.py",
    'self.start(); self._commands.put(("open", list(sites)[:30]))',
    'self.start(); self._commands.put(("open", limit_site_tabs(sites)))',
)
automation = ROOT / "aurixose/automation.py"
source = automation.read_text(encoding="utf-8")
old_open = '''                if action == "open":
                    sites = payload
                    for idx, (name, url) in enumerate(sites, start=1):
                        safe_url = validate_browser_url(url)
                        page = self._context.new_page()
                        try:
                            page.goto(safe_url, wait_until="domcontentloaded", timeout=18000)
                        except Exception as nav_error:
                            self._status(f"{name}: could not finish loading ({str(nav_error)[:100]})")
                            continue
                        try: page.evaluate(CURSOR_INIT_SCRIPT)
                        except Exception: pass
                        self._status(f"Opened {idx}/{len(sites)}: {name}")
                    self._status(f"Opened {len(sites)} website tabs. Sign in to panels in this separate Edge profile, then scan.")
'''
new_open = '''                if action == "open":
                    # Create the complete tab set first, so every requested site gets a tab.
                    sites = payload[:MAX_BROWSER_TABS]
                    opened = []
                    for name, url in sites:
                        safe_url = validate_browser_url(url)
                        opened.append((name, safe_url, self._context.new_page()))
                    self._status(f"Created {len(opened)}/{MAX_BROWSER_TABS} browser tabs. Loading sites...")
                    for idx, (name, safe_url, page) in enumerate(opened, start=1):
                        try:
                            page.goto(safe_url, wait_until="commit", timeout=9000)
                        except Exception as nav_error:
                            self._status(f"{name}: tab opened; navigation may still be pending ({str(nav_error)[:90]})")
                        try: page.evaluate(CURSOR_INIT_SCRIPT)
                        except Exception: pass
                        if idx % 5 == 0 or idx == len(opened):
                            self._status(f"Prepared {idx}/{len(opened)} website tabs")
                    self._status(f"Prepared {len(opened)} website tabs. Sign in yourself in the dedicated Edge profile, then scan.")
'''
if old_open not in source:
    raise SystemExit("Missing v1.8 browser tab-open block.")
source = source.replace(old_open, new_open, 1)
start = source.index("    def _analyze_current_page(self, profile: dict[str,str]):")
end = source.index("    def _agent_apply_profile(", start)
new_analysis = r'''    def _analyze_current_page(self, profile: dict[str,str]):
        page = self._current_page()
        if page is None:
            self._status("Open a page in the dedicated Edge window first."); return
        try:
            body = page.locator("body").inner_text(timeout=2500).casefold()
            if any(t in body for t in ("captcha", "recaptcha", "hcaptcha", "verify you are human")):
                self._status("AI Arrow stopped at a verification challenge; handle it yourself."); return
            rows = page.evaluate(r"""() => {
              const visible = el => {const r=el.getBoundingClientRect(),s=getComputedStyle(el);
                return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'&&!el.disabled;};
              const fields = Array.from(document.querySelectorAll('input,select,textarea')).filter(visible).slice(0,120);
              return fields.map((el,i) => {
                const group = el.closest('fieldset,[data-question],.question,.survey-question,[role=group]');
                const labels = Array.from(el.labels||[]).map(x=>(x.innerText||'').trim()).filter(Boolean).join(' ');
                const prompt = [group?.querySelector('legend')?.innerText||'',labels,el.getAttribute('aria-label')||'',
                  el.getAttribute('placeholder')||'',el.name||'',el.id||''].filter(Boolean).join(' ').replace(/\s+/g,' ').trim();
                const context = (group?.innerText || el.parentElement?.innerText || '').replace(/\s+/g,' ').trim().slice(0,900);
                const options = el.tagName==='SELECT' ? Array.from(el.options).map(o=>(o.text||'').trim()).filter(Boolean).slice(0,15) : [];
                return {number:i+1,label:prompt||('Field '+(i+1)),context,type:(el.type||el.tagName).toLowerCase(),required:!!el.required,options};
              });
            }""")
            decisions = self._agent_brain.decide_many([
                {"question": row["label"], "context": row.get("context", ""), "options": row.get("options", [])}
                for row in rows
            ], profile)
            for row, decision in zip(rows, decisions):
                row["agent_category"] = decision.category
                row["agent_value"] = decision.proposed_value or ""
                row["agent_explanation"] = decision.explanation
                row["agent_confidence"] = decision.confidence
                row["agent_source"] = decision.source
            self.questions_callback(rows)
            matches = sum(1 for decision in decisions if decision.category == "factual_profile")
            self._status(f"Arrow analysed {len(rows)} visible fields in one page pass and found {matches} factual profile match(es).")
        except Exception as exc:
            self._status(f"AI Arrow analysis failed: {str(exc)[:150]}")

'''
source = source[:start] + new_analysis + source[end:]
automation.write_text(source, encoding="utf-8")

replace_once("aurixose/main.py", 'APP_VERSION = "1.7.0"', 'APP_VERSION = "1.8.0"')
replace_once(
    "aurixose/main.py",
    '''                if agent: box.insert("end", f"   Arrow: {agent}{proposal}{explanation}\\n")''',
    '''                source = row.get("agent_source", "")
                confidence = row.get("agent_confidence", 0.0)
                ai_meta = (f" | source: {source} | confidence: {confidence:.0%}" if source else "")
                if agent: box.insert("end", f"   Arrow: {agent}{proposal}{explanation}{ai_meta}\\n")''',
)
replace_once(
    "aurixose/main.py",
    '''        self.button(actions, "AI Arrow: analyse page", self.analyze_with_arrow, PURPLE).pack(side="left", padx=4)
        self.button(actions, "AI Arrow: fill factual matches", self.apply_arrow_answers, GREEN).pack(side="left", padx=4)''',
    '''        self.button(actions, "AI Arrow: analyse page", self.analyze_with_arrow, PURPLE).pack(side="left", padx=4)
        self.button(actions, "Check local AI model", self.check_arrow_model, BLUE).pack(side="left", padx=4)
        self.button(actions, "AI Arrow: fill factual matches", self.apply_arrow_answers, GREEN).pack(side="left", padx=4)''',
)
anchor = "    def apply_arrow_answers(self):\n"
method = '''    def check_arrow_model(self):
        """Check optional local Ollama availability without blocking the desktop UI."""
        def worker():
            try:
                status = self.automation_engine._agent_brain.local_model_status()
            except Exception as exc:
                status = {"available": False, "reason": str(exc)[:180]}
            def show():
                if status.get("available") and status.get("installed"):
                    messagebox.showinfo("Arrow local AI", f"Local Ollama is ready.\\nModel: {status.get('model')}\\nInstalled models: {', '.join(status.get('models', []))}")
                elif status.get("available"):
                    messagebox.showwarning("Arrow local AI", f"Ollama is running, but {status.get('model')} is not installed.\\nInstalled models: {', '.join(status.get('models', [])) or 'None'}\\n\\nInstall it with: ollama pull {status.get('model')}")
                else:
                    messagebox.showwarning("Arrow local AI", status.get("reason", "Local Ollama is unavailable.") + "\\n\\nArrow will continue using its built-in factual classifier.")
            try: self.after(0, show)
            except Exception: pass
        threading.Thread(target=worker, name="AURIXOSE-Ollama-check", daemon=True).start()

'''
replace_once("aurixose/main.py", anchor, method + anchor)

readme = """# AURIXOSE v1.8.0 — Windows desktop + Arrow context engine

The original AURIXOSE dashboard and navigation remain in place.

## Arrow intelligence
- Optional Ollama local model support (default: qwen2.5:3b; configure AURIXOSE_OLLAMA_MODEL to use a larger locally installed model).
- A page's visible questions are analysed together in one local AI request, including nearby group wording and choice labels.
- The model sees profile field names only. The model never receives the saved profile values and cannot invent a key or answer.
- A proposed factual value must be retrieved from the profile saved locally by the user.
- Verification, consent, opinion, behaviour, free-text and unknown prompts remain with the user.
- The desktop UI reports which matches came from deterministic rules or the local model and shows a confidence indicator.

## Browser workspace
- The existing directory contains 30 survey platform entries.
- Bulk open creates up to 30 tabs first, then navigates each tab using a short commit timeout so one slow website does not prevent later tabs being created.
- All sign-ins and all survey actions remain visible in the dedicated Edge profile.

## Other retained desktop features
Dashboard, earnings, multi-currency rates and converter, saved sites, VPN expiry reminders, security centre, activity, reports, backup, restore and settings.

## Important boundaries
AURIXOSE does not fabricate respondent information, bypass age or country eligibility, solve CAPTCHAs, evade verification, or submit surveys automatically. The user must check provider rules, review all suggestions, and submit manually only when participation and assisted filling are permitted. Survey services may have different minimum-age and country requirements.

## Local AI setup
1. Install Ollama on the Windows computer.
2. Run: ollama pull qwen2.5:3b
3. Start Ollama and open AURIXOSE.
4. Select Check local AI model in Browser Automation.
5. For a larger model, install it with Ollama and set AURIXOSE_OLLAMA_MODEL to its exact local model tag.

No cloud API key is used. Ollama is restricted to a loopback address on the same computer.
"""
(OVERLAY / "README.md").write_text(readme, encoding="utf-8")
(ROOT / "README.md").write_text(readme, encoding="utf-8")
(ROOT / "VERSION.txt").write_text("1.8.0\n", encoding="utf-8")
