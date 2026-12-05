package com.aurixose.app;

import java.net.URI;
import java.util.Locale;

public final class SitePolicy {
    public static final int MAX_TABS = 30;
    private SitePolicy() {}

    public static boolean isSafeHttps(String raw) {
        try {
            URI uri = new URI(raw);
            String scheme = uri.getScheme();
            String host = uri.getHost();
            if (scheme == null || !scheme.equalsIgnoreCase("https") || host == null
                    || uri.getUserInfo() != null || (uri.getPort() != -1 && uri.getPort() != 443)) return false;
            String h = host.toLowerCase(Locale.ROOT);
            if (h.startsWith("[") && h.endsWith("]")) h = h.substring(1, h.length()-1);
            if (h.equals("localhost") || h.endsWith(".localhost") || h.endsWith(".local")
                    || h.endsWith(".internal") || h.equals("0.0.0.0") || h.equals("127.0.0.1")
                    || h.equals("::1") || h.equals("::") || h.startsWith("fe80:")
                    || h.startsWith("fc") || h.startsWith("fd") || h.startsWith("10.")
                    || h.startsWith("192.168.") || h.startsWith("169.254.")
                    || h.matches("172\\.(1[6-9]|2[0-9]|3[01])\\..*")) return false;
            return true;
        } catch (Exception e) { return false; }
    }
}
