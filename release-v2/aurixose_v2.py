"""AURIXOSE v2.0 — compliant survey workspace.

This assistant discovers survey pages and organizes work. It does not fabricate answers,
alter eligibility, solve CAPTCHAs, bypass anti-bot controls, or auto-submit surveys.
"""
from __future__ import annotations
import json, os, subprocess, threading, time, tkinter as tk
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
POINTER_JS = r"""
(() => {
 const id='aurixose-pointer-style';
 if(document.getElementById(id)) return;
 const svg='<svg xmlns="http://www.w3.org/2000/svg" width="24" height="32" viewBox="0 0 24 32"><path d="M3 2 L3 25 L9 19 L14 30 L18 28 L13 17 L22 16 Z" fill="#8b5cf6" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/></svg>';
 const css='*{cursor:url("data:image/svg+xml,'+encodeURIComponent(svg)+'") 3 2,auto!important}';
 const s=document.createElement('style');s.id=id;s.textContent=css;document.documentElement.appendChild(s);
})();
"""

def load_state():
    try: return json.loads(STATE.read_text("utf-8"))
    except Exception: return {"earnings":[],"fx":1500.0}

def save_state(data): STATE.write_text(json.dumps(data,indent=2),encoding="utf-8")

class App:
    def __init__(self, root):
        self.root=root; self.root.title(f"{APP} {VERSION} — Survey Workspace")
        self.root.geometry("1180x760"); self.root.minsize(900,620)
        self.state=load_state(); self.browser=None; self.pages=[]
        self.selected={name:tk.BooleanVar(value=False) for name,_ in SITES}
        self.queue=[]; self._ui()
        self.root.protocol("WM_DELETE_WINDOW",self.close)

    def _ui(self):
        self.root.configure(bg="#0b1020")
        style=ttk.Style(); style.theme_use("clam")
        style.configure("TFrame",background="#111a2e"); style.configure("TLabel",background="#111a2e",foreground="#e5e7eb")
        style.configure("TButton",padding=7); style.configure("Treeview",background="#101827",foreground="#e5e7eb",fieldbackground="#101827",rowheight=27)
        style.configure("Treeview.Heading",background="#24324b",foreground="white")
        head=ttk.Frame(self.root,padding=14); head.pack(fill="x")
        ttk.Label(head,text="AURIXOSE",font=("Segoe UI",22,"bold")).pack(side="left")
        ttk.Label(head,text="  v2.0  •  SURVEY WORKSPACE",font=("Segoe UI",10)).pack(side="left",padx=10)
        self.status=tk.StringVar(value="Browser not connected")
        ttk.Label(head,textvariable=self.status).pack(side="right")
        body=ttk.Panedwindow(self.root,orient="horizontal"); body.pack(fill="both",expand=True,padx=12,pady=(0,12))
        left=ttk.Frame(body,padding=10); right=ttk.Frame(body,padding=10); body.add(left,weight=1); body.add(right,weight=3)
        ttk.Label(left,text="SELECT SURVEY SITES",font=("Segoe UI",11,"bold")).pack(anchor="w")
        bar=ttk.Frame(left);bar.pack(fill="x",pady=6)
        ttk.Button(bar,text="Select all",command=lambda:self.set_all(True)).pack(side="left")
        ttk.Button(bar,text="Clear",command=lambda:self.set_all(False)).pack(side="left",padx=5)
        box=ttk.Frame(left);box.pack(fill="both",expand=True)
        cv=tk.Canvas(box,bg="#111a2e",highlightthickness=0,width=290);sb=ttk.Scrollbar(box,orient="vertical",command=cv.yview)
        inner=ttk.Frame(cv);inner.bind("<Configure>",lambda e:cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0,0),window=inner,anchor="nw");cv.configure(yscrollcommand=sb.set)
        cv.pack(side="left",fill="both",expand=True);sb.pack(side="right",fill="y")
        for name,url in SITES: ttk.Checkbutton(inner,text=name,variable=self.selected[name]).pack(anchor="w",pady=2)
        ttk.Button(left,text="OPEN SELECTED SITES",command=self.open_sites).pack(fill="x",pady=(10,4))
        ttk.Button(left,text="CONNECT / REFRESH BROWSER",command=self.connect).pack(fill="x")
        ttk.Label(right,text="SURVEY WORKSPACE",font=("Segoe UI",11,"bold")).pack(anchor="w")
        actions=ttk.Frame(right);actions.pack(fill="x",pady=7)
        ttk.Button(actions,text="Scan open tabs",command=self.scan).pack(side="left")
        ttk.Button(actions,text="Read selected page",command=self.read_page).pack(side="left",padx=6)
        ttk.Button(actions,text="Add selected to queue",command=self.add_queue).pack(side="left")
        ttk.Button(actions,text="Record reward",command=self.record_reward).pack(side="right")
        self.tabs=ttk.Treeview(right,columns=("site","url","status"),show="headings",height=11)
        for c,w in (("site",160),("url",560),("status",130)):self.tabs.heading(c,text=c.upper());self.tabs.column(c,width=w)
        self.tabs.pack(fill="both",expand=True)
        ttk.Label(right,text="SURVEY QUEUE  •  Open a survey yourself, answer truthfully, then submit it yourself.",font=("Segoe UI",10,"bold")).pack(anchor="w",pady=(12,4))
        self.qtree=ttk.Treeview(right,columns=("title","site","state"),show="headings",height=5)
        for c,w in (("title",400),("site",180),("state",160)):self.qtree.heading(c,text=c.upper());self.qtree.column(c,width=w)
        self.qtree.pack(fill="x")
        foot=ttk.Frame(right);foot.pack(fill="x",pady=10)
        ttk.Button(foot,text="Mark done",command=self.mark_done).pack(side="left")
        ttk.Button(foot,text="Earnings",command=self.earnings).pack(side="left",padx=6)
        ttk.Label(foot,text="30-site directory • provider eligibility and rules apply").pack(side="right")

    def set_all(self,v):
        for x in self.selected.values():x.set(v)

    def open_sites(self):
        chosen=[(n,u) for n,u in SITES if self.selected[n].get()]
        if not chosen: messagebox.showinfo(APP,"Select at least one site.");return
        edge=os.environ.get("PROGRAMFILES(X86)",r"C:\Program Files (x86)") + r"\Microsoft\Edge\Application\msedge.exe"
        if not Path(edge).exists(): edge=os.environ.get("PROGRAMFILES",r"C:\Program Files")+r"\Microsoft\Edge\Application\msedge.exe"
        if not Path(edge).exists(): messagebox.showerror(APP,"Microsoft Edge was not found. Install Edge first.");return
        profile=DATA/"EdgeProfile";profile.mkdir(exist_ok=True)
        args=[edge,f"--remote-debugging-port={EDGE_PORT}",f"--user-data-dir={profile}","--no-first-run"]
        args += [u for _,u in chosen]
        try: subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except Exception as e: messagebox.showerror(APP,str(e));return
        self.status.set(f"Opened {len(chosen)} selected site(s); connect to scan.")

    def connect(self):
        def work():
            try:
                from playwright.sync_api import sync_playwright
                if not hasattr(self,"pw"): self.pw=sync_playwright().start()
                self.browser=self.pw.chromium.connect_over_cdp(f"http://127.0.0.1:{EDGE_PORT}")
                self.pages=[]
                for context in self.browser.contexts:
                    for page in context.pages:
                        self.pages.append(page)
                        try: page.evaluate(POINTER_JS)
                        except Exception: pass
                self.root.after(0,lambda:self.status.set(f"Connected • {len(self.pages)} open tab(s)"))
                self.root.after(0,self.scan)
            except Exception as e:self.root.after(0,lambda:messagebox.showerror(APP,f"Could not connect to Edge. Open selected sites first.\n{e}"))
        threading.Thread(target=work,daemon=True).start()

    def scan(self):
        if not self.browser: messagebox.showinfo(APP,"Connect to the Edge browser first.");return
        self.tabs.delete(*self.tabs.get_children()); self.pages=[]
        for ctx in self.browser.contexts:
            for p in ctx.pages:
                self.pages.append(p)
                try:
                    p.evaluate(POINTER_JS)
                    title=p.title();url=p.url
                    txt=(p.locator("body").inner_text(timeout=2500) or "")[:5000]
                    hits=any(w in txt.lower() for w in ("survey","questionnaire","start study","take survey","available study","earn points"))
                    host=urlparse(url).netloc
                    self.tabs.insert("", "end", iid=str(len(self.pages)-1),values=(host,url,"Possible survey" if hits else "Open page"))
                except Exception:continue
        self.status.set(f"Scanned {len(self.pages)} open tab(s)")

    def current_page(self):
        sel=self.tabs.selection()
        if not sel:return None
        try:return self.pages[int(sel[0])]
        except Exception:return None

    def read_page(self):
        p=self.current_page()
        if not p:messagebox.showinfo(APP,"Select a tab in the list first.");return
        try:
            title=p.title();url=p.url
            text=p.locator("body").inner_text(timeout=4000)[:12000]
            win=tk.Toplevel(self.root);win.title("Page reader — "+title);win.geometry("820x600")
            ttk.Label(win,text=url).pack(anchor="w",padx=8,pady=6)
            area=tk.Text(win,wrap="word",bg="#101827",fg="#e5e7eb",insertbackground="white")
            area.pack(fill="both",expand=True,padx=8,pady=8);area.insert("1.0",text);area.configure(state="disabled")
        except Exception as e:messagebox.showerror(APP,f"Could not read this page: {e}")

    def add_queue(self):
        p=self.current_page()
        if not p:messagebox.showinfo(APP,"Select a page first.");return
        try:title=p.title();host=urlparse(p.url).netloc
        except Exception:title="Survey page";host="Unknown site"
        item={"title":title,"site":host,"state":"Needs your review"}
        self.queue.append(item);self.qtree.insert("","end",values=(title,host,item["state"]))

    def mark_done(self):
        s=self.qtree.selection()
        if not s:return
        self.qtree.set(s[0],"state","Marked complete")

    def record_reward(self):
        amount=simpledialog.askfloat("Record reward","Reward amount in its original currency:",minvalue=0)
        if amount is None:return
        currency=simpledialog.askstring("Currency","Currency code (e.g. USD, GBP, NGN):",initialvalue="NGN")
        if not currency:return
        note=simpledialog.askstring("Reward status","Status (pending / confirmed / paid):",initialvalue="pending") or "pending"
        self.state["earnings"].append({"amount":amount,"currency":currency.upper(),"status":note.lower(),"date":time.strftime("%Y-%m-%d")})
        save_state(self.state);messagebox.showinfo(APP,"Reward recorded.")

    def earnings(self):
        rows=self.state.get("earnings",[])
        total=sum(x["amount"] for x in rows if x["currency"]=="NGN")
        fx=float(self.state.get("fx",1500))
        lines=[f"{x['date']}  {x['amount']:.2f} {x['currency']}  •  {x['status']}" for x in rows]
        win=tk.Toplevel(self.root);win.title("Earnings");win.geometry("520x460")
        ttk.Label(win,text=f"Recorded NGN rewards: ₦{total:,.2f}",font=("Segoe UI",14,"bold")).pack(anchor="w",padx=12,pady=10)
        ttk.Label(win,text=f"Manual conversion rate: ₦{fx:,.2f} per USD (edit below)").pack(anchor="w",padx=12)
        ttk.Button(win,text="Set USD → NGN rate",command=lambda:self.set_rate(win)).pack(anchor="w",padx=12,pady=5)
        t=tk.Text(win,bg="#101827",fg="#e5e7eb");t.pack(fill="both",expand=True,padx=12,pady=10)
        t.insert("1.0","\n".join(lines) if lines else "No rewards recorded yet.")
        t.configure(state="disabled")

    def set_rate(self,parent):
        rate=simpledialog.askfloat("USD to NGN","Enter the exchange rate you want to use:",initialvalue=float(self.state.get("fx",1500)),minvalue=0.01,parent=parent)
        if rate:self.state["fx"]=rate;save_state(self.state)

    def close(self):
        try:
            if self.browser:self.browser.close()
            if hasattr(self,"pw"):self.pw.stop()
        except Exception:pass
        self.root.destroy()

if __name__=="__main__":
    root=tk.Tk();App(root);root.mainloop()
