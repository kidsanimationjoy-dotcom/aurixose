from pathlib import Path
root=Path("source/AURIXOSE")
def rep(path,old,new):
 p=root/path; s=p.read_text(encoding="utf-8")
 if old not in s: raise SystemExit("Missing patch anchor: "+path+" :: "+old[:70])
 p.write_text(s.replace(old,new,1),encoding="utf-8")

(root/"aurixose/agent_brain.py").write_text(Path("release-v1.5-agent/aurixose/agent_brain.py").read_text(encoding="utf-8"),encoding="utf-8")
rep("aurixose/automation.py","from urllib.parse import urlparse\n","from urllib.parse import urlparse\n\nfrom .agent_brain import ArrowAgentBrain\n")
rep("aurixose/automation.py","        self._queue_pause = threading.Event()\n","        self._queue_pause = threading.Event()\n        self._agent_brain = ArrowAgentBrain()\n")
rep("aurixose/automation.py",'    def read_questions(self):\n        self.start(); self._commands.put(("read_questions", None))\n','    def read_questions(self):\n        self.start(); self._commands.put(("read_questions", None))\n\n    def analyze_current_page(self, profile: dict[str, str]):\n        self.start(); self._commands.put(("analyze_page", dict(profile)))\n\n    def apply_agent_profile(self, profile: dict[str, str]):\n        self.start(); self._commands.put(("agent_fill", dict(profile)))\n')
rep("aurixose/automation.py", '{"ensure", "open", "scan", "open_result", "fill", "read_questions", "run_queue"}','{"ensure", "open", "scan", "open_result", "fill", "read_questions", "run_queue", "analyze_page", "agent_fill"}')
rep("aurixose/automation.py",'                elif action == "read_questions":\n                    self._read_questions()\n                elif action == "run_queue":\n','                elif action == "read_questions":\n                    self._read_questions()\n                elif action == "analyze_page":\n                    self._analyze_current_page(payload)\n                elif action == "agent_fill":\n                    self._agent_apply_profile(payload)\n                elif action == "run_queue":\n')
methods=r'''
    def _current_page(self):
        pages=[p for p in self._context.pages if not p.is_closed()]
        return pages[-1] if pages else None

    def _analyze_current_page(self, profile: dict[str,str]):
        page=self._current_page()
        if page is None:
            self._status("Open a page in the dedicated Edge window first."); return
        try:
            body=page.locator("body").inner_text(timeout=2500).casefold()
            if any(t in body for t in ("captcha","recaptcha","hcaptcha","verify you are human")):
                self._status("AI Arrow stopped at a verification challenge; handle it yourself."); return
            rows=page.evaluate(r"""() => Array.from(document.querySelectorAll('input,select,textarea')).filter(el=>{const r=el.getBoundingClientRect(),s=getComputedStyle(el);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'&&!el.disabled;}).slice(0,120).map((el,i)=>{
              const g=el.closest('fieldset,[data-question],.question,.survey-question,[role=group]');
              const labels=Array.from(el.labels||[]).map(x=>x.innerText||'').join(' ');
              const prompt=[g?.querySelector('legend')?.innerText||'',g?.innerText||'',labels,el.getAttribute('aria-label')||'',el.placeholder||'',el.name||''].filter(Boolean).join(' ').replace(/\s+/g,' ').trim();
              return {number:i+1,label:prompt||('Field '+(i+1)),type:(el.type||el.tagName).toLowerCase(),required:!!el.required};
            })""")
            for row in rows:
                d=self._agent_brain.decide(row["label"],profile)
                row["agent_category"]=d.category; row["agent_value"]=d.proposed_value or ""; row["agent_explanation"]=d.explanation
            self.questions_callback(rows)
            n=sum(1 for r in rows if r["agent_category"]=="factual_profile")
            self._status(f"AI Arrow analysed {len(rows)} fields and found {n} factual profile match(es).")
        except Exception as exc:
            self._status(f"AI Arrow analysis failed: {str(exc)[:150]}")

    def _agent_apply_profile(self, profile: dict[str,str]):
        page=self._current_page()
        if page is None:
            self._status("Open a page in the dedicated Edge window first."); return
        try: body=page.locator("body").inner_text(timeout=2500).casefold()
        except Exception: body=""
        if any(t in body for t in ("captcha","recaptcha","hcaptcha","verify you are human")):
            self._status("AI Arrow stopped at a verification challenge; no fields were changed."); return
        self._fill_profile(profile,[],page=page)
        self._status("AI Arrow filled factual profile matches. Review every field; submission is manual.")

'''
rep("aurixose/automation.py","    def _read_questions(self):\n",methods+"    def _read_questions(self):\n")
rep("aurixose/automation.py","answer = profile_value_for_question(question, profile)","answer = self._agent_brain.decide(question, profile).proposed_value")
rep("aurixose/automation.py","value = profile_value_for_question(question, profile)","value = self._agent_brain.decide(question, profile).proposed_value")
p=root/"aurixose/automation.py"; s=p.read_text(encoding="utf-8")
a=s.index('        if host not in {h.lower() for h in auto_submit_domains}:',s.index('    def _fill_profile'))
b=s.index('    def _begin_survey_if_clear',a)
s=s[:a]+'        self._status("AI Arrow filled only factual profile matches. Submission is left to you after review and eligibility checks.")\n        return False\n\n'+s[b:]
old='''                self._begin_survey_if_clear(page)
                submitted = self._fill_profile(profile, auto_submit_domains, page=page)
                if submitted:
                    completed += 1
                    self._status(f"Queue {index}/{len(queue)}: submitted a permitted profile-only form; moving to next survey.")
                else:
                    self._status(f"Queue {index}/{len(queue)}: needs personal review or provider permission; moving to the next link.")
'''
new='''                self._status(f"Queue {index}/{len(queue)}: page opened for AI analysis. No survey is started or submitted automatically.")
                self._analyze_current_page(profile)
'''
if old not in s: raise SystemExit("Queue block missing")
s=s.replace(old,new,1)
s=s.replace('self._status(f"Queue finished: {completed} permitted submission(s); {len(queue)-completed} link(s) skipped for review or provider restrictions.")','self._status(f"Queue finished: opened {len(queue)} candidate page(s) for your review. AURIXOSE never submits surveys automatically.")')
p.write_text(s,encoding="utf-8")

rep("aurixose/main.py",'APP_VERSION = "1.4.0"','APP_VERSION = "1.6.0"')
rep("aurixose/main.py",'self.header("Browser Automation", "A dedicated Edge workspace with a visible cursor, multi-site discovery and truthful profile-assisted form filling.")','self.header("Browser Automation", "Your visible AI Arrow Agent analyses the current page and matches factual details you saved.")')
rep("aurixose/main.py",'self.label(intro, "AURIXOSE opens a separate Edge profile so your normal browser and mouse remain available. Sign in yourself; survey access and age rules differ by service and country.", 9, MUTED, wraplength=970).pack(anchor="w", padx=15, pady=(0, 10))','self.label(intro, "AURIXOSE opens a separate Edge profile. The purple Arrow Agent analyses visible form fields and can fill clear factual profile matches. Optional local Ollama support improves semantic matching without sending profile values off this computer. It will not invent answers, bypass verification, or submit surveys for you. Check age and country eligibility before participating.", 9, MUTED, wraplength=970).pack(anchor="w", padx=15, pady=(0, 10))')
rep("aurixose/main.py",'        self.button(actions, "Read questions", self.read_survey_questions, BLUE).pack(side="left", padx=4)\n        self.button(actions, "Fill known profile answers", self.fill_survey_profile, PURPLE).pack(side="left", padx=4)\n','        self.button(actions, "AI Arrow: analyse page", self.analyze_with_arrow, PURPLE).pack(side="left", padx=4)\n        self.button(actions, "AI Arrow: fill factual matches", self.apply_arrow_answers, GREEN).pack(side="left", padx=4)\n        self.button(actions, "Read questions", self.read_survey_questions, BLUE).pack(side="left", padx=4)\n')
rep("aurixose/main.py",'self.label(queue_actions, "Processes detected links one at a time; skips surveys needing your personal answers or provider review.", 8, MUTED, bg=PANEL).pack(side="left", padx=12)','self.label(queue_actions, "Opens candidate pages for AI analysis; you review answers and submit manually.", 8, MUTED, bg=PANEL).pack(side="left", padx=12)')
rep("aurixose/main.py",'self.label(policy, "Only facts you enter in your local profile are used. Unmatched questions are left blank; AURIXOSE does not invent opinions, solve CAPTCHAs or bypass eligibility checks.", 9, MUTED, wraplength=970).pack(anchor="w", padx=14, pady=(0, 8))','self.label(policy, "The Arrow Agent uses a safety-first local decision engine and optional loopback-only Ollama semantic classification. Only saved factual profile details can become proposed answers. Opinions, unknown prompts, free-text, consent and verification stay with you. Automatic survey submission is disabled: review the form and submit manually only if the provider permits your participation and assisted filling.", 9, MUTED, wraplength=970).pack(anchor="w", padx=14, pady=(0, 8))')
p=root/"aurixose/main.py"; s=p.read_text(encoding="utf-8")
old='''        self.label(controls, "Domain:", 9, MUTED, bg=PANEL).pack(side="left", padx=(12, 4))
        self.auto_submit_domain_var = tk.StringVar()
        tk.Entry(controls, textvariable=self.auto_submit_domain_var, bg="#080b20", fg="white", insertbackground="white", relief="flat", width=27).pack(side="left", ipady=6, padx=4)
        self.button(controls, "Enable permitted auto-submit", self.enable_auto_submit_domain, GREEN).pack(side="left", padx=4)
        self.button(controls, "Disable domain", self.disable_auto_submit_domain, RED).pack(side="left", padx=4)
        domains = ", ".join(self.auto_submit_domains) if self.auto_submit_domains else "None enabled"
        self.auto_submit_status_var = tk.StringVar(value="Auto-submit enabled only for: " + domains)
        self.label(policy, self.auto_submit_status_var, 8, MUTED, wraplength=970).pack(anchor="w", padx=14, pady=(0, 10))
'''
if old not in s: raise SystemExit("auto-submit controls missing")
s=s.replace(old,'        self.label(policy, "Submission mode: manual confirmation only", 9, GREEN, bold=True).pack(anchor="w", padx=14, pady=(0, 10))\n',1)
old='''                options = (" | Options: " + ", ".join(row.get("options", [])[:12])) if row.get("options") else ""
                box.insert("end", f"{row.get('number')}. [{row.get('type')}] {row.get('label')}{required}{options}\\n")
'''
new='''                options = (" | Options: " + ", ".join(row.get("options", [])[:12])) if row.get("options") else ""
                agent = row.get("agent_category", "")
                proposal = (" | AI match: " + str(row.get("agent_value"))) if row.get("agent_value") else ""
                explanation = (" | " + str(row.get("agent_explanation"))) if row.get("agent_explanation") else ""
                box.insert("end", f"{row.get('number')}. [{row.get('type')}] {row.get('label')}{required}{options}\\n")
                if agent: box.insert("end", f"   Arrow: {agent}{proposal}{explanation}\\n")
'''
if old not in s: raise SystemExit("question callback anchor missing")
p.write_text(s.replace(old,new,1),encoding="utf-8")
rep("aurixose/main.py",'    def read_survey_questions(self):\n        self.automation_engine.read_questions()\n','''    def read_survey_questions(self):
        self.automation_engine.read_questions()

    def analyze_with_arrow(self):
        if not self.profile_answers:
            messagebox.showinfo("Profile is empty", "Add accurate facts in Edit local answer profile first."); return
        self.automation_engine.analyze_current_page(self.profile_answers)
        self.log("AI Arrow page analysis requested")

    def apply_arrow_answers(self):
        if not self.profile_answers:
            messagebox.showinfo("Profile is empty", "Add accurate facts in Edit local answer profile first."); return
        if not messagebox.askyesno("AI Arrow factual matching", "The Arrow Agent will move its purple pointer to visible fields and fill only clear factual matches from your saved profile. Opinions, consent, unknown questions and verification are left untouched. It will not submit the form. Continue?"):
            return
        self.automation_engine.apply_agent_profile(self.profile_answers)
        self.log("AI Arrow factual profile matching requested")
''')
old='''            "AURIXOSE will scan open survey tabs, then process detected links one at a time. "
            "It will only fill answers that exactly match facts in your saved profile. "
            "Automatic submission is limited to domains you enabled and forms with no unanswered, "
            "subjective, consent or verification items. Other surveys are skipped for your review.\\n\\nStart?"
'''
new='''            "AURIXOSE will scan open survey tabs and open candidate pages one at a time. "
            "The Arrow Agent will analyse visible fields and identify factual profile matches. "
            "It will not submit surveys. Check eligibility, review every answer, and submit manually "
            "only if the provider permits assisted filling.\\n\\nStart?"
'''
rep("aurixose/main.py",old,new)
p=root/"aurixose/main.py"; s=p.read_text(encoding="utf-8")
a=s.find("    def enable_auto_submit_domain(self):"); b=s.find("    def site_tree(self,parent,compact=False):",a)
if a>=0 and b>=0: s=s[:a]+s[b:]
p.write_text(s,encoding="utf-8")
(root/"VERSION.txt").write_text("1.6.0\n",encoding="utf-8")
(root/"README.md").write_text("""# AURIXOSE v1.6.0 — Windows Desktop AI Arrow Agent

The original desktop interface is preserved. The AI Arrow Agent opens a dedicated Microsoft Edge profile, analyses visible form fields, and matches only factual details explicitly saved in the local profile.

The agent can move its purple in-page pointer to controls and fill exact factual matches after user confirmation. Opinions, unknown prompts, free-text, consent and verification challenges are left to the user. The queue opens candidate pages for review; automatic survey submission is disabled.

Check each provider's age and country eligibility and automation rules. Review all answers and submit manually only if the provider permits assisted filling. The Arrow uses a deterministic safety-first classifier and can optionally use a local Ollama model (default qwen2.5:3b) for semantic field matching. Ollama runs on this computer only; no profile values are sent to the model and no cloud API key is required. If Ollama is unavailable, the deterministic fallback remains active.
""",encoding="utf-8")
with (root/"CHANGELOG.md").open("a",encoding="utf-8") as f:
 f.write("\n## 1.6.0 — AI Arrow Agent\n- Added local form-question classification and factual profile matching.\n- Added AI Arrow analysis and factual-fill controls in the existing Browser Automation page.\n- Preserved the original desktop navigation.\n- Queue opens candidate pages for review; automatic submission is disabled.\n")
