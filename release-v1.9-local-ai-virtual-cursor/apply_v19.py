from pathlib import Path

ROOT = Path("source/AURIXOSE")
AUTO = ROOT / "aurixose" / "automation.py"
MAIN = ROOT / "aurixose" / "main.py"

def replace_once(path: Path, old: str, new: str) -> None:
    source = path.read_text(encoding="utf-8")
    if old not in source:
        raise SystemExit(f"Missing v1.9 patch anchor in {path}: {old[:100]!r}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

virtual_script = r'''
VIRTUAL_ARROW_INIT_SCRIPT = r"""
(() => {
  if (window.__aurixoseVirtualArrow) return;
  const install = () => {
    if (!document.documentElement || document.getElementById('__aurixose_virtual_arrow')) return;
    const style = document.createElement('style');
    style.textContent = \`#__aurixose_virtual_arrow{position:fixed;z-index:2147483647;pointer-events:none;
      display:none;align-items:center;gap:5px;padding:6px 9px;border-radius:9px;
      background:#7c3aed;color:#fff;font:700 12px Segoe UI,Arial,sans-serif;
      border:2px solid #fff;box-shadow:0 3px 12px rgba(0,0,0,.55);transform:translate(-8px,-72%)}
      .__aurixose_virtual_target{outline:3px solid #a78bfa!important;outline-offset:3px!important}\`;
    document.documentElement.appendChild(style);
    const cursor = document.createElement('div');
    cursor.id = '__aurixose_virtual_arrow';
    cursor.setAttribute('aria-hidden', 'true');
    cursor.textContent = '➤ ARROW';
    document.documentElement.appendChild(cursor);
    let active = null;
    let activeIndex = -1;
    const targets = () => Array.from(document.querySelectorAll('input,select,textarea,[contenteditable="true"]')).filter(el => {
      const r = el.getBoundingClientRect(), css = getComputedStyle(el), type = (el.type || '').toLowerCase();
      return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth
        && css.display !== 'none' && css.visibility !== 'hidden' && !el.disabled
        && !['hidden','password','submit','button','reset','file','image'].includes(type);
    });
    const place = () => {
      if (!active || !active.isConnected) { cursor.style.display = 'none'; return false; }
      const r = active.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0) { cursor.style.display = 'none'; return false; }
      cursor.style.left = Math.max(4, Math.min(innerWidth - 145, r.left)) + 'px';
      cursor.style.top = Math.max(26, Math.min(innerHeight - 8, r.top)) + 'px';
      cursor.style.display = 'inline-flex';
      return true;
    };
    const show = (el, index, total) => {
      if (active) active.classList.remove('__aurixose_virtual_target');
      active = el;
      activeIndex = index;
      if (!active) { cursor.style.display = 'none'; return 'no-visible-fields'; }
      active.classList.add('__aurixose_virtual_target');
      cursor.textContent = '➤ ARROW ' + (index + 1) + '/' + total;
      place();
      return 'field-' + (index + 1);
    };
    const move = step => {
      const list = targets();
      if (!list.length) return show(null, -1, 0);
      if (active && !list.includes(active)) activeIndex = -1;
      if (activeIndex < 0) activeIndex = step < 0 ? list.length - 1 : 0;
      else if (step !== 0) activeIndex = (activeIndex + step + list.length) % list.length;
      return show(list[activeIndex], activeIndex, list.length);
    };
    window.__aurixoseVirtualArrow = {
      next: () => move(1),
      previous: () => move(-1),
      refresh: () => move(0),
      moveToElement: el => {
        const list = targets();
        const index = list.indexOf(el);
        return index < 0 ? 'field-not-visible' : show(el, index, list.length);
      },
      focus: () => {
        if (!active || !active.isConnected) return 'no-selection';
        try { active.focus({preventScroll:true}); } catch (_) { active.focus(); }
        place();
        return 'focused';
      },
      clear: () => { if (active) active.classList.remove('__aurixose_virtual_target'); active = null; activeIndex = -1; cursor.style.display = 'none'; return 'cleared'; },
      currentIndex: () => activeIndex
    };
    addEventListener('scroll', place, true);
    addEventListener('resize', place);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', install, {once:true});
  else install();
})();
"""
'''

if "VIRTUAL_ARROW_INIT_SCRIPT = " not in AUTO.read_text(encoding="utf-8"):
    anchor = "\n\ndef validate_browser_url(url: str) -> str:\n"
    replace_once(AUTO, anchor, "\n\n" + virtual_script + "def validate_browser_url(url: str) -> str:\n")

source = AUTO.read_text(encoding="utf-8")
start = source.index("class DesktopCursorController:")
end = source.index("\n\ndef find_edge_executable()", start)
new_controller = r'''class VirtualArrowCursorController:
    """Moves AURIXOSE's independent browser cursor without moving the OS pointer."""

    @staticmethod
    def move_to(page, locator) -> bool:
        try:
            result = locator.evaluate("""el => {
              const arrow = window.__aurixoseVirtualArrow;
              return arrow ? arrow.moveToElement(el) : 'not-ready';
            }""")
            return bool(result and result not in {'not-ready', 'field-not-visible', 'no-visible-fields'})
        except Exception:
            return False

    @staticmethod
    def move(page, direction: str, focus: bool = False) -> str:
        commands = {'next': 'next', 'previous': 'previous', 'focus': 'focus', 'clear': 'clear'}
        command = 'focus' if focus else commands.get(direction, 'next')
        return page.evaluate("""command => {
          const arrow = window.__aurixoseVirtualArrow;
          return arrow ? arrow[command]() : 'not-ready';
        }""", command)


class DesktopCursorController:
    """Legacy name retained for compatibility; movement is now browser-only."""

    @staticmethod
    def screen_point(bounds: dict, metrics: dict) -> tuple[int, int]:
        # Compatibility helper for diagnostics only. Never used to move the OS pointer.
        dpr = max(0.5, min(float(metrics.get("devicePixelRatio", 1) or 1), 4.0))
        chrome_top = max(0.0, float(metrics.get("outerHeight", 0)) - float(metrics.get("innerHeight", 0)))
        x = float(metrics.get("screenX", 0)) + float(bounds["x"]) + float(bounds["width"]) / 2
        y = float(metrics.get("screenY", 0)) + chrome_top + float(bounds["y"]) + float(bounds["height"]) / 2
        return round(x * dpr), round(y * dpr)

    @classmethod
    def move_to(cls, page, locator) -> bool:
        return VirtualArrowCursorController.move_to(page, locator)
'''
AUTO.write_text(source[:start] + new_controller + source[end:], encoding="utf-8")

source = AUTO.read_text(encoding="utf-8")
source = source.replace(
    "        self._context.add_init_script(CURSOR_INIT_SCRIPT)\n",
    "        self._context.add_init_script(CURSOR_INIT_SCRIPT)\n        self._context.add_init_script(VIRTUAL_ARROW_INIT_SCRIPT)\n",
    1,
)
source = source.replace(
    "            try: page.evaluate(CURSOR_INIT_SCRIPT)\n            except Exception: pass\n",
    "            try: page.evaluate(CURSOR_INIT_SCRIPT); page.evaluate(VIRTUAL_ARROW_INIT_SCRIPT)\n            except Exception: pass\n",
    1,
)
source = source.replace(
    "                        try: page.evaluate(CURSOR_INIT_SCRIPT)\n                        except Exception: pass\n",
    "                        try: page.evaluate(CURSOR_INIT_SCRIPT); page.evaluate(VIRTUAL_ARROW_INIT_SCRIPT)\n                        except Exception: pass\n",
)
source = source.replace(
    "        try: page.evaluate(CURSOR_INIT_SCRIPT)\n        except Exception: pass\n",
    "        try: page.evaluate(CURSOR_INIT_SCRIPT); page.evaluate(VIRTUAL_ARROW_INIT_SCRIPT)\n        except Exception: pass\n",
)

old = '    def apply_agent_profile(self, profile: dict[str, str]):\n        self.start(); self._commands.put(("agent_fill", dict(profile)))\n'
new = old + '\n    def move_virtual_arrow(self, direction: str = "next", focus: bool = False):\n        self.start(); self._commands.put(("virtual_arrow", (direction, bool(focus))))\n'
if old in source and "def move_virtual_arrow" not in source:
    source = source.replace(old, new, 1)

source = source.replace('"analyze_page", "agent_fill"}', '"analyze_page", "agent_fill", "virtual_arrow"}', 1)
old = '                elif action == "agent_fill":\n                    self._agent_apply_profile(payload)\n'
new = old + '                elif action == "virtual_arrow":\n                    self._move_virtual_arrow(payload[0], payload[1])\n'
if old in source and "self._move_virtual_arrow(payload[0]" not in source:
    source = source.replace(old, new, 1)

anchor = '    def _analyze_current_page(self, profile: dict[str,str]):\n'
method = '''    def _move_virtual_arrow(self, direction: str, focus: bool = False):
        page = self._current_page()
        if page is None:
            self._status("Open a page in the dedicated Edge window first.")
            return
        try:
            page.evaluate(VIRTUAL_ARROW_INIT_SCRIPT)
            result = VirtualArrowCursorController.move(page, direction, focus)
            messages = {
                "not-ready": "Arrow cursor is not available on this page yet.",
                "no-visible-fields": "No visible form fields are available for the Arrow cursor.",
                "no-selection": "Move Arrow to a field before focusing it.",
                "focused": "Software Arrow focused the highlighted field. No answer was entered.",
                "cleared": "Software Arrow cursor hidden."
            }
            self._status(messages.get(result, f"Software Arrow cursor: {result}. The physical mouse remains independent."))
        except Exception as exc:
            self._status(f"Software Arrow cursor could not move: {str(exc)[:140]}")

'''
if anchor in source and "def _move_virtual_arrow(" not in source:
    source = source.replace(anchor, method + anchor, 1)

source = source.replace("                DesktopCursorController.move_to(page, locator)",
                        "                VirtualArrowCursorController.move_to(page, locator)", 1)

# Starting a survey is always a user action. Keep the helper for compatibility.
start = source.index("    def _begin_survey_if_clear(self, page) -> bool:")
end = source.index("\n    def _run_survey_queue(", start)
source = source[:start] + '''    def _begin_survey_if_clear(self, page) -> bool:
        """Never start a provider survey automatically; leave the decision to the user."""
        self._status("Open or start the provider survey yourself after checking its eligibility and rules.")
        return False
''' + source[end:]
AUTO.write_text(source, encoding="utf-8")

main = MAIN.read_text(encoding="utf-8")
main = main.replace('APP_VERSION = "1.8.0"', 'APP_VERSION = "1.9.0"', 1)
main = main.replace(
    "The Arrow Agent analyses visible fields and can move the real Windows pointer to factual matches.",
    "Arrow analyses visible fields and has an independent software cursor inside the browser.", 1
)
main = main.replace(
    "The Arrow Agent analyses visible form fields and can move the real Windows pointer to factual profile matches.",
    "Arrow analyses question context and choices, then can move its own software cursor between visible fields.", 1
)
main = main.replace(
    '        self.button(actions, "AI Arrow: analyse page", self.analyze_with_arrow, PURPLE).pack(side="left", padx=4)\n',
    '        self.button(actions, "Arrow cursor: previous", lambda: self.move_arrow_cursor("previous"), BLUE).pack(side="left", padx=4)\n'
    '        self.button(actions, "Arrow cursor: next", lambda: self.move_arrow_cursor("next"), BLUE).pack(side="left", padx=4)\n'
    '        self.button(actions, "Focus Arrow field", lambda: self.move_arrow_cursor("focus", True), PURPLE).pack(side="left", padx=4)\n'
    '        self.button(actions, "AI Arrow: analyse page", self.analyze_with_arrow, PURPLE).pack(side="left", padx=4)\n',
    1
)
main = main.replace(
    "The Arrow Agent will move the Windows mouse pointer to visible fields and fill only clear factual matches from your saved profile.",
    "The Arrow software cursor will highlight fields inside the browser and fill only clear factual matches from your saved profile.", 1
)
anchor = '    def analyze_with_arrow(self):\n'
new_method = '''    def move_arrow_cursor(self, direction="next", focus=False):
        """Move the browser-contained software cursor, not the Windows system pointer."""
        self.automation_engine.move_virtual_arrow(direction, focus)

'''
if anchor in main and "def move_arrow_cursor(" not in main:
    main = main.replace(anchor, new_method + anchor, 1)
MAIN.write_text(main, encoding="utf-8")

(ROOT / "VERSION.txt").write_text("1.9.0\n", encoding="utf-8")
(ROOT / "README.md").write_text("""# AURIXOSE v1.9.0 — Windows desktop

The original AURIXOSE desktop interface is retained.

## Arrow software cursor
A separate DOM-owned software cursor is rendered inside each supported browser page. It has its own index, highlights visible form fields, and supports next, previous and focus. It does not follow or move the Windows physical mouse, issue clicks, type arbitrary text or submit forms.

## AI
The optional Windows Ollama model remains loopback-only. Its prompt contains field context and profile key names only; saved profile values stay on the computer. A suggestion must resolve to an exact saved factual value. Unknown prompts remain unknown.

## Survey workflow
AURIXOSE opens sites and analyses visible fields. You check provider rules and eligibility, start surveys yourself, review every suggested answer and submit manually only where permitted. The app does not bypass verification, eligibility or identity checks, and does not auto-submit.
""", encoding="utf-8")

test = '''import inspect
import unittest
from pathlib import Path

from aurixose.automation import (
    BrowserAutomationEngine,
    VIRTUAL_ARROW_INIT_SCRIPT,
    VirtualArrowCursorController,
)


class VirtualArrowV19Tests(unittest.TestCase):
    def test_cursor_is_a_separate_dom_overlay(self):
        self.assertIn("window.__aurixoseVirtualArrow", VIRTUAL_ARROW_INIT_SCRIPT)
        self.assertIn("pointer-events:none", VIRTUAL_ARROW_INIT_SCRIPT)
        self.assertIn("moveToElement", VIRTUAL_ARROW_INIT_SCRIPT)
        self.assertNotIn("document.addEventListener('mousemove'", VIRTUAL_ARROW_INIT_SCRIPT)

    def test_cursor_script_does_not_take_over_system_mouse(self):
        source = inspect.getsource(VirtualArrowCursorController)
        self.assertNotIn("SetCursorPos", source)
        self.assertNotIn("ctypes.windll", source)
        self.assertNotIn("page.mouse.move", source)
        auto = (Path(__file__).parent.parent / "aurixose" / "automation.py").read_text(encoding="utf-8")
        self.assertNotIn("SetCursorPos", auto)

    def test_cursor_navigation_and_focus_are_exposed(self):
        self.assertIn("next: () => move(1)", VIRTUAL_ARROW_INIT_SCRIPT)
        self.assertIn("previous: () => move(-1)", VIRTUAL_ARROW_INIT_SCRIPT)
        self.assertIn("active.focus", VIRTUAL_ARROW_INIT_SCRIPT)
        self.assertIn("pointer-events:none", VIRTUAL_ARROW_INIT_SCRIPT)

    def test_provider_survey_is_never_started_automatically(self):
        engine = BrowserAutomationEngine(profile_dir="unused")
        statuses = []
        engine.status_callback = statuses.append
        self.assertFalse(engine._begin_survey_if_clear(None))
        self.assertTrue(any("start the provider survey yourself" in s.lower() for s in statuses))


if __name__ == "__main__":
    unittest.main()
'''
(ROOT / "tests" / "test_virtual_arrow_v19.py").write_text(test, encoding="utf-8")
