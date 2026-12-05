package com.aurixose.app;

import org.json.JSONObject;
import java.util.Iterator;
import java.util.Locale;

public final class ArrowClassifier {
    private ArrowClassifier() {}

    public static final class Result {
        public final String category;
        public final String key;
        public final String value;
        public final String reason;
        Result(String category, String key, String value, String reason) {
            this.category = category; this.key = key; this.value = value; this.reason = reason;
        }
    }

    private static String norm(String value) {
        return value == null ? "" : value.toLowerCase(Locale.ROOT)
                .replaceAll("[^a-z0-9]+", " ").trim().replaceAll("\\s+", " ");
    }

    private static boolean has(String text, String... terms) {
        for (String term : terms) if (text.contains(norm(term))) return true;
        return false;
    }

    public static Result classify(String question, String context, JSONObject profile) {
        String q = norm((question == null ? "" : question) + " " + (context == null ? "" : context));
        if (has(q, "captcha", "recaptcha", "hcaptcha", "verify you are human",
                "security challenge", "verification code", "one time password", "confirm your identity")) {
            return new Result("verification", null, null, "Verification must be completed by you. Arrow stopped.");
        }
        if (has(q, "consent", "agree to participate", "accept the terms", "privacy policy",
                "terms and conditions", "i have read and agree", "i consent")) {
            return new Result("consent", null, null, "Read the notice and make the consent decision yourself.");
        }
        if (has(q, "in your opinion", "what do you think", "how do you feel", "describe your",
                "tell us about", "in your own words", "your experience", "how satisfied",
                "which brand do you prefer", "how often do you", "would you buy")) {
            return new Result("subjective", null, null, "This asks about your own opinion, behaviour or experience.");
        }

        String[][] aliases = {
            {"country of residence", "country of residence", "country you live", "country do you live", "what country do you live", "which country do you live",
                    "current country", "where do you live", "country you reside"},
            {"age group", "age group", "age range", "age bracket", "how old are you", "select your age"},
            {"city or region", "city", "city or town", "state of residence", "region", "state or province"},
            {"preferred language", "preferred language", "primary language", "language you speak"},
            {"education level", "education level", "highest education", "highest qualification"},
            {"employment status", "employment status", "work status", "are you employed"},
            {"industry", "industry", "business sector", "industry you work in"},
            {"household size", "household size", "people in your household", "number of people in your household"}
        };
        for (String[] group : aliases) {
            boolean match = false;
            for (int i=1; i<group.length; i++) if (q.contains(norm(group[i]))) { match = true; break; }
            if (!match) continue;
            String key = group[0];
            String value = profile.optString(key, "").trim();
            if (value.isEmpty()) return new Result("factual_profile_missing", key, null,
                    "This factual field has no matching value in your saved profile.");
            return new Result("factual_profile", key, value,
                    "Matched to a factual value saved on this device. Review before applying.");
        }
        return new Result("unknown", null, null, "Not confidently understood. No answer was guessed.");
    }

    public static boolean hasOnlyFactualSuggestions(JSONObject row) {
        return "factual_profile".equals(row.optString("category", ""));
    }
}
