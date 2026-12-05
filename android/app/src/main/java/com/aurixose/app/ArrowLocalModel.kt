package com.aurixose.app

import com.google.ai.edge.litertlm.Backend
import com.google.ai.edge.litertlm.Contents
import com.google.ai.edge.litertlm.Conversation
import com.google.ai.edge.litertlm.ConversationConfig
import com.google.ai.edge.litertlm.Engine
import com.google.ai.edge.litertlm.EngineConfig

/**
 * Optional on-device Arrow classifier.
 * No saved profile values are passed to this class.
 * Each analysis gets a fresh conversation so context cannot leak between pages.
 */
class ArrowLocalModel {
    @Volatile private var engine: Engine? = null

    private val systemInstruction = Contents.of(
        "You are the AURIXOSE Arrow field classifier. You do not answer survey questions. " +
        "Return only JSON with a results array. For each field, select an exact profile_key " +
        "only when the field clearly requests that saved factual attribute. Otherwise use " +
        "category unknown. Never infer profile values, opinions, preferences, consent, " +
        "identity, eligibility, behaviour or personal experiences. Do not create keys."
    )

    @Synchronized
    fun isLoaded(): Boolean = engine != null

    @Synchronized
    fun initialize(modelPath: String, cacheDir: String) {
        if (engine != null) return
        val nextEngine = Engine(
            EngineConfig(
                modelPath = modelPath,
                backend = Backend.CPU(),
                cacheDir = cacheDir
            )
        )
        try {
            nextEngine.initialize()
            engine = nextEngine
        } catch (failure: Throwable) {
            try { nextEngine.close() } catch (_: Throwable) {}
            throw failure
        }
    }

    @Synchronized
    fun classify(prompt: String): String {
        val activeEngine = engine
            ?: throw IllegalStateException("The local Arrow model is not loaded.")
        val activeConversation: Conversation = activeEngine.createConversation(
            ConversationConfig(systemInstruction = systemInstruction)
        )
        try {
            return activeEngine.createConversation(\n            ConversationConfig(systemInstruction = systemInstruction)\n        ).use { conversation ->\n            conversation.sendMessage(prompt).text\n        }
        } finally {
            try { activeConversation.close() } catch (_: Throwable) {}
        }
    }

    @Synchronized
    fun close() {
        try { engine?.close() } catch (_: Throwable) {}
        engine = null
    }
}
