"""AURIXOSE v2.0 — survey discovery and rules-aware browser assistant.

It can find survey links, manage selected sites, display an independent in-page
pointer, fill only exact matches from the user's saved profile, and proceed
automatically only on domains the user confirms explicitly permit automation.
It never fabricates answers, changes eligibility, bypasses verification, or
answers subjective/open-ended questions.
"""
from __future__ import annotations
import json, os, subprocess, time, tkinter as tk, re
from tkinter import ttk, messagebox, simpledialog
from pathlib import Path
from urllib.parse import urlparse

APP = "AURIXOSE"
VERSION = "2.0.0"
DATA = Path.home() / "AURIXOSE"
DATA.mkdir(exist_ok=True)
STATE = DATA / "workspace.json"
EDGE_PORT = 9222

SITES = [
 ("Prolific","https://www.prolific.com/"),("Swagbucks","https://www.swagbucks.com/"),
 ("ySense","https://www.ysense.com/"),("Toluna","https://www.toluna.com/"),
 ("YouGov","https://yougov.com/"),("LifePoints","https://www.lifepointspanel.com/"),
 ("Prime Opinion","https://www.primeopinion.com/"),("AttaPoll","https://www.attapoll.com/"),
 ("Survey Junkie","https://www.surveyjunkie.com/"),("Freecash","https://freecash.com/"),
 ("Branded Surveys","https://www.brandedsurveys.com/"),("InboxDollars","https://www.inboxdollars.com/"),
 ("Pinecone Research","https://www.pineconeresearch.com/"),("Ipsos iSay","https://www.ipsosisay.com/"),
 ("Opinion Outpost","https://www.opinionoutpost.com/"),("MyPoints","https://www.mypoints.com/"),
 ("Surveytime","https://surveytime.io/"),("MOBROG","https://www.mobrog.com/"),
 ("Triaba","https://www.triaba.com/"),("Valued Opinions","https://www.valuedopinions.com/"),
 ("Norstatpanel","https://www.norstatpanel.com/"),("Viewfruit","https://www.viewfruit.com/"),
 ("Rakuten Insight","https://insight.rakuten.com/"),("TGM Panel","https://www.tgmpanel.com/"),
 ("Marketagent","https://www.marketagent.com/"),("PaidViewpoint","https://paidviewpoint.com/"),
 ("The Panel Station","https://www.thepanelstation.com/"),("OnePoll","https://www.onepoll.com/"),
 ("OpinionWorld","https://www.opinionworld.com/"),("Opinion Bureau","https://www.opinionbureau.com/"),
]

# A floating arrow overlay is separate from the operating-system cursor.
# The native cursor remains unchanged; this pointer is visual feedback only.
POINTER_JS = r"""
(() => {
 const id='aurixose-independent-pointer';
 if(document.getElementById(id)) return;
 const el=document.createElement('div'); el.id=id;
 el.setAttribute('aria-hidden','true');
 el.style.cssText='position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;opacity:.98;transform:translate(-100px,-100px);transition:transform 130ms cubic-bezier(.2,.8,.2,1);filter:drop-shadow(0 2px 4px rgba(0,0,0,.65));';
 el.innerHTML='<svg width="30" height="38" viewBox="0 0 30 38" xmlns="http://www.w3.org/2000/svg"><path d="M3 2 L4 29 L11 22 L17 35 L22 33 L16 20 L27 18 Z" fill="#a78bfa" stroke="#ffffff" stroke-width="2" stroke-linejoin="round"/><circle cx="4" cy="3" r="2" fill="#ffffff"/></svg>';
 document.documentElement.appendChild(el);
 window.__aurixosePointerMove = (x,y) => { el.style.transform='translate('+Math.max(0,x)+'px,'+Math.max(0,y)+'px)'; };
 window.__aurixosePointerClick = () => { el.animate([{filter:'drop-shadow(0 2px 4px rgba(0,0,0,.65)) scale(1)'},{filter:'drop-shadow(0 0 10px #a78bfa) scale(.86)'},{filter:'drop-shadow(0 2px 4px rgba(0,0,0,.65)) scale(1)'}],{duration:260}); };
})();
"""

PROFILE_KEYS = {
 "country": ("country", "country of residence", "where do you live"),
 "region": ("state", "region", "province"),
 "city": ("city", "town"),
 "age_group": ("age group", "your age", "age range", "how old"),
 "education": ("education", "highest qualification", "school level"),
 "employment": ("employment", "work status", "occupation status"),
 "industry": ("industry", "sector you work"),
 "household_size": ("household size", "people in household", "number of people"),
 "language": ("language", "preferred language", "native language"),
}
SUBJECTIVE_TERMS = ("why", "opinion", "agree", "disagree", "rate", "experience", "feel",
                    "prefer", "describe", "explain", "satisfied", "believe", "recommend")
SENSITIVE_TERMS = ("health", "medical", "religion", "politic", "sexual", "race", "ethnic",
                   "financial", "income", "bank", "password", "consent", "eligibility",
                   "screening", "verification", "captcha")
SURVEY_TERMS = ("survey", "questionnaire", "study", "take part", "start survey",
                "start study", "complete survey", "available study", "earn points")

def load_state():
    defaults={"earnings":[],"ngn_rates":{"NGN":1.0},"profile":{},"automation_permitted_domains":[]}
    try:
        saved=json.loads(STATE.read_text("utf-8"))
        defaults.update(saved if isinstance(saved,dict) else {})
        if not isinstance(defaults.get("profile"),dict): defaults["profile"]={}
        if not isinstance(defaults.get("earnings"),list): defaults["earnings"]=[]
        if not isinstance(defaults.get("ngn_rates"),dict): defaults["ngn_rates"]={"NGN":1.0}
        if not isinstance(defaults.get("automation_permitted_domains"),list): defaults["automation_permitted_domains"]=[]
        return defaults
    except Exception: return defaults

def save_state(data):
    STATE.write_text(json.dumps(data,indent=2),encoding="utf-8")

def norm(value):
    return re.sub(r"\s+"," ",str(value or "")).strip().casefold()

def key_for_label(label):
    text=norm(label)
    if any(term in text for term in SUBJECTIVE_TERMS+SENSITIVE_TERMS): return None
    for key,terms in PROFILE_KEYS.items():
        if any(term in text for term in terms): return key
    return None

class App:
    def __init__(self, root):
        self.root=root
        self.root.title(f"{APP} {VERSION} — Survey Assistant")
        self.root.geometry("1240x800"); self.root.minsize(940,660)
        self.state=load_state(); self.browser=None; self.pages=[]
        self.selected={name:tk.BooleanVar(value=False) for name,_ in SITES}
        self.queue=[]; self.running=False; self._ui()
        self.root.protocol("WM_DELETE_WINDOW",self.close)

    def _ui(self):
        self.root.configure(bg="#0b1020")
        style=ttk.Style(); style.theme_use("clam")
        style.configure("TFrame",background="#111a2e")
        style.configure("TLabel",background="#111a2e",foreground="#e5e7eb")
        style.configure("TButton",padding=7)
        style.configure("Treeview",background="#101827",foreground="#e5e7eb",fieldbackground="#101827",rowheight=27)
        style.configure("Treeview.Heading",background="#24324b",foreground="white")
        head=ttk.Frame(self.root,padding=14); head.pack(fill="x")
        ttk.Label(head,text="AURIXOSE",font=("Segoe UI",22,"bold")).pack(side="left")
        ttk.Label(head,text="  v2.0  •  SURVEY ASSISTANT",font=("Segoe UI",10)).pack(side="left",padx=10)
        self.status=tk.StringVar(value="Browser not connected")
        ttk.Label(head,textvariable=self.status).pack(side="right")
        body=ttk.Panedwindow(self.root,orient="horizontal"); body.pack(fill="both",expand=True,padx=12,pady=(0,12))
        left=ttk.Frame(body,padding=10); right=ttk.Frame(body,padding=10)
        body.add(left,weight=1); body.add(right,weight=3)
        ttk.Label(left,text="SELECT SURVEY SITES",font=("Segoe UI",11,"bold")).pack(anchor="w")
        bar=ttk.Frame(left); bar.pack(fill="x",pady=6)
        ttk.Button(bar,text="Select all",command=lambda:self.set_all(True)).pack(side="left")
        ttk.Button(bar,text="Clear",command=lambda:self.set_all(False)).pack(side="left",padx=5)
        box=ttk.Frame(left); box.pack(fill="both",expand=True)
        cv=tk.Canvas(box,bg="#111a2e",highlightthickness=0,width=290)
        sb=ttk.Scrollbar(box,orient="vertical",command=cv.yview)
        inner=ttk.Frame(cv); inner.bind("<Configure>",lambda e:cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0,0),window=inner,anchor="nw"); cv.configure(yscrollcommand=sb.set)
        cv.pack(side="left",fill="both",expand=True); sb.pack(side="right",fill="y")
        for name,url in SITES: ttk.Checkbutton(inner,text=name,variable=self.selected[name]).pack(anchor="w",pady=2)
        ttk.Button(left,text="OPEN SELECTED SITES",command=self.open_sites).pack(fill="x",pady=(10,4))
        ttk.Button(left,text="CONNECT / REFRESH BROWSER",command=self.connect).pack(fill="x")
        ttk.Button(left,text="EDIT HONEST PROFILE",command=self.edit_profile).pack(fill="x",pady=(4,0))
        ttk.Label(right,text="OPEN SITES & SURVEY DISCOVERY",font=("Segoe UI",11,"bold")).pack(anchor="w")
        actions=ttk.Frame(right); actions.pack(fill="x",pady=7)
        ttk.Button(actions,text="Scan open tabs",command=self.scan).pack(side="left")
        ttk.Button(actions,text="Read page",command=self.read_page).pack(side="left",padx=5)
        ttk.Button(actions,text="Add page to queue",command=self.add_queue).pack(side="left")
        ttk.Button(actions,text="Assist selected",command=self.assist_selected).pack(side="left",padx=5)
        ttk.Button(actions,text="Record reward",command=self.record_reward).pack(side="right")
        self.tabs=ttk.Treeview(right,columns=("site","url","status"),show="headings",height=9)
        for col,width in (("site",150),("url",570),("status",140)):
            self.tabs.heading(col,text=col.upper()); self.tabs.column(col,width=width)
        self.tabs.pack(fill="both",expand=True)
        ttk.Label(right,text="SURVEY QUEUE",font=("Segoe UI",10,"bold")).pack(anchor="w",pady=(10,3))
        self.qtree=ttk.Treeview(right,columns=("title","site","state"),show="headings",height=5)
        for col,width in (("title",390),("site",190),("state",180)):
            self.qtree.heading(col,text=col.upper()); self.qtree.column(col,width=width)
        self.qtree.pack(fill="x")
        foot=ttk.Frame(right); foot.pack(fill="x",pady=8)
        ttk.Button(foot,text="Open queued survey",command=self.open_queued).pack(side="left")
        ttk.Button(foot,text="Confirm provider permits automation",command=self.authorize_domain).pack(side="left",padx=5)
        ttk.Button(foot,text="Start queue assistant",command=self.start_assistant).pack(side="left")
        ttk.Button(foot,text="STOP",command=self.stop_assistant).pack(side="left",padx=5)
        ttk.Button(foot,text="Earnings",command=self.earnings).pack(side="right")
        ttk.Label(right,text="Up to 30 sites can be opened. Each provider's age, country and automation rules apply.",
                  font=("Segoe UI",8)).pack(anchor="w")

    def set_all(self,value):
        for var in self.selected.values(): var.set(value)

    def open_sites(self):
        chosen=[(n,u) for n,u in SITES if self.selected[n].get()]
        if not chosen:
            messagebox.showinfo(APP,"Select at least one survey site."); return
        edge=os.environ.get("PROGRAMFILES(X86)",r"C:\Program Files (x86)") + r"\Microsoft\Edge\Application\msedge.exe"
        if not Path(edge).exists():
            edge=os.environ.get("PROGRAMFILES",r"C:\Program Files")+r"\Microsoft\Edge\Application\msedge.exe"
        if not Path(edge).exists():
            messagebox.showerror(APP,"Microsoft Edge was not found. Install Edge first."); return
        profile=DATA/"EdgeProfile"; profile.mkdir(exist_ok=True)
        args=[edge,f"--remote-debugging-port={EDGE_PORT}",f"--user-data-dir={profile}","--no-first-run"]
        args += [url for _,url in chosen]
        try: subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except Exception as exc: messagebox.showerror(APP,str(exc)); return
        self.status.set(f"Opened {len(chosen)} selected site(s). Connect to scan.")

    def connect(self):
        try:
            from playwright.sync_api import sync_playwright
            if not hasattr(self,"pw"): self.pw=sync_playwright().start()
            self.browser=self.pw.chromium.connect_over_cdp(f"http://127.0.0.1:{EDGE_PORT}")
            self.refresh_pages()
            self.status.set(f"Connected • {len(self.pages)} open tab(s)")
            self.scan()
        except Exception as exc:
            messagebox.showerror(APP,f"Could not connect to Edge. Open selected sites first.\n{exc}")

    def refresh_pages(self):
        self.pages=[]
        if not self.browser: return
        for ctx in self.browser.contexts:
            for page in ctx.pages:
                self.pages.append(page)
                try: page.evaluate(POINTER_JS)
                except Exception: pass

    def scan(self):
        if not self.browser:
            messagebox.showinfo(APP,"Connect to Edge first."); return
        self.refresh_pages(); self.tabs.delete(*self.tabs.get_children())
        for index,page in enumerate(self.pages):
            try:
                page.evaluate(POINTER_JS)
                title=page.title(); url=page.url; body=(page.locator("body").inner_text(timeout=2500) or "")[:5000]
                hits=any(word in norm(body) for word in SURVEY_TERMS)
                host=urlparse(url).netloc
                self.tabs.insert("","end",iid=str(index),values=(host,url,"Possible survey" if hits else "Open page"))
                self.discover_links(page)
            except Exception: continue
        self.status.set(f"Scanned {len(self.pages)} tab(s) • {len(self.queue)} queue item(s)")

    def discover_links(self,page):
        try:
            links=page.locator("a[href]").evaluate_all("""els => els.map(a => ({
              text:(a.innerText||a.getAttribute('aria-label')||a.title||'').trim().slice(0,150),
              href:a.href
            }))""")
        except Exception: return
        for link in links[:500]:
            title=link.get("text") or ""
            url=link.get("href") or ""
            signal=norm(title+" "+url)
            if not url.startswith(("http://","https://")) or not any(word in signal for word in SURVEY_TERMS):
                continue
            if any(item.get("url")==url for item in self.queue): continue
            host=urlparse(url).netloc
            item={"title":title or "Survey link","site":host,"url":url,"state":"Found — review first"}
            self.queue.append(item)
            self.qtree.insert("","end",iid=str(len(self.queue)-1),values=(item["title"],host,item["state"]))

    def current_page(self):
        selection=self.tabs.selection()
        if not selection: return None
        try: return self.pages[int(selection[0])]
        except Exception: return None

    def read_page(self):
        page=self.current_page()
        if not page: messagebox.showinfo(APP,"Select an open tab first."); return
        try:
            title=page.title(); url=page.url; content=page.locator("body").inner_text(timeout=4000)[:16000]
            win=tk.Toplevel(self.root); win.title("Page reader — "+title); win.geometry("820x600")
            ttk.Label(win,text=url).pack(anchor="w",padx=8,pady=6)
            area=tk.Text(win,wrap="word",bg="#101827",fg="#e5e7eb",insertbackground="white")
            area.pack(fill="both",expand=True,padx=8,pady=8); area.insert("1.0",content); area.configure(state="disabled")
        except Exception as exc: messagebox.showerror(APP,f"Could not read this page: {exc}")

    def add_queue(self):
        page=self.current_page()
        if not page: messagebox.showinfo(APP,"Select an open tab first."); return
        try: title=page.title(); url=page.url; host=urlparse(url).netloc
        except Exception: title,url,host="Survey page","","Unknown site"
        if any(item.get("url")==url for item in self.queue):
            messagebox.showinfo(APP,"This page is already in the queue."); return
        item={"title":title,"site":host,"url":url,"state":"Added manually"}
        self.queue.append(item)
        self.qtree.insert("","end",iid=str(len(self.queue)-1),values=(title,host,item["state"]))

    def selected_queue_item(self):
        selection=self.qtree.selection()
        if not selection: return None
        try: return int(selection[0]),self.queue[int(selection[0])]
        except Exception: return None

    def page_for_url(self,url):
        for page in self.pages:
            try:
                if page.url==url: return page
            except Exception: pass
        return None

    def open_item(self,index,item):
        page=self.page_for_url(item["url"])
        if page is None:
            if not self.browser or not self.browser.contexts:
                messagebox.showinfo(APP,"Connect to Edge first."); return None
            page=self.browser.contexts[0].new_page()
        try:
            page.goto(item["url"],wait_until="domcontentloaded",timeout=25000)
            page.wait_for_timeout(800)
            page.evaluate(POINTER_JS)
            self.refresh_pages()
            return page
        except Exception as exc:
            self.qtree.set(str(index),"state","Could not open")
            self.status.set(f"Could not open survey page: {exc}")
            return None

    def open_queued(self):
        selected=self.selected_queue_item()
        if not selected: messagebox.showinfo(APP,"Select a survey queue item first."); return
        index,item=selected; page=self.open_item(index,item)
        if page:
            self.qtree.set(str(index),"state","Opened — review survey")
            self.status.set("Survey page opened. Review the questions and provider rules.")

    def edit_profile(self):
        profile=self.state.setdefault("profile",{})
        messagebox.showinfo(APP,"Only enter truthful information. AURIXOSE will fill exact profile matches only; it will not guess or change your eligibility.")
        for key in PROFILE_KEYS:
            current=str(profile.get(key,""))
            val=simpledialog.askstring("Honest profile",f"{key.replace('_',' ').title()} (leave blank to keep current):",initialvalue=current,parent=self.root)
            if val is None: continue
            if val.strip(): profile[key]=val.strip()
        save_state(self.state)
        self.status.set(f"Saved {len(profile)} profile field(s) locally.")

    def authorize_domain(self):
        page=self.current_page()
        if not page: messagebox.showinfo(APP,"Select the provider's open tab first."); return
        host=urlparse(page.url).hostname or ""
        if not host: return
        ok=messagebox.askyesno(APP,
            f"Provider permission check for {host}\n\nHave you checked this provider's current written terms or received explicit permission that automated form completion and submission are allowed on this domain?\n\nYour permission to use your computer alone is not enough. Select Yes only when the provider itself permits it.")
        if ok:
            allowed=set(self.state.get("automation_permitted_domains",[])); allowed.add(host.lower())
            self.state["automation_permitted_domains"]=sorted(allowed); save_state(self.state)
            self.status.set(f"Automation permission recorded for {host}")
        else:
            messagebox.showinfo(APP,"AURIXOSE will assist with reading and truthful profile matching, but will not auto-submit on this domain.")

    def move_pointer_to(self,page,locator):
        try:
            box=locator.bounding_box()
            if not box: return
            x=box["x"]+min(max(box["width"]/2,2),box["width"]-2)
            y=box["y"]+min(max(box["height"]/2,2),box["height"]-2)
            page.evaluate("([x,y]) => window.__aurixosePointerMove && window.__aurixosePointerMove(x,y)",[x,y])
            page.mouse.move(x,y,steps=12)
            page.wait_for_timeout(180)
        except Exception: pass

    def safe_fill_profile(self,page):
        profile=self.state.get("profile",{})
        if not profile: return {"filled":0,"unmatched":0,"blocked":"No saved profile"}
        filled=0; unmatched=0; seen=set()
        controls=page.locator("input:not([type=hidden]),select,textarea")
        try: count=min(controls.count(),180)
        except Exception: return {"filled":0,"unmatched":0,"blocked":"Could not inspect form"}
        for i in range(count):
            control=controls.nth(i)
            try:
                meta=control.evaluate("""el => {
                  const ids=(el.getAttribute('id')||'');
                  const labels=[...document.querySelectorAll('label')].filter(l =>
                    (l.control===el) || (ids && l.htmlFor===ids) ||
                    (el.name && l.querySelector('[name="'+CSS.escape(el.name)+'"]')));
                  const parent=el.closest('label');
                  const text=[...labels.map(l=>l.innerText),parent?.innerText,el.getAttribute('aria-label'),
                    el.getAttribute('placeholder'),el.getAttribute('name'),el.getAttribute('id')].filter(Boolean).join(' ');
                  return {tag:el.tagName.toLowerCase(),type:(el.type||'').toLowerCase(),name:el.name||'',
                    label:text,required:!!el.required,disabled:el.disabled,visible:!!(el.offsetWidth||el.offsetHeight||el.getClientRects().length)};
                }""")
                if not meta["visible"] or meta["disabled"]: continue
                label=meta["label"]
                key=key_for_label(label)
                if not key or not profile.get(key): 
                    if meta["required"]: unmatched+=1
                    continue
                if meta["type"] in ("password","file","hidden","checkbox","submit","button","radio"):
                    if meta["type"]=="radio":
                        group=meta["name"]
                        if not group or group in seen: continue
                        seen.add(group)
                        radios=page.locator(f'input[type="radio"][name="{group}"]')
                        desired=norm(profile[key]); matched=False
                        for j in range(radios.count()):
                            radio=radios.nth(j)
                            try:
                                text=radio.evaluate("""el => {
                                  const l=el.id ? document.querySelector('label[for="'+CSS.escape(el.id)+'"]') : el.closest('label');
                                  return (l?.innerText || el.value || '').trim();
                                }""")
                                if norm(text)==desired:
                                    self.move_pointer_to(page,radio); radio.check(timeout=1500); matched=True; filled+=1; break
                            except Exception: pass
                        if not matched and meta["required"]: unmatched+=1
                    continue
                if meta["tag"]=="select":
                    desired=norm(profile[key]); options=control.locator("option")
                    matched=None
                    for j in range(options.count()):
                        opt=options.nth(j)
                        try:
                            label_text=norm(opt.inner_text()); value=opt.get_attribute("value") or ""
                            if label_text==desired or norm(value)==desired:
                                matched=value; break
                        except Exception: pass
                    if matched is not None:
                        self.move_pointer_to(page,control); control.select_option(value=matched,timeout=1500); filled+=1
                    elif meta["required"]: unmatched+=1
                elif meta["tag"] in ("input","textarea") and meta["type"] in ("","text","search","number"):
                    val=str(profile[key]).strip()
                    if val and meta["type"]!="number":
                        self.move_pointer_to(page,control); control.fill(val,timeout=1500); filled+=1
                    elif meta["required"]: unmatched+=1
            except Exception:
                continue
        return {"filled":filled,"unmatched":unmatched,"blocked":None}

    def page_block_reason(self,page):
        try: body=norm(page.locator("body").inner_text(timeout=2500))
        except Exception: body=""
        terms=("captcha","recaptcha","hcaptcha","verify you are human","one-time password",
               "verification code","confirm your identity","security check")
        if any(term in body for term in terms): return "Verification or CAPTCHA detected"
        try:
            if page.locator('iframe[src*="captcha"], iframe[title*="captcha" i], [class*="captcha" i]').count():
                return "CAPTCHA control detected"
        except Exception: pass
        return None

    def safe_submit_if_permitted(self,page):
        host=(urlparse(page.url).hostname or "").lower()
        if host not in self.state.get("automation_permitted_domains",[]):
            return False,"Provider automation permission not recorded"
        reason=self.page_block_reason(page)
        if reason: return False,reason
        try:
            text=norm(page.locator("body").inner_text(timeout=2500))
            if any(term in text for term in SUBJECTIVE_TERMS):
                return False,"Subjective or open-ended questions require your own answers"
            if any(term in text for term in SENSITIVE_TERMS):
                return False,"Sensitive, consent, eligibility or verification question requires your review"
            controls=page.locator("input:not([type=hidden]),select,textarea")
            count=min(controls.count(),180)
            if count==0: return False,"No recognised form fields"
            # Conservative gate: every visible editable field must have a value.
            for i in range(count):
                c=controls.nth(i)
                try:
                    state=c.evaluate("""el => ({visible:!!(el.offsetWidth||el.offsetHeight||el.getClientRects().length),
                      disabled:el.disabled,type:(el.type||'').toLowerCase(),value:(el.value||'').trim(),
                      checked:!!el.checked,tag:el.tagName.toLowerCase()})""")
                    if not state["visible"] or state["disabled"] or state["type"] in ("hidden","submit","button"): continue
                    if state["type"]=="radio":
                        name=c.get_attribute("name") or ""
                        if name and page.locator(f'input[type="radio"][name="{name}"]:checked').count()==0:
                            return False,"A required choice needs your review"
                    elif state["type"]=="checkbox":
                        return False,"Checkbox consent or preference requires your review"
                    elif state["tag"]=="select" and not state["value"]:
                        return False,"An unanswered selection needs your review"
                    elif not state["value"]:
                        return False,"An unanswered field needs your review"
                except Exception: return False,"Could not verify every form field"
            buttons=page.locator("button, input[type=submit]")
            for i in range(min(buttons.count(),100)):
                button=buttons.nth(i)
                try:
                    label=norm(button.inner_text() or button.get_attribute("value") or button.get_attribute("aria-label"))
                    if label in ("submit","submit survey","finish survey","complete survey","send responses"):
                        self.move_pointer_to(page,button)
                        page.evaluate("() => window.__aurixosePointerClick && window.__aurixosePointerClick()")
                        button.click(timeout=2500)
                        return True,"Submitted on provider-authorized domain"
                except Exception: continue
            return False,"No unambiguous submit button found"
        except Exception as exc:
            return False,f"Submission check stopped safely: {exc}"

    def assist_selected(self):
        selected=self.selected_queue_item()
        if not selected:
            page=self.current_page()
            if not page: messagebox.showinfo(APP,"Select a survey queue item or open tab."); return
            self.assist_page(page,None); return
        index,item=selected
        page=self.page_for_url(item.get("url","")) or self.open_item(index,item)
        if page: self.assist_page(page,index)

    def assist_page(self,page,index):
        result=self.safe_fill_profile(page)
        if index is not None: self.qtree.set(str(index),"state",f"Profile matches filled: {result['filled']}")
        allowed=(urlparse(page.url).hostname or "").lower() in self.state.get("automation_permitted_domains",[])
        if result["blocked"]:
            messagebox.showinfo(APP,result["blocked"]+". No automatic submission was attempted."); return
        if result["filled"]==0:
            messagebox.showinfo(APP,"No exact saved-profile matches were found. Review and answer the survey yourself."); return
        if allowed:
            submitted,reason=self.safe_submit_if_permitted(page)
            if submitted:
                if index is not None: self.qtree.set(str(index),"state","Submitted — provider permission confirmed")
                self.status.set(reason)
            else:
                if index is not None: self.qtree.set(str(index),"state","Review required")
                messagebox.showinfo(APP,f"Filled {result['filled']} exact profile match(es). {reason}. Please review the remaining questions.")
        else:
            if index is not None: self.qtree.set(str(index),"state","Profile filled — review")
            messagebox.showinfo(APP,f"Filled {result['filled']} exact profile match(es). This provider is not approved for automatic submission, so review and submit yourself.")
        self.refresh_pages()

    def start_assistant(self):
        if not self.browser: messagebox.showinfo(APP,"Connect to Edge first."); return
        if self.running: return
        self.running=True
        self.status.set("Queue assistant running")
        self.process_next()

    def process_next(self):
        if not self.running: return
        for index,item in enumerate(self.queue):
            if item.get("state","").startswith(("Found","Added","Opened","Profile filled")) or item.get("state")=="Review required":
                page=self.open_item(index,item)
                if not page: continue
                self.qtree.set(str(index),"state","Analyzing survey")
                self.root.update_idletasks()
                self.assist_page(page,index)
                state=self.qtree.set(str(index),"state")
                # Stop for human review; only continue after a complete permitted submission.
                if not str(state).startswith("Submitted"):
                    self.running=False
                    self.status.set("Paused for your review")
                    return
                self.root.after(900,self.process_next)
                return
        self.running=False
        self.status.set("Queue finished — no remaining eligible items")

    def stop_assistant(self):
        self.running=False
        self.status.set("Assistant stopped by user")

    def record_reward(self):
        amount=simpledialog.askfloat("Record reward","Reward amount in its original currency:",minvalue=0)
        if amount is None: return
        currency=(simpledialog.askstring("Currency","Currency code (e.g. NGN, USD, GBP, EUR):",initialvalue="NGN") or "").strip().upper()
        if not currency: return
        if currency=="NGN": rate=1.0
        else:
            rate=simpledialog.askfloat("NGN conversion rate",f"Enter the NGN value of 1 {currency}. This is your editable estimate:",minvalue=0.000001)
            if rate is None: rate=0.0
            self.state.setdefault("ngn_rates",{})[currency]=rate
        status=(simpledialog.askstring("Reward status","Status (pending / confirmed / paid):",initialvalue="pending") or "pending").lower()
        self.state.setdefault("earnings",[]).append({"amount":amount,"currency":currency,"ngn_rate":rate,"status":status,"date":time.strftime("%Y-%m-%d")})
        save_state(self.state); messagebox.showinfo(APP,"Reward recorded.")

    def earnings(self):
        rows=self.state.get("earnings",[])
        total=sum(float(r.get("amount",0))*float(r.get("ngn_rate",self.state.get("ngn_rates",{}).get(r.get("currency"),0))) for r in rows)
        pending=sum(float(r.get("amount",0))*float(r.get("ngn_rate",0)) for r in rows if r.get("status")=="pending")
        confirmed=sum(float(r.get("amount",0))*float(r.get("ngn_rate",0)) for r in rows if r.get("status")=="confirmed")
        paid=sum(float(r.get("amount",0))*float(r.get("ngn_rate",0)) for r in rows if r.get("status")=="paid")
        lines=[f"{r['date']}  {r['amount']:.2f} {r['currency']}  →  ₦{float(r.get('amount',0))*float(r.get('ngn_rate',0)):,.2f}  •  {r['status']}" for r in rows]
        win=tk.Toplevel(self.root); win.title("Earnings"); win.geometry("650x500")
        ttk.Label(win,text=f"Estimated total: ₦{total:,.2f}",font=("Segoe UI",16,"bold")).pack(anchor="w",padx=12,pady=8)
        ttk.Label(win,text=f"Pending ₦{pending:,.2f}   Confirmed ₦{confirmed:,.2f}   Paid ₦{paid:,.2f}").pack(anchor="w",padx=12)
        ttk.Label(win,text="Conversions use the rates you entered when recording rewards. They are estimates, not live exchange quotes.").pack(anchor="w",padx=12,pady=5)
        area=tk.Text(win,bg="#101827",fg="#e5e7eb"); area.pack(fill="both",expand=True,padx=12,pady=10)
        area.insert("1.0","\n".join(lines) if lines else "No rewards recorded yet."); area.configure(state="disabled")

    def close(self):
        self.stop_assistant()
        try:
            if self.browser: self.browser.close()
            if hasattr(self,"pw"): self.pw.stop()
        except Exception: pass
        self.root.destroy()

if __name__=="__main__":
    root=tk.Tk(); App(root); root.mainloop()
