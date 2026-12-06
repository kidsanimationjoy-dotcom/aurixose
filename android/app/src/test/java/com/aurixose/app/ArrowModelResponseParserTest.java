package com.aurixose.app;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;
import static org.junit.Assert.*;

public class ArrowModelResponseParserTest {
    @Test public void modelPromptContainsQuestionAndKeyNamesButNotValues() throws Exception {
        JSONObject profile=new JSONObject().put("country of residence","Nigeria")
                .put("age group","13-17");
        JSONArray fields=new JSONArray().put(new JSONObject()
                .put("index",4).put("label","In which nation is your permanent residence?")
                .put("context","Select your current place of residence").put("options",new JSONArray().put("Ghana").put("Kenya")));
        String prompt=ArrowModelResponseParser.buildPrompt(fields,profile);
        assertTrue(prompt.contains("country of residence"));
        assertTrue(prompt.contains("In which nation"));
        assertFalse(prompt.contains("13-17"));
        assertFalse(prompt.contains("Nigeria"));
    }

    @Test public void onlyExactSavedFactualKeyProducesSuggestion() throws Exception {
        JSONObject profile=new JSONObject().put("country of residence","Nigeria");
        JSONArray fields=new JSONArray().put(new JSONObject().put("index",4)
                .put("label","In which nation is your permanent residence?")
                .put("context","Select the location where your permanent home is based"));
        String response="{\"results\":[{\"index\":4,\"category\":\"factual_profile\",\"profile_key\":\"country of residence\"}]}";
        JSONArray rows=ArrowModelResponseParser.parseSuggestions(response,fields,profile);
        assertEquals(1,rows.length());
        assertEquals("Nigeria",rows.getJSONObject(0).getString("value"));
        assertEquals(4,rows.getJSONObject(0).getInt("index"));
    }

    @Test public void invalidKeysAreDiscarded() throws Exception {
        JSONObject profile=new JSONObject().put("country of residence","Nigeria");
        JSONArray fields=new JSONArray().put(new JSONObject().put("index",0)
                .put("label","In which nation is your permanent residence?"));
        String response="{\"results\":[{\"index\":0,\"category\":\"factual_profile\",\"profile_key\":\"guess my favourite brand\"}]}";
        assertEquals(0,ArrowModelResponseParser.parseSuggestions(response,fields,profile).length());
    }

    @Test public void modelCannotOverrideSubjectiveQuestion() throws Exception {
        JSONObject profile=new JSONObject().put("country of residence","Nigeria");
        JSONArray fields=new JSONArray().put(new JSONObject().put("index",0)
                .put("label","Which brand do you prefer?"));
        String response="{\"results\":[{\"index\":0,\"category\":\"factual_profile\",\"profile_key\":\"country of residence\"}]}";
        assertEquals(0,ArrowModelResponseParser.parseSuggestions(response,fields,profile).length());
    }

    @Test public void malformedModelOutputProducesNoSuggestion() throws Exception {
        JSONObject profile=new JSONObject().put("country of residence","Nigeria");
        JSONArray fields=new JSONArray().put(new JSONObject().put("index",0)
                .put("label","In which nation is your permanent residence?"));
        assertEquals(0,ArrowModelResponseParser.parseSuggestions("not JSON",fields,profile).length());
    }
}
