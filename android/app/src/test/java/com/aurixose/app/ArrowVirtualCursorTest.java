package com.aurixose.app;

import org.junit.Test;
import static org.junit.Assert.*;

public class ArrowVirtualCursorTest {
    @Test public void virtualCursorDoesNotTakeOverPhysicalMouse() {
        assertTrue(ArrowVirtualCursor.INIT_JS.contains("pointer-events:none"));
        assertTrue(ArrowVirtualCursor.INIT_JS.contains("window.__aurixoseVirtualArrow"));
        assertFalse(ArrowVirtualCursor.INIT_JS.contains("mousemove"));
        assertFalse(ArrowVirtualCursor.INIT_JS.contains("SetCursorPos"));
    }

    @Test public void cursorOnlyExposesNavigationAndFocus() {
        assertTrue(ArrowVirtualCursor.NEXT_JS.contains(".next()"));
        assertTrue(ArrowVirtualCursor.PREVIOUS_JS.contains(".previous()"));
        assertTrue(ArrowVirtualCursor.FOCUS_JS.contains(".focus()"));
        assertFalse(ArrowVirtualCursor.FOCUS_JS.contains("click("));
        assertFalse(ArrowVirtualCursor.FOCUS_JS.contains("submit("));
    }
}
