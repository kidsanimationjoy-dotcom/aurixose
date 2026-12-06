package com.aurixose.app;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.ProgressDialog;
import android.app.DatePickerDialog;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.SafeBrowsingResponse;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import org.json.JSONTokener;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.InputStreamReader;
import java.net.InetAddress;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.text.DecimalFormat;
import java.util.Calendar;
import java.util.Locale;
import java.io.File;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends Activity {
    private static final int BG = Color.rgb(9, 13, 28);
    private static final int PANEL = Color.rgb(18, 26, 46);
    private static final int PURPLE = Color.rgb(167, 139, 250);
    private static final int TEXT = Color.rgb(244, 246, 255);
    private static final int MUTED = Color.rgb(160, 170, 195);
    private static final int GREEN = Color.rgb(74, 222, 128);
    private static final int RED = Color.rgb(248, 113, 113);
    private static final int MAX_SITES = SitePolicy.MAX_TABS;
    private static final int REQ_BACKUP = 8101;
    private static final int REQ_RESTORE = 8102;
    private JSONObject data;
    private LinearLayout root;
    private LinearLayout body;
    private String screen = "Dashboard";
    private WebView browser;
    private String currentSiteName = "";
    private String currentSiteUrl = "";
    private JSONArray lastSuggestions = new JSONArray();
    private final DecimalFormat money = new DecimalFormat("#,##0.00");
    private final ArrowLocalModel localArrowModel = new ArrowLocalModel();
    private final ExecutorService arrowWorker = Executors.newSingleThreadExecutor();

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(BG);
        getWindow().setNavigationBarColor(BG);
        data = LocalStore.load(this);
        if (data.optJSONArray("sites") == null) {
            try { data.put("sites", LocalStore.defaultSites()); } catch (Exception ignored) {}
            persist();
        }
        render();
    }

    private void render() {
        // The same WebView instance is reused for the selected tab. Detach it
        // before replacing the view tree so navigation never adds a child twice.
        if (browser != null && browser.getParent() instanceof ViewGroup) {
            ((ViewGroup) browser.getParent()).removeView(browser);
        }
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(BG);
        setContentView(root);

        LinearLayout header = new LinearLayout(this);
        header.setOrientation(LinearLayout.VERTICAL);
        header.setPadding(dp(18), dp(18), dp(18), dp(12));
        TextView brand = text("AURIXOSE", 21, TEXT, true);
        TextView subtitle = text("Arrow-powered survey workspace", 12, MUTED, false);
        header.addView(brand);
        header.addView(subtitle);
        root.addView(header);

        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        body = new LinearLayout(this);
        body.setOrientation(LinearLayout.VERTICAL);
        body.setPadding(dp(14), dp(8), dp(14), dp(20));
        scroll.addView(body);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));

        LinearLayout nav = new LinearLayout(this);
        nav.setOrientation(LinearLayout.HORIZONTAL);
        nav.setPadding(dp(5), dp(7), dp(5), dp(9));
        nav.setBackgroundColor(PANEL);
        String[] tabs = {"Dashboard", "Sites", "Arrow", "Earnings", "More"};
        for (String tab : tabs) {
            Button b = button(tab, tab.equals(screen) ? PURPLE : PANEL);
            b.setTextSize(11);
            b.setPadding(dp(2), dp(10), dp(2), dp(10));
            nav.addView(b, new LinearLayout.LayoutParams(0, -2, 1));
            b.setOnClickListener(v -> { screen = tab; render(); });
        }
        root.addView(nav);
        showCurrentScreen();
    }

    private void showCurrentScreen() {
        switch (screen) {
            case "Sites": showSites(); break;
            case "Browser": showBrowser(); break;
            case "Arrow": showArrow(); break;
            case "Earnings": showEarnings(); break;
            case "More": showMore(); break;
            case "Profile": showProfile(); break;
            case "VPN": showVpn(); break;
            case "Security": showSecurity(); break;
            case "Activity": showActivity(); break;
            case "Backup": showBackup(); break;
            default: showDashboard();
        }
    }

    private void showDashboard() {
        heading("Dashboard", "Your records stay on this device.");
        JSONArray earnings = data.optJSONArray("earnings");
        int count = earnings == null ? 0 : earnings.length();
        card("Earnings records", String.valueOf(count) + " manual record(s)");
        card("Survey workspace", data.optJSONArray("sites").length() + " saved site(s), maximum 30");
        card("Arrow assistant", "Factual profile suggestions only. You review and apply them.");
        card("Privacy", "Profile and earnings data are encrypted in local app storage.");
        card("Reminder", "Check each provider's age, country and assisted-use rules before participating.");
        action("Open site directory", () -> { screen = "Sites"; render(); }, PURPLE);
        action("Add earnings record", () -> addEarningDialog(), GREEN);
        action("Review saved profile", () -> { screen = "Profile"; render(); }, PANEL);
    }

    private void showSites() {
        heading("Survey sites", "Save up to 30 browser tabs. The selected page loads on demand to control memory.");
        action("Prepare all 30 sites as tabs", () -> prepareAllTabs(), PURPLE);
        action("Add custom HTTPS site", () -> addSiteDialog(), PANEL);
        JSONArray sites = data.optJSONArray("sites");
        for (int i = 0; i < sites.length(); i++) {
            JSONObject site = sites.optJSONObject(i);
            if (site == null) continue;
            String name = site.optString("name");
            String url = site.optString("url");
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.VERTICAL);
            row.setPadding(dp(12), dp(10), dp(12), dp(10));
            row.setBackgroundColor(PANEL);
            TextView title = text(name, 15, TEXT, true);
            TextView host = text(url, 11, MUTED, false);
            row.addView(title); row.addView(host);
            row.setOnClickListener(v -> openSite(name, url));
            row.setOnLongClickListener(v -> {
                if (site.optBoolean("custom")) {
                    new AlertDialog.Builder(this).setTitle("Remove " + name + "?")
                        .setMessage("Remove this custom saved link?")
                        .setNegativeButton("Cancel", null)
                        .setPositiveButton("Remove", (d, w) -> { for (int ix=0; ix<sites.length(); ix++) { JSONObject candidate=sites.optJSONObject(ix); if (candidate!=null && url.equals(candidate.optString("url"))) { sites.remove(ix); break; } } persist(); render(); })
                        .show();
                } else toast("Built-in directory entries cannot be removed.");
                return true;
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
            lp.bottomMargin = dp(8);
            body.addView(row, lp);
        }
        TextView hint = text("Tap a site to open it. Long-press a custom link to remove it. Availability and minimum-age rules vary by provider.", 11, MUTED, false);
        body.addView(hint);
    }

    private void addSiteDialog() {
        if (data.optJSONArray("sites").length() >= MAX_SITES) {
            toast("The 30-site limit has been reached."); return;
        }
        LinearLayout form = formBox();
        EditText name = field("Site name");
        EditText url = field("https://example.com");
        form.addView(name); form.addView(url);
        new AlertDialog.Builder(this).setTitle("Add custom site").setView(form)
            .setNegativeButton("Cancel", null)
            .setPositiveButton("Save", (d, w) -> {
                String n = name.getText().toString().trim();
                String u = url.getText().toString().trim();
                if (n.isEmpty() || !isSafeHttps(u)) { toast("Enter a name and a valid public HTTPS address."); return; }
                JSONArray sites = data.optJSONArray("sites");
                for (int i=0;i<sites.length();i++) if (u.equalsIgnoreCase(sites.optJSONObject(i).optString("url"))) {
                    toast("That site is already saved."); return;
                }
                JSONObject obj = new JSONObject();
                try { obj.put("name", n); obj.put("url", u); obj.put("custom", true); sites.put(obj); } catch (Exception ignored) {}
                persist(); render();
            }).show();
    }

    private void openSite(String name, String url) {
        if (!isSafeHttps(url)) { toast("Only public HTTPS sites can be opened."); return; }
        currentSiteName = name; currentSiteUrl = url; screen = "Browser";
        addTabRecord(name, url); render();
        log("Opened " + name + " in the in-app browser.");
    }

    private void addTabRecord(String name, String url) {
        JSONArray tabs = data.optJSONArray("tabs");
        if (tabs == null) { tabs = new JSONArray(); try { data.put("tabs", tabs); } catch (Exception ignored) {} }
        for (int i=0;i<tabs.length();i++) {
            JSONObject row=tabs.optJSONObject(i);
            if (row!=null && url.equalsIgnoreCase(row.optString("url"))) {
                try { data.put("activeTabUrl", url); } catch (Exception ignored) {}
                persist(); return;
            }
        }
        if (tabs.length() >= MAX_SITES) { toast("The 30-tab limit is reached. Close a tab first."); return; }
        JSONObject row=new JSONObject();
        try { row.put("name",name); row.put("url",url); tabs.put(row); data.put("activeTabUrl",url); } catch (Exception ignored) {}
        persist();
    }

    private void prepareAllTabs() {
        JSONArray tabs=new JSONArray(); JSONArray sites=data.optJSONArray("sites");
        for(int i=0;sites!=null && i<sites.length() && i<MAX_SITES;i++) {
            JSONObject site=sites.optJSONObject(i);
            if(site==null || !isSafeHttps(site.optString("url"))) continue;
            JSONObject row=new JSONObject();
            try { row.put("name",site.optString("name")); row.put("url",site.optString("url")); tabs.put(row); } catch(Exception ignored) {}
        }
        try {
            data.put("tabs",tabs);
            if(tabs.length()>0){currentSiteName=tabs.optJSONObject(0).optString("name");currentSiteUrl=tabs.optJSONObject(0).optString("url");data.put("activeTabUrl",currentSiteUrl);}
        } catch(Exception ignored){}
        persist();
        toast("Prepared " + tabs.length() + " tab entries. Pages load when selected to protect phone memory.");
        if(tabs.length()>0){screen="Browser";render();}
    }

    private void showTabStrip() {
        JSONArray tabs=data.optJSONArray("tabs");
        if(tabs==null || tabs.length()==0) return;
        android.widget.HorizontalScrollView strip=new android.widget.HorizontalScrollView(this);
        LinearLayout items=new LinearLayout(this); items.setOrientation(LinearLayout.HORIZONTAL);
        for(int i=0;i<tabs.length();i++) {
            JSONObject row=tabs.optJSONObject(i); if(row==null) continue;
            String name=row.optString("name"), url=row.optString("url");
            Button tab=button(name, url.equals(currentSiteUrl)?PURPLE:PANEL); tab.setTextSize(11);
            LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-2,dp(42)); lp.rightMargin=dp(6);
            items.addView(tab,lp); tab.setOnClickListener(v->selectTab(name,url));
            tab.setOnLongClickListener(v->{closeTab(url);return true;});
        }
        strip.addView(items); LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(8);body.addView(strip,lp);
    }

    private void selectTab(String name,String url) {
        if(!isSafeHttps(url)) { toast("This tab URL is not permitted."); return; }
        currentSiteName=name;currentSiteUrl=url;screen="Browser";
        try { data.put("activeTabUrl",url); } catch(Exception ignored) {}
        persist();render();
    }

    private void closeTab(String url) {
        JSONArray tabs=data.optJSONArray("tabs");
        for(int i=tabs.length()-1;i>=0;i--) if(url.equals(tabs.optJSONObject(i).optString("url"))) tabs.remove(i);
        if(url.equals(currentSiteUrl)) {
            if(tabs.length()>0) selectTab(tabs.optJSONObject(0).optString("name"),tabs.optJSONObject(0).optString("url"));
            else {screen="Sites";render();}
        } else {persist();render();}
    }

    private void showBrowser() {
        heading(currentSiteName, "Signed-in sessions belong to you. Review every page and suggestion.");
        showTabStrip();
        action("Arrow cursor: previous field", () -> moveVirtualArrow(ArrowVirtualCursor.PREVIOUS_JS, "Previous field"), PANEL);
        action("Arrow cursor: next field", () -> moveVirtualArrow(ArrowVirtualCursor.NEXT_JS, "Next field"), PANEL);
        action("Focus highlighted field", () -> moveVirtualArrow(ArrowVirtualCursor.FOCUS_JS, "Focus field"), PURPLE);
        action("Analyse page with Arrow", () -> analysePage(), GREEN);
        action("Back to site directory", () -> { screen = "Sites"; render(); }, PANEL);
        if (browser == null) {
            browser = new WebView(this);
            browser.setBackgroundColor(Color.WHITE);
            browser.getSettings().setJavaScriptEnabled(true);
            browser.getSettings().setDomStorageEnabled(true);
            browser.getSettings().setAllowFileAccess(false);
            browser.getSettings().setAllowContentAccess(false);
            browser.getSettings().setSupportMultipleWindows(false);
            if (Build.VERSION.SDK_INT >= 21) browser.getSettings().setMixedContentMode(android.webkit.WebSettings.MIXED_CONTENT_NEVER_ALLOW);
            if (Build.VERSION.SDK_INT >= 26) browser.getSettings().setSafeBrowsingEnabled(true);
            browser.setWebChromeClient(new WebChromeClient());
            browser.setWebViewClient(new WebViewClient() {
                @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                    Uri uri = request.getUrl();
                    return !isSafeHttps(uri.toString());
                }
                @Override public void onSafeBrowsingHit(WebView view, WebResourceRequest request,
                        int threatType, SafeBrowsingResponse response) {
                    if (Build.VERSION.SDK_INT >= 27) response.backToSafety(true);
                    else super.onSafeBrowsingHit(view, request, threatType, response);
                }
                @Override public void onPageFinished(WebView view, String url) {
                    super.onPageFinished(view, url);
                    view.evaluateJavascript(ArrowVirtualCursor.INIT_JS, null);
                }
            });
            browser.loadUrl(currentSiteUrl);
        } else if (!currentSiteUrl.equals(browser.getUrl())) {
            browser.loadUrl(currentSiteUrl);
        }
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, dp(530));
        lp.topMargin = dp(12);
        body.addView(browser, lp);
    }

    private boolean isSafeHttps(String raw) {
        return SitePolicy.isSafeHttps(raw);
    }

    private void analysePage() {
        if (browser == null) { toast("Open a site first."); return; }
        String js = "(function(){const body=(document.body?.innerText||'').slice(0,20000);"
            + "const low=body.toLowerCase();if(/captcha|recaptcha|hcaptcha|verify you are human|security challenge/.test(low))return JSON.stringify({blocked:true,reason:'Verification challenge detected. Arrow stopped.'});"
            + "const vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e),t=(e.type||'').toLowerCase();"
            + "return r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden'&&!e.disabled"
            + "&&!['hidden','password','submit','button','reset','file','image'].includes(t);};"
            + "const es=Array.from(document.querySelectorAll('input,select,textarea')).filter(vis).slice(0,120);"
            + "return JSON.stringify({blocked:false,fields:es.map((e,i)=>{const g=e.closest('fieldset,[data-question],.question,.survey-question,[role=group]');"
            + "const labels=Array.from(e.labels||[]).map(x=>x.innerText||'').join(' ');"
            + "const q=[g?.querySelector('legend')?.innerText||'',labels,e.getAttribute('aria-label')||'',e.placeholder||'',e.name||''].filter(Boolean).join(' ').replace(/\\\\s+/g,' ').trim();"
            + "const c=(g?.innerText||e.parentElement?.innerText||'').replace(/\\\\s+/g,' ').trim().slice(0,800);"
            + "const options=e.tagName==='SELECT'?Array.from(e.options).map(o=>o.text||'').filter(Boolean):[];"
            + "return {index:i,label:q||('Field '+(i+1)),context:c,options:options};})});})()";
        browser.evaluateJavascript(js, raw -> {
            try {
                Object parsed = new JSONTokener(raw).nextValue();
                JSONObject result = parsed instanceof String ? new JSONObject((String) parsed) : (JSONObject) parsed;
                if (result.optBoolean("blocked")) {
                    lastSuggestions = new JSONArray();
                    toast(result.optString("reason"));
                    log("Arrow stopped at verification.");
                    return;
                }
                JSONArray fields = result.optJSONArray("fields");
                JSONObject profile = data.optJSONObject("profile");
                JSONArray suggestions = new JSONArray();
                JSONArray aiCandidates = new JSONArray();
                StringBuilder report = new StringBuilder();
                int deterministicMatches = 0;
                for (int i = 0; fields != null && i < fields.length(); i++) {
                    JSONObject field = fields.optJSONObject(i);
                    if (field == null) continue;
                    ArrowClassifier.Result decision = ArrowClassifier.classify(
                            field.optString("label"), field.optString("context"), profile);
                    report.append("Field ").append(i + 1).append(": ").append(decision.category)
                            .append(" — ").append(decision.reason).append("\\n");
                    if ("factual_profile".equals(decision.category)) {
                        JSONObject suggestion = new JSONObject();
                        suggestion.put("index", field.optInt("index", i));
                        suggestion.put("label", field.optString("label"));
                        suggestion.put("value", decision.value);
                        suggestion.put("profile_key", decision.key);
                        suggestion.put("source", "rules");
                        suggestions.put(suggestion);
                        deterministicMatches++;
                    } else if ("unknown".equals(decision.category) ||
                            "factual_profile_missing".equals(decision.category)) {
                        aiCandidates.put(field);
                    }
                }

                final int rulesCount = deterministicMatches;
                if (localArrowModel.isLoaded() && aiCandidates.length() > 0) {
                    final JSONArray originalFields = fields;
                    final JSONArray deterministic = suggestions;
                    final String baseReport = report.toString();
                    arrowWorker.execute(() -> {
                        try {
                            String prompt = ArrowModelResponseParser.buildPrompt(aiCandidates, profile);
                            String answer = localArrowModel.classify(prompt);
                            JSONArray aiSuggestions = ArrowModelResponseParser.parseSuggestions(
                                    answer, aiCandidates, profile);
                            JSONArray combined = mergeSuggestions(deterministic, aiSuggestions);
                            runOnUiThread(() -> showArrowAnalysis(
                                    originalFields == null ? 0 : originalFields.length(),
                                    combined, rulesCount, aiSuggestions.length(),
                                    baseReport));
                        } catch (Exception failure) {
                            runOnUiThread(() -> {
                                toast("Local Arrow AI could not analyse this page. Rule-based results are still available.");
                                showArrowAnalysis(fields == null ? 0 : fields.length(),
                                        deterministic, rulesCount, 0, baseReport);
                            });
                        }
                    });
                } else {
                    showArrowAnalysis(fields == null ? 0 : fields.length(),
                            suggestions, rulesCount, 0, report.toString());
                }
            } catch (Exception e) {
                toast("Could not analyse this page. Try again.");
            }
        });
    }

    private JSONArray mergeSuggestions(JSONArray first, JSONArray second) {
        JSONArray merged = new JSONArray();
        java.util.HashSet<Integer> seen = new java.util.HashSet<>();
        for (int i = 0; first != null && i < first.length(); i++) {
            JSONObject row = first.optJSONObject(i);
            if (row == null) continue;
            int index = row.optInt("index", -1);
            if (index >= 0 && seen.add(index)) merged.put(row);
        }
        for (int i = 0; second != null && i < second.length(); i++) {
            JSONObject row = second.optJSONObject(i);
            if (row == null) continue;
            int index = row.optInt("index", -1);
            if (index >= 0 && seen.add(index)) merged.put(row);
        }
        return merged;
    }

    private void showArrowAnalysis(int fieldCount, JSONArray suggestions,
                                   int deterministicMatches, int aiMatches, String report) {
        lastSuggestions = suggestions == null ? new JSONArray() : suggestions;
        StringBuilder message = new StringBuilder();
        message.append("Analysed ").append(fieldCount).append(" visible fields.\\n")
                .append("Factual profile matches: ").append(lastSuggestions.length()).append("\\n")
                .append("Built-in matches: ").append(deterministicMatches)
                .append(" • Local AI matches: ").append(aiMatches).append("\\n\\n")
                .append(report == null ? "" : report);
        for (int i = 0; i < lastSuggestions.length(); i++) {
            JSONObject row = lastSuggestions.optJSONObject(i);
            if (row != null) {
                message.append("\\nSuggested: ").append(row.optString("label"))
                        .append(" → ").append(row.optString("value"))
                        .append(" [").append(row.optString("source", "rules")).append("]");
            }
        }
        AlertDialog.Builder dialog = new AlertDialog.Builder(this)
                .setTitle("Arrow analysis")
                .setMessage(message.toString())
                .setPositiveButton("Done", null);
        if (lastSuggestions.length() > 0) {
            dialog.setNeutralButton("Review & fill matches", (d, w) -> confirmFill());
        }
        dialog.show();
        log("Arrow analysed visible page fields; built-in " + deterministicMatches +
                ", local AI " + aiMatches + " factual match(es).");
    }

    private void moveVirtualArrow(String javascript, String actionName) {
        if (browser == null) {
            toast("Open a survey page first.");
            return;
        }
        browser.evaluateJavascript(ArrowVirtualCursor.INIT_JS, ignored ->
                browser.evaluateJavascript(javascript, result -> {
                    if (result == null || result.contains("not-ready") || result.contains("no-visible-fields")) {
                        toast("No visible form field is available for the Arrow cursor.");
                    } else if (result.contains("focused")) {
                        toast("Highlighted field focused. No answer was entered.");
                    } else {
                        toast("Arrow cursor: " + actionName + " (" + result.replace("\\\"", "") + ")");
                    }
                }));
    }

    private void manageLocalArrowModel() {
        if (ArrowModelInstaller.isInstalled(this)) {
            loadLocalArrowModel();
            return;
        }
        new AlertDialog.Builder(this)
                .setTitle("Download on-device Arrow AI?")
                .setMessage("This optional model is approximately 143 MB. It is downloaded over HTTPS and stored in AURIXOSE's private app storage. Its analysis runs on this phone; no profile values are sent to a cloud service. You can continue using built-in Arrow rules without it.")
                .setNegativeButton("Not now", null)
                .setPositiveButton("Download model", (dialog, which) -> downloadLocalArrowModel())
                .show();
    }

    private void downloadLocalArrowModel() {
        android.os.StatFs stat = new android.os.StatFs(getFilesDir().getAbsolutePath());
        long available = stat.getAvailableBytes();
        if (available < 200L * 1024L * 1024L) {
            toast("At least 200 MB of free device storage is recommended for the model.");
            return;
        }
        ProgressDialog progress = new ProgressDialog(this);
        progress.setTitle("Downloading Arrow AI");
        progress.setMessage("Preparing on-device model...");
        progress.setProgressStyle(ProgressDialog.STYLE_HORIZONTAL);
        progress.setMax(100);
        progress.setProgress(0);
        progress.setCancelable(false);
        progress.show();

        new Thread(() -> {
            try {
                File file = ArrowModelInstaller.download(this, (downloaded, total) -> {
                    int percent = total > 0 ? (int) Math.min(100, downloaded * 100L / total) : 0;
                    runOnUiThread(() -> {
                        progress.setProgress(percent);
                        progress.setMessage("Downloaded " + (downloaded / (1024 * 1024)) +
                                " MB of " + (total > 0 ? total / (1024 * 1024) : 143) + " MB");
                    });
                });
                runOnUiThread(() -> {
                    progress.dismiss();
                    new AlertDialog.Builder(this)
                            .setTitle("Arrow AI downloaded")
                            .setMessage("The model is saved locally. Load it now? Loading may take several seconds and uses device memory.")
                            .setNegativeButton("Later", null)
                            .setPositiveButton("Load model", (d, w) -> loadLocalArrowModel())
                            .show();
                });
            } catch (Exception failure) {
                runOnUiThread(() -> {
                    progress.dismiss();
                    toast("Model download failed: " + failure.getMessage());
                });
            }
        }, "AURIXOSE-Model-Download").start();
    }

    private void loadLocalArrowModel() {
        if (!ArrowModelInstaller.isInstalled(this)) {
            toast("Download the optional on-device Arrow model first.");
            return;
        }
        ProgressDialog progress = new ProgressDialog(this);
        progress.setTitle("Loading local Arrow AI");
        progress.setMessage("Preparing the model on this device...");
        progress.setCancelable(false);
        progress.show();
        arrowWorker.execute(() -> {
            try {
                localArrowModel.initialize(ArrowModelInstaller.modelFile(this).getAbsolutePath(),
                        getCacheDir().getAbsolutePath());
                runOnUiThread(() -> {
                    progress.dismiss();
                    toast("Local Arrow AI is loaded. Questions are analysed on this phone.");
                });
            } catch (Exception failure) {
                runOnUiThread(() -> {
                    progress.dismiss();
                    toast("Could not load local model. Built-in Arrow rules remain available.");
                });
            }
        });
    }

    private void confirmFill() {
        if (lastSuggestions.length() == 0) return;
        StringBuilder s = new StringBuilder("Check these values before applying:\n\n");
        for (int i=0;i<lastSuggestions.length();i++) {
            JSONObject row = lastSuggestions.optJSONObject(i);
            s.append(row.optString("label")).append("\n→ ").append(row.optString("value")).append("\n\n");
        }
        new AlertDialog.Builder(this).setTitle("Confirm factual suggestions")
                .setMessage(s.toString())
                .setNegativeButton("Cancel", null)
                .setPositiveButton("Apply selected facts", (d,w) -> applySuggestions())
                .show();
    }

    private void applySuggestions() {
        if (browser == null || lastSuggestions.length() == 0) return;
        String payload = JSONObject.quote(lastSuggestions.toString());
        String js = "(function(){const rows=JSON.parse(" + payload + ");"
            + "const vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden'&&!e.disabled;};"
            + "const es=Array.from(document.querySelectorAll('input,select,textarea')).filter(vis).slice(0,120);let n=0;"
            + "for(const row of rows){const e=es[row.index];if(!e)continue;const v=String(row.value||'');"
            + "if(e.tagName==='SELECT'){const o=Array.from(e.options).find(x=>x.text.trim().toLowerCase()===v.trim().toLowerCase()||x.value.trim().toLowerCase()===v.trim().toLowerCase());if(o){e.value=o.value;n++;}}"
            + "else if(e.tagName==='TEXTAREA'||['text','email','number','tel','search'].includes((e.type||'text').toLowerCase())){e.value=v;n++;}"
            + "else continue;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));}"
            + "return n;})()";
        browser.evaluateJavascript(js, raw -> {
            toast("Arrow applied " + raw + " factual suggestion(s). Please review the page. No form was submitted.");
            log("User-confirmed Arrow factual fill; manual review required.");
        });
    }

    private void showArrow() {
        heading("Arrow Assist", "A separate software cursor and optional on-device AI.");
        card("Software cursor", "Arrow has its own highlighted pointer inside the browser. It can move between visible fields and focus one without moving your phone's system pointer, clicking, typing or submitting.");
        card("Local AI", localArrowModel.isLoaded()
                ? "On-device model loaded. Question context is processed locally; profile values stay private."
                : (ArrowModelInstaller.isInstalled(this)
                    ? "The model is downloaded to this phone but is not loaded yet."
                    : "Optional SmolLM2 model is not installed. Built-in factual matching still works."));
        card("Limits", "No model can guarantee understanding every question. Uncertain, personal-opinion, consent, verification and eligibility questions remain yours.");
        action("Download / load on-device AI model", () -> manageLocalArrowModel(), PURPLE);
        action("Open current browser page", () -> { if (browser == null) { screen="Sites"; render(); } else { screen="Browser"; render(); } }, PANEL);
        action("Arrow cursor: previous field", () -> { screen="Browser"; render(); body.postDelayed(() -> moveVirtualArrow(ArrowVirtualCursor.PREVIOUS_JS, "Previous field"), 250); }, PANEL);
        action("Arrow cursor: next field", () -> { screen="Browser"; render(); body.postDelayed(() -> moveVirtualArrow(ArrowVirtualCursor.NEXT_JS, "Next field"), 250); }, PANEL);
        action("Focus highlighted field", () -> { screen="Browser"; render(); body.postDelayed(() -> moveVirtualArrow(ArrowVirtualCursor.FOCUS_JS, "Focus field"), 250); }, PANEL);
        action("Analyse current page", () -> { if (browser == null) { toast("Open a site first."); screen="Sites"; render(); } else { screen="Browser"; render(); body.postDelayed(this::analysePage, 300); } }, GREEN);
    }

    private void showEarnings() {
        heading("Earnings", "Records are entered by you; original currencies remain visible.");
        action("Add earnings record", () -> addEarningDialog(), PURPLE);
        action("Export earnings CSV", () -> exportCsv(), PANEL);
        JSONArray rows = data.optJSONArray("earnings");
        double totalNgn = 0;
        for (int i=0; rows != null && i<rows.length(); i++) {
            JSONObject r = rows.optJSONObject(i);
            double amount = r.optDouble("amount", 0);
            String currency = r.optString("currency", "NGN").toUpperCase(Locale.ROOT);
            if ("NGN".equals(currency)) totalNgn += amount;
            else if ("USD".equals(currency) && data.optDouble("usdNgnRate", 0) > 0) totalNgn += amount * data.optDouble("usdNgnRate");
            LinearLayout item = new LinearLayout(this);
            item.setOrientation(LinearLayout.VERTICAL); item.setPadding(dp(12), dp(10), dp(12), dp(10)); item.setBackgroundColor(PANEL);
            item.addView(text(r.optString("provider", "Panel"), 14, TEXT, true));
            item.addView(text(currency + " " + money.format(amount) + " • " + r.optString("date", "") + " • " + r.optString("status", "Recorded"), 12, MUTED, false));
            body.addView(item, spaced());
        }
        card("NGN estimate", "₦" + money.format(totalNgn) + (data.optDouble("usdNgnRate", 0) > 0 ? " • USD converted using your saved rate" : " • NGN entries only; add a USD rate in More"));
        action("Set USD → NGN rate", () -> setRateDialog(), PANEL);
    }

    private void addEarningDialog() {
        LinearLayout f = formBox();
        EditText provider = field("Provider / panel");
        EditText amount = field("Amount");
        EditText currency = field("Currency code (e.g. USD, NGN, GBP)");
        EditText date = field("Date (YYYY-MM-DD)");
        EditText status = field("Status (pending / paid)");
        f.addView(provider); f.addView(amount); f.addView(currency); f.addView(date); f.addView(status);
        new AlertDialog.Builder(this).setTitle("Add manual earnings")
            .setView(f).setNegativeButton("Cancel", null)
            .setPositiveButton("Save", (d,w) -> {
                try {
                    double value = Double.parseDouble(amount.getText().toString().trim());
                    if (value < 0 || provider.getText().toString().trim().isEmpty()) throw new Exception();
                    JSONObject row = new JSONObject();
                    row.put("provider", provider.getText().toString().trim());
                    row.put("amount", value);
                    row.put("currency", currency.getText().toString().trim().toUpperCase(Locale.ROOT).replaceAll("[^A-Z]", ""));
                    row.put("date", date.getText().toString().trim());
                    row.put("status", status.getText().toString().trim().isEmpty() ? "Recorded" : status.getText().toString().trim());
                    data.optJSONArray("earnings").put(row); persist(); log("Added a manual earnings record."); render();
                } catch (Exception e) { toast("Enter a valid amount and provider."); }
            }).show();
    }

    private void setRateDialog() {
        EditText rate = field("NGN per 1 USD");
        rate.setInputType(android.text.InputType.TYPE_CLASS_NUMBER | android.text.InputType.TYPE_NUMBER_FLAG_DECIMAL);
        rate.setText(String.valueOf(data.optDouble("usdNgnRate", 0)));
        new AlertDialog.Builder(this).setTitle("Manual exchange rate").setMessage("Enter a current rate from a source you trust.")
            .setView(rate).setNegativeButton("Cancel", null)
            .setPositiveButton("Save", (d,w) -> {
                try { double r=Double.parseDouble(rate.getText().toString()); if(r<=0)throw new Exception(); data.put("usdNgnRate",r); persist(); render(); }
                catch(Exception e){toast("Enter a rate greater than zero.");}
            }).show();
    }

    private void exportCsv() {
        JSONArray rows = data.optJSONArray("earnings");
        StringBuilder csv = new StringBuilder("provider,amount,currency,date,status\n");
        for (int i=0; rows != null && i<rows.length(); i++) {
            JSONObject r = rows.optJSONObject(i);
            csv.append(csv(r.optString("provider"))).append(",")
               .append(r.optDouble("amount")).append(",")
               .append(csv(r.optString("currency"))).append(",")
               .append(csv(r.optString("date"))).append(",")
               .append(csv(r.optString("status"))).append("\n");
        }
        Intent send = new Intent(Intent.ACTION_SEND);
        send.setType("text/csv"); send.putExtra(Intent.EXTRA_SUBJECT, "AURIXOSE earnings");
        send.putExtra(Intent.EXTRA_TEXT, csv.toString());
        startActivity(Intent.createChooser(send, "Export earnings CSV"));
    }

    private String csv(String value) { return "\"" + value.replace("\"", "\"\"") + "\""; }

    private void showMore() {
        heading("More", "Local settings and maintenance.");
        action("Profile", () -> { screen="Profile"; render(); }, PANEL);
        action("VPN expiry manager", () -> { screen="VPN"; render(); }, PANEL);
        action("Security Center", () -> { screen="Security"; render(); }, PANEL);
        action("Activity log", () -> { screen="Activity"; render(); }, PANEL);
        action("Backup / Restore", () -> { screen="Backup"; render(); }, PANEL);
    }

    private void showProfile() {
        heading("Saved profile", "Only enter accurate details about yourself. Values are encrypted on this device.");
        JSONObject p = data.optJSONObject("profile");
        String[] keys = {"country of residence","age group","city or region","preferred language",
                "education level","employment status","industry","household size"};
        for (String key : keys) {
            String value = p.optString(key, "");
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.VERTICAL); row.setPadding(dp(12),dp(9),dp(12),dp(9)); row.setBackgroundColor(PANEL);
            row.addView(text(key, 13, MUTED, false));
            row.addView(text(value.isEmpty() ? "Not saved" : value, 15, TEXT, true));
            row.setOnClickListener(v -> editProfileValue(key, value));
            body.addView(row, spaced());
        }
        TextView note = text("Tap a field to edit it. Do not enter false age, country, employment or other personal information.", 11, MUTED, false);
        body.addView(note);
    }

    private void editProfileValue(String key, String current) {
        EditText value = field(key);
        value.setText(current);
        new AlertDialog.Builder(this).setTitle("Edit " + key).setView(value)
            .setNegativeButton("Cancel", null)
            .setNeutralButton("Clear", (d,w) -> { data.optJSONObject("profile").remove(key); persist(); render(); })
            .setPositiveButton("Save", (d,w) -> {
                try { String v=value.getText().toString().trim(); if(v.isEmpty()) data.optJSONObject("profile").remove(key); else data.optJSONObject("profile").put(key,v); persist(); log("Updated local profile field."); render(); }
                catch(Exception ignored){}
            }).show();
    }

    private void showVpn() {
        heading("VPN expiry manager", "This tracks subscriptions you enter. AURIXOSE is not a VPN provider.");
        action("Add VPN subscription", () -> addVpnDialog(), PURPLE);
        JSONArray rows = data.optJSONArray("vpn");
        long now = System.currentTimeMillis();
        for (int i=0; rows != null && i<rows.length(); i++) {
            JSONObject r = rows.optJSONObject(i);
            String expiry = r.optString("expiry", "Not set");
            LinearLayout item = new LinearLayout(this); item.setOrientation(LinearLayout.VERTICAL);
            item.setPadding(dp(12), dp(10), dp(12), dp(10)); item.setBackgroundColor(PANEL);
            item.addView(text(r.optString("name", "VPN"), 14, TEXT, true));
            item.addView(text("Expiry: " + expiry, 12, MUTED, false));
            body.addView(item, spaced());
        }
        card("Reminder", "Check expiry dates manually. Android notifications have not been enabled in this build.");
    }

    private void addVpnDialog() {
        LinearLayout f=formBox();
        EditText name=field("VPN service name"); EditText expiry=field("Expiry date (YYYY-MM-DD)");
        f.addView(name); f.addView(expiry);
        new AlertDialog.Builder(this).setTitle("Add VPN record").setView(f).setNegativeButton("Cancel",null)
            .setPositiveButton("Save",(d,w)->{
                JSONObject row=new JSONObject();
                try{row.put("name",name.getText().toString().trim());row.put("expiry",expiry.getText().toString().trim());data.optJSONArray("vpn").put(row);persist();log("Added VPN expiry record.");render();}
                catch(Exception ignored){}
            }).show();
    }

    private void showSecurity() {
        heading("Security Center", "App-level web safety controls.");
        card("HTTPS only", "Site links must use HTTPS. Local, private-network and credential-bearing URLs are rejected.");
        card("WebView protections", "Safe Browsing is enabled where supported. Mixed content, file access and content access are disabled.");
        card("Privacy", "Profile values and records are encrypted with an Android Keystore-backed AES-GCM key.");
        card("Limit", "This is not a device-wide firewall, VPN, anti-malware scanner or protection for other apps.");
    }

    private void showActivity() {
        heading("Activity", "Local actions recorded by AURIXOSE.");
        JSONArray rows=data.optJSONArray("activity");
        for(int i=rows.length()-1;i>=0;i--){
            JSONObject r=rows.optJSONObject(i);
            card(r.optString("date",""),r.optString("event",""));
        }
        if(rows.length()==0)card("No activity yet","Your actions will appear here.");
    }

    private void showBackup() {
        heading("Backup / Restore", "Backups contain personal profile and earnings data. Keep the file private.");
        action("Create encrypted-app-data backup", () -> {
            new AlertDialog.Builder(this).setTitle("Create backup?")
                .setMessage("The exported JSON contains personal information and is not encrypted after export. Save it somewhere private.")
                .setNegativeButton("Cancel",null).setPositiveButton("Continue",(d,w)->{
                    Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);
                    i.setType("application/json");i.putExtra(Intent.EXTRA_TITLE,"aurixose-backup.json");startActivityForResult(i,REQ_BACKUP);
                }).show();
        },PURPLE);
        action("Restore from JSON backup", () -> {
            Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);
            i.setType("application/json");startActivityForResult(i,REQ_RESTORE);
        },PANEL);
        action("Export earnings CSV", () -> exportCsv(), PANEL);
    }

    @Override protected void onActivityResult(int requestCode,int resultCode,Intent result) {
        super.onActivityResult(requestCode,resultCode,result);
        if(resultCode!=RESULT_OK||result==null||result.getData()==null)return;
        Uri uri=result.getData();
        try{
            if(requestCode==REQ_BACKUP){
                OutputStream out=getContentResolver().openOutputStream(uri);
                out.write(data.toString(2).getBytes(StandardCharsets.UTF_8));out.close();toast("Backup exported.");log("Exported data backup.");
            }else if(requestCode==REQ_RESTORE){
                InputStream in=getContentResolver().openInputStream(uri);
                BufferedReader reader=new BufferedReader(new InputStreamReader(in,StandardCharsets.UTF_8));
                StringBuilder b=new StringBuilder();String line;while((line=reader.readLine())!=null)b.append(line);
                reader.close();JSONObject restored=new JSONObject(b.toString());
                if(restored.optJSONArray("sites")==null||restored.optJSONArray("earnings")==null||restored.optJSONObject("profile")==null)
                    throw new JSONException("Invalid AURIXOSE backup");
                data=restored;persist();toast("Backup restored.");log("Restored data backup.");render();
            }
        }catch(Exception e){toast("Could not process that backup file.");}
    }

    private void heading(String title,String subtitle) {
        body.addView(text(title,21,TEXT,true));
        TextView sub=text(subtitle,12,MUTED,false);sub.setPadding(0,dp(4),0,dp(13));body.addView(sub);
    }
    private void card(String title,String detail) {
        LinearLayout c=new LinearLayout(this);c.setOrientation(LinearLayout.VERTICAL);
        c.setPadding(dp(13),dp(12),dp(13),dp(12));c.setBackgroundColor(PANEL);
        c.addView(text(title,14,TEXT,true));TextView d=text(detail,12,MUTED,false);d.setPadding(0,dp(5),0,0);c.addView(d);
        body.addView(c,spaced());
    }
    private void action(String label,Runnable run,int colour) {
        Button b=button(label,colour);b.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(8);
        body.addView(b,lp);b.setOnClickListener(v->run.run());
    }
    private TextView text(String value,int size,int color,boolean bold) {
        TextView t=new TextView(this);t.setText(value);t.setTextSize(size);t.setTextColor(color);
        if(bold)t.setTypeface(Typeface.DEFAULT,Typeface.BOLD);return t;
    }
    private Button button(String label,int color) {
        Button b=new Button(this);b.setText(label);b.setAllCaps(false);b.setTextColor(TEXT);
        b.setBackgroundTintList(android.content.res.ColorStateList.valueOf(color));
        b.setMinHeight(dp(42));return b;
    }
    private EditText field(String hint) {
        EditText e=new EditText(this);e.setHint(hint);e.setHintTextColor(MUTED);e.setTextColor(TEXT);
        e.setSingleLine(true);e.setPadding(dp(10),dp(7),dp(10),dp(7));
        e.setBackgroundTintList(android.content.res.ColorStateList.valueOf(PURPLE));
        return e;
    }
    private LinearLayout formBox() {
        LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(dp(16),dp(8),dp(16),dp(5));return l;
    }
    private LinearLayout.LayoutParams spaced() {
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(8);return lp;
    }
    private int dp(int value){return Math.round(value*getResources().getDisplayMetrics().density);}
    private void persist(){LocalStore.save(this,data);}
    private void log(String event) {
        JSONArray a=data.optJSONArray("activity");JSONObject row=new JSONObject();
        try{row.put("date",java.text.DateFormat.getDateTimeInstance().format(new java.util.Date()));row.put("event",event);a.put(row);
            while(a.length()>200)a.remove(0);persist();}catch(Exception ignored){}
    }
    private void toast(String message){Toast.makeText(this,message,Toast.LENGTH_LONG).show();}

    @Override public void onBackPressed() {
        if (screen.equals("Browser") && browser != null && browser.canGoBack()) { browser.goBack(); return; }
        if (screen.equals("Browser")) screen="Sites";
        else if (!screen.equals("Dashboard")) screen="More".equals(screen) ? "Dashboard" : "More";
        else { super.onBackPressed(); return; }
        render();
    }
}
