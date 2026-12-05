package com.aurixose.app;

import org.junit.Test;
import static org.junit.Assert.*;

public class SitePolicyTest {
    @Test public void acceptsPublicHttps() {
        assertTrue(SitePolicy.isSafeHttps("https://example.com/path"));
        assertTrue(SitePolicy.isSafeHttps("https://sub.example.org:443"));
    }
    @Test public void rejectsPlainHttpAndDangerousSchemes() {
        assertFalse(SitePolicy.isSafeHttps("http://example.com"));
        assertFalse(SitePolicy.isSafeHttps("javascript:alert(1)"));
        assertFalse(SitePolicy.isSafeHttps("file:///etc/passwd"));
    }
    @Test public void rejectsLocalAndPrivateTargets() {
        assertFalse(SitePolicy.isSafeHttps("https://localhost"));
        assertFalse(SitePolicy.isSafeHttps("https://127.0.0.1"));
        assertFalse(SitePolicy.isSafeHttps("https://192.168.1.10"));
        assertFalse(SitePolicy.isSafeHttps("https://172.18.0.1"));
        assertFalse(SitePolicy.isSafeHttps("https://printer.local"));
    }
    @Test public void rejectsCredentialBearingAndUnexpectedPorts() {
        assertFalse(SitePolicy.isSafeHttps("https://user:pass@example.com"));
        assertFalse(SitePolicy.isSafeHttps("https://example.com:8443"));
    }
}
