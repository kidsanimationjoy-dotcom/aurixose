package com.aurixose.app;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

final class LocalStore {
    private static final String PREFS = "aurixose_secure_store";
    private static final String DATA = "encrypted_json";
    private static final String ALIAS = "aurixose_android_vault_v1";
    private LocalStore() {}

    static JSONObject load(Context context) {
        try {
            SharedPreferences prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            String blob = prefs.getString(DATA, null);
            if (blob == null) return defaults();
            JSONObject wrapped = new JSONObject(blob);
            byte[] iv = Base64.decode(wrapped.getString("iv"), Base64.NO_WRAP);
            byte[] cipherText = Base64.decode(wrapped.getString("data"), Base64.NO_WRAP);
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.DECRYPT_MODE, key(), new GCMParameterSpec(128, iv));
            return new JSONObject(new String(cipher.doFinal(cipherText), StandardCharsets.UTF_8));
        } catch (Exception e) {
            return defaults();
        }
    }

    static void save(Context context, JSONObject data) {
        try {
            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.ENCRYPT_MODE, key());
            byte[] encrypted = cipher.doFinal(data.toString().getBytes(StandardCharsets.UTF_8));
            JSONObject wrapped = new JSONObject();
            wrapped.put("iv", Base64.encodeToString(cipher.getIV(), Base64.NO_WRAP));
            wrapped.put("data", Base64.encodeToString(encrypted, Base64.NO_WRAP));
            context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
                    .putString(DATA, wrapped.toString()).apply();
        } catch (Exception ignored) { }
    }

    private static SecretKey key() throws Exception {
        KeyStore store = KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        if (store.containsAlias(ALIAS)) return (SecretKey) store.getKey(ALIAS, null);
        KeyGenerator generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
        generator.init(new KeyGenParameterSpec.Builder(ALIAS,
                KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setRandomizedEncryptionRequired(true)
                .build());
        return generator.generateKey();
    }

    static JSONObject defaults() {
        JSONObject data = new JSONObject();
        try {
            data.put("profile", new JSONObject());
            data.put("earnings", new JSONArray());
            data.put("vpn", new JSONArray());
            data.put("activity", new JSONArray());
            data.put("customSites", new JSONArray());
            data.put("tabs", new JSONArray());
            data.put("activeTabUrl", "");
            data.put("usdNgnRate", 0);
            data.put("sites", defaultSites());
        } catch (Exception ignored) { }
        return data;
    }

    static JSONArray defaultSites() {
        JSONArray a = new JSONArray();
        String[][] sites = {
            {"Prolific","https://www.prolific.com/participants"},{"Swagbucks","https://www.swagbucks.com/"},
            {"ySense","https://www.ysense.com/"},{"Toluna","https://www.toluna.com/"},
            {"YouGov","https://yougov.com/"},{"LifePoints","https://www.lifepointspanel.com/"},
            {"Prime Opinion","https://www.primeopinion.com/"},{"AttaPoll","https://attapoll.com/"},
            {"Survey Junkie","https://www.surveyjunkie.com/"},{"Freecash","https://freecash.com/"},
            {"Branded Surveys","https://www.branded-surveys.com/"},{"InboxDollars","https://www.inboxdollars.com/"},
            {"Pinecone Research","https://www.pineconeresearch.com/"},{"Ipsos iSay","https://www.ipsosisay.com/"},
            {"Opinion Outpost","https://www.opinionoutpost.com/"},{"MyPoints","https://www.mypoints.com/"},
            {"Surveytime","https://surveytime.io/"},{"MOBROG","https://www.mobrog.com/"},
            {"Triaba","https://www.triaba.com/"},{"Valued Opinions","https://www.valuedopinions.com/"},
            {"Norstatpanel","https://www.norstatpanel.com/"},{"Viewfruit","https://www.viewfruit.com/"},
            {"Rakuten Insight","https://member.insight.rakuten.com/"},{"TGM Panel","https://www.tgmpanel.com/"},
            {"Marketagent","https://www.marketagent.com/"},{"PaidViewpoint","https://www.paidviewpoint.com/"},
            {"The Panel Station","https://www.thepanelstation.com/"},{"OnePoll","https://www.onepoll.com/"},
            {"OpinionWorld","https://www.opinionworld.com/"},{"Opinion Bureau","https://www.opinionbureau.com/"}
        };
        for (String[] s : sites) {
            JSONObject row = new JSONObject();
            try { row.put("name", s[0]); row.put("url", s[1]); a.put(row); } catch (Exception ignored) {}
        }
        return a;
    }
}
