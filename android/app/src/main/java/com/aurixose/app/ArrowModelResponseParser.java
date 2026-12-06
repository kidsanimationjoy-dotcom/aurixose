package com.aurixose.app;

import org.json.JSONArray;
import org.json.JSONObject;
import org.json.JSONTokener;

import java.util.Arrays;
import java.util.HashSet;
import java.util.Iterator;
import java.util.Set;

public final class ArrowModelResponseParser {
    private static final Set<String> ALLOWED_KEYS = new HashSet<>(Arrays.asList(
            "country of residence", "age group", "city or region", "preferred language",
            "education level", "employment status", "industry", "household size"
    ));

    private ArrowModelResponseParser() {}

    /**
     * Prompt contains question context and profile key names only.
     * It intentionally never serializes profile values.
     */
    public static String buildPrompt(JSONArray fields, JSONObject profile) throws Exception {
        JSONArray allowed = new JSONArray();
        Iterator<String> keys = profile.keys();
        while (keys.hasNext()) {
            String key = keys.next();
            String normalized = key.trim().toLowerCase(java.util.Locale.ROOT);
            if (ALLOWED_KEYS.contains(normalized) && !profile.optString(key, "").trim().isEmpty()) {
                allowed.put(normalized);
            }
        }

        JSONArray safeFields = new JSONArray();
        for (int i=0; fields != null && i<fields.length() && i<60; i++) {
            JSONObject field = fields.optJSONObject(i);
            if (field == null) continue;
            JSONObject item = new JSONObject();
            item.put("index", field.optInt("index", i));
            item.put("question", field.optString("label").substring(0,
                    Math.min(500, field.optString("label").length())));
            item.put("context", field.optString("context").substring(0,
                    Math.min(700, field.optString("context").length())));
            JSONArray options = field.optJSONArray("options");
            JSONArray optionCopy = new JSONArray();
            for (int j=0; options != null && j<options.length() && j<12; j++) {
                String option = options.optString(j, "");
                if (option.length() > 120) option = option.substring(0, 120);
                optionCopy.put(option);
            }
            item.put("options", optionCopy);
            safeFields.put(item);
        }

        JSONObject request = new JSONObject();
        request.put("allowed_profile_keys", allowed);
        request.put("fields", safeFields);
        return "Classify the following fields. Do not answer them. Return exactly JSON: " +
                "{\"results\":[{\"index\":0,\"category\":\"factual_profile\",\"profile_key\":\"exact key\"}]} " +
                "or category unknown. You may choose only a key listed in allowed_profile_keys. " +
                "Only classify clear factual requests about the same attribute. Unknown, opinion, " +
                "preference, behavior, personal experience, prediction, free-text, sensitive consent, " +
                "verification and eligibility questions must be unknown. Never infer a value. " +
                "The profile values are not provided. Input: " + request;
    }

    public static JSONArray parseSuggestions(String raw, JSONArray fields,
                                             JSONObject profile) {
        JSONArray suggestions = new JSONArray();
        if (raw == null || raw.trim().isEmpty()) return suggestions;
        try {
            String candidate = raw.trim();
            int start = candidate.indexOf('{');
            int end = candidate.lastIndexOf('}');
            if (start < 0 || end <= start) return suggestions;
            JSONObject root = new JSONObject(new JSONTokener(candidate.substring(start, end + 1)));
            JSONArray results = root.optJSONArray("results");
            if (results == null) return suggestions;

            for (int i=0; i<results.length(); i++) {
                JSONObject result = results.optJSONObject(i);
                if (result == null || !"factual_profile".equals(result.optString("category"))) continue;
                int index = result.optInt("index", -1);
                if (index < 0 || fields == null) continue;

                JSONObject field = findField(fields, index);
                if (field == null) continue;

                ArrowClassifier.Result baseline = ArrowClassifier.classify(
                        field.optString("label"), field.optString("context"), profile);
                if (!"unknown".equals(baseline.category) &&
                        !"factual_profile_missing".equals(baseline.category)) continue;

                String key = result.optString("profile_key", "").trim().toLowerCase(java.util.Locale.ROOT);
                if (!ALLOWED_KEYS.contains(key)) continue;

                String value = profile.optString(key, "").trim();
                if (value.isEmpty()) continue;

                JSONObject suggestion = new JSONObject();
                suggestion.put("index", index);
                suggestion.put("label", field.optString("label"));
                suggestion.put("value", value);
                suggestion.put("profile_key", key);
                suggestion.put("source", "local-ai");
                suggestions.put(suggestion);
            }
        } catch (Exception ignored) {
            // Malformed model output is treated as no match.
        }
        return suggestions;
    }

    private static JSONObject findField(JSONArray fields, int index) {
        for (int i=0; i<fields.length(); i++) {
            JSONObject row = fields.optJSONObject(i);
            if (row != null && row.optInt("index", -1) == index) return row;
        }
        return null;
    }
}
