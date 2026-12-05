package com.aurixose.app;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;
import java.util.HashSet;
import java.util.Set;
import static org.junit.Assert.*;

public class LocalStoreTest {
    @Test public void defaultDirectoryHasThirtyUniqueHttpsSites() throws Exception {
        JSONArray sites = LocalStore.defaultSites();
        assertEquals(30, sites.length());
        Set<String> urls = new HashSet<>();
        for (int i=0;i<sites.length();i++) {
            JSONObject row = sites.getJSONObject(i);
            assertTrue(row.getString("name").length()>0);
            assertTrue(SitePolicy.isSafeHttps(row.getString("url")));
            urls.add(row.getString("url"));
        }
        assertEquals(30, urls.size());
    }
}
