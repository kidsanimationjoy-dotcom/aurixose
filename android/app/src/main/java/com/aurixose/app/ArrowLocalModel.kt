package com.aurixose.app

import com.google.ai.edge.litertlm.Backend
import com.google.ai.edge.litertlm.Contents
import com.google.ai.edge.litertlm.Conversation
import com.google.ai.edge.litertlm.ConversationConfig
import com.google.ai.edge.litertlm.Engine
import com.google.ai.edge.litertlm.EngineConfig

/**
 * Optional local Arrow model. It is deliberately kept out of the APK.
 * Calls are made by the Java activity on a worker thread.
 */
class ArrowLocalModel {
    @Volatile private var engine: Engine? = null
    @Volatile private var conversation: Conversation? = null

    @Synchronized
    fun isLoaded(): Boolean = conversation != null

    @Synchronized
    fun initialize(modelPath: String, cacheDir: String) {
        if (conversation != null) return
        val nextEngine = Engine(
            EngineConfig(
                modelPath = modelPath,
                backend = Backend.CPU(),
                cacheDir = cacheDir
            )
        )
        try {
            nextEngine.initialize()
            val nextConversation = nextEngine.createConversation(
                ConversationConfig(
                    systemInstruction = Contents.of(
                        "You are the AURIXOSE Arrow field classifier. You do not answer survey questions. " +
                        "Return only JSON with a results array. For each field, select an exact profile_key " +
                        "only when the field clearly requests that saved factual attribute. Otherwise use " +
                        "category unknown. Never infer profile values, opinions, preferences, consent, " +
                        "identity, eligibility, behaviour or personal experiences. Do not create keys."
                    )
                )
            )
            engine = nextEngine
            conversation = nextConversation
        } catch (failure: Throwable) {
            try { nextEngine.close() } catch (_: Throwable) {}
            throw failure
        }
    }

    @Synchronized
    fun classify(prompt: String): String {
        val activeConversation = conversation
            ?: throw IllegalStateException("The local Arrow model is not loaded.")
        return activeConversation.sendMessage(prompt).toString()
    }

    @Synchronized
    fun close() {
        try { conversation?.close() } catch (_: Throwable) {}
        conversation = null
        try { engine?.close() } catch (_: Throwable) {}
        engine = null
    }
}
