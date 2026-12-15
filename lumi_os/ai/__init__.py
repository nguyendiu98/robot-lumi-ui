#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI subsystem for Robot LUMI OS v10.0."""
from lumi_os.ai.campus_kb import (
    CAMPUS_LOCATIONS,
    STUDENT_AFFAIRS_GUIDES,
    INTERNATIONAL_CONCIERGE,
    LANGUAGE_CURRICULUM,
)
from lumi_os.ai.language import (
    _load_env_file,
    strip_accents,
    detect_language,
    detect_requested_study_language,
    is_language_neutral_short,
    AutonomousSelfDiagnostics,
    StandardErrorCodes,
)
from lumi_os.ai.pedagogy import (
    HardwareSafetyGuardrail,
    PhoneticAssessmentEngine,
    RobotChoreographyEngine,
    LearnerProfileManager,
)
from lumi_os.ai.tools import (
    LiveWeatherEngine,
    SciraResearchGateway,
    LiveWebSearchTool,
    AppLauncherTool,
    ROSEnvironmentTool,
)
from lumi_os.ai.intent import (
    MultiTierIntentClassifier,
    TurnContext,
    SessionHistory,
    UserPreferences,
    TaskStatus,
    VerificationStatus,
    AgentPermission,
    TaskContext,
    ExecutionContract,
    SessionState,
    VerificationLayer,
    RobotSafetyController,
    IntentRouter,
    FollowupContextResolver,
)
from lumi_os.ai.temporal import TemporalDateTimeEngine
from lumi_os.ai.productivity import (
    ReminderTimerManager,
    format_duration_human,
    get_reminder_manager,
)
from lumi_os.ai.utilities import (
    SmartConverterEngine,
    UserMemoryStore,
    get_user_memory_store,
)
from lumi_os.ai.quiz import (
    DailyBriefingBuilder,
    QuizFlashcardEngine,
)
from lumi_os.ai.polyglot import PolyglotIntelligenceEngine
from lumi_os.ai.cognitive_skills import CognitiveSkillsEngine
from lumi_os.ai.dev_and_life_skills import DevAndLifeSkillsEngine
from lumi_os.ai.translator_and_coach import SmartTranslatorAndCoachEngine
from lumi_os.ai.reasoning_and_stem import StemAndRoboticsEngine
from lumi_os.ai.study_notes import (
    PersonalFlashcardStore,
    get_flashcard_store,
)
from lumi_os.ai.workspace_tasks import (
    SmartTaskListManager,
    StudyStreakTracker,
    get_task_manager,
    get_study_tracker,
)
from lumi_os.ai.signature_engines import (
    AffectiveSynesthesiaEngine,
    EmbodiedRoutineEngine,
    AutonomousMissionOrchestrator,
    LiveInterpreterBridge,
    InstantVoiceLearner,
    NeuralTraceBuffer,
    get_synesthesia_engine,
    get_routine_engine,
    get_mission_orchestrator,
    get_interpreter_bridge,
    get_voice_learner,
    get_neural_trace_buffer,
)
from lumi_os.ai.path_planner import AStarPathPlanner
from lumi_os.ai.kinematics_twin import KinematicsDigitalTwin
from lumi_os.ai.hybrid_rag import HybridRAGEngine, get_hybrid_rag_engine
from lumi_os.ai.pronunciation_lab import PronunciationLabEngine, get_pronunciation_lab
from lumi_os.ai.scientific_eval import (
    run_scientific_evaluation,
    format_evaluation_markdown,
    format_evaluation_csv,
)
from lumi_os.ai.engine import (
    AIAgentEngine,
    EmbodiedReasoningAgent,
    ConversationEngine,
)
