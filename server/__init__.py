"""Robot Lumi server package."""
try:
    from legacy_standalone.intelligence import ConversationEngine
    CONVERSATION_ENGINE = ConversationEngine()
except ImportError:
    ConversationEngine = None
    CONVERSATION_ENGINE = None
