from pathlib import Path
root = Path('source/AURIXOSE')

def replace(path, old, new):
    p = root / path
    text = p.read_text(encoding='utf-8')
    if old not in text:
        raise SystemExit(f'Missing v1.7 patch anchor: {path}: {old[:90]!r}')
    p.write_text(text.replace(old, new, 1), encoding='utf-8')

native_cursor = r'''
class DesktopCursorController:
    """Moves the real Windows mouse pointer to a visible browser field.

    This is an explicit, user-triggered assistive action. It does not click,
    press keys, hide the user's cursor, or submit anything.
    """

    @staticmethod
    def screen_point(bounds: dict, metrics: dict) -> tuple[int, int]:
        dpr = max(0.5, min(float(metrics.get("devicePixelRatio", 1) or 1), 4.0))
        chrome_top = max(0.0, float(metrics.get("outerHeight", 0)) - float(metrics.get("innerHeight", 0)))
        x = float(metrics.get("screenX", 0)) + float(bounds["x"]) + float(bounds["width"]) / 2
        y = float(metrics.get("screenY", 0)) + chrome_top + float(bounds["y"]) + float(bounds["height"]) / 2
        return round(x * dpr), round(y * dpr)

    @classmethod
    def move_to(cls, page, locator) -> bool:
        bounds = locator.bounding_box()
        if not bounds or bounds.get("width", 0) <= 0 or bounds.get("height", 0) <= 0:
            return False
        page.bring_to_front()
        metrics = page.evaluate("""() => ({screenX:window.screenX,screenY:window.screenY,
          outerHeight:window.outerHeight,innerHeight:window.innerHeight,devicePixelRatio:window.devicePixelRatio})""")
        x, y = cls.screen_point(bounds, metrics)
        if __import__("os").name == "nt":
            import ctypes
            if not ctypes.windll.user32.SetCursorPos(x, y):
                return False
        else:
            page.mouse.move(bounds["x"] + bounds["width"] / 2,
                            bounds["y"] + bounds["height"] / 2, steps=10)
        return True


'''
anchor = 'def find_edge_executable() -> str | None:\n'
replace('aurixose/automation.py', anchor, native_cursor + anchor)
old = '''        def move_pointer(locator):
            try:
                bounds = locator.bounding_box()
                if not bounds: return
                x = bounds["x"] + max(2, min(bounds["width"] / 2, bounds["width"] - 2))
                y = bounds["y"] + max(2, min(bounds["height"] / 2, bounds["height"] - 2))
                page.mouse.move(x, y, steps=10)
            except Exception:
                pass
'''
new = '''        def move_pointer(locator):
            try:
                DesktopCursorController.move_to(page, locator)
            except Exception:
                # Filling remains available if native pointer positioning is unsupported.
                pass
'''
replace('aurixose/automation.py', old, new)
replace('aurixose/automation.py', '"""Fill only saved respondent facts; submit only a fully matched safe form."""', '"""Fill only saved respondent facts; submission is always manual."""')
replace('aurixose/automation.py', 'self._status("AI Arrow filled only factual profile matches. Submission is left to you after review and eligibility checks.")', 'self._status("AI Arrow moved the Windows pointer to matching fields and filled factual profile matches. Review everything. Submission is left to you.")')
replace('aurixose/main.py', 'APP_VERSION = "1.6.0"', 'APP_VERSION = "1.7.0"')
replace('aurixose/main.py', 'Your visible AI Arrow Agent analyses the current page and matches factual details you saved.', 'The Arrow Agent analyses visible fields and can move the real Windows pointer to factual matches.')
replace('aurixose/main.py', 'AURIXOSE opens a separate Edge profile. The purple Arrow Agent analyses visible form fields and can fill clear factual profile matches.', 'The Arrow Agent analyses visible form fields and can move the real Windows pointer to clear factual profile matches.')
replace('aurixose/main.py', 'The Arrow Agent will move its purple pointer to visible fields and fill only clear factual matches from your saved profile.', 'The Arrow Agent will move the Windows mouse pointer to visible fields and fill only clear factual matches from your saved profile.')
(root / 'VERSION.txt').write_text('1.7.0\n', encoding='utf-8')
