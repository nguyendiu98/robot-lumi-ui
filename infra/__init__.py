"""Robot Lumi infra package."""
try:
    from lumi_os.ai.engine import ConversationEngine
    CONVERSATION_ENGINE = ConversationEngine()
except ImportError:
    ConversationEngine = None
    CONVERSATION_ENGINE = None
