package com.aurixose.app;

import org.json.JSONObject;
import org.junit.Test;
import static org.junit.Assert.*;

public class ArrowClassifierTest {
    private JSONObject profile() throws Exception {
        return new JSONObject().put("country of residence","Nigeria")
                .put("age group","13-17").put("city or region","Ibadan");
    }

    @Test public void matchesOnlySavedCountryFact() throws Exception {
        ArrowClassifier.Result r=ArrowClassifier.classify("What country do you live in?","",profile());
        assertEquals("factual_profile",r.category);
        assertEquals("Nigeria",r.value);
    }

    @Test public void consentMustRemainUserControlled() throws Exception {
        ArrowClassifier.Result r=ArrowClassifier.classify("Do you agree to participate?","",profile());
        assertEquals("consent",r.category);
        assertNull(r.value);
    }

    @Test public void verificationStopsArrow() throws Exception {
        ArrowClassifier.Result r=ArrowClassifier.classify("Select your country","Please verify you are human",profile());
        assertEquals("verification",r.category);
        assertNull(r.value);
    }

    @Test public void opinionDoesNotBecomeDemographicAnswer() throws Exception {
        ArrowClassifier.Result r=ArrowClassifier.classify("Which brand do you prefer?","",profile());
        assertEquals("subjective",r.category);
        assertNull(r.value);
    }

    @Test public void missingProfileFactIsNotGuessed() throws Exception {
        ArrowClassifier.Result r=ArrowClassifier.classify("What is your education level?","",profile());
        assertEquals("factual_profile_missing",r.category);
        assertNull(r.value);
    }

    @Test public void contextCanOverrideAmbiguousLabel() throws Exception {
        ArrowClassifier.Result r=ArrowClassifier.classify("Which option?","Tell us about your personal experience",profile());
        assertEquals("subjective",r.category);
        assertNull(r.value);
    }
}
