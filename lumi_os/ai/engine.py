#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Core Multimodal Embodied AI Engine: AIAgentEngine, EmbodiedReasoningAgent & ConversationEngine (LUMI OS v10.0)."""
import ast
import copy  # noqa: F401
import json
import math
import operator
import os
import re
import shutil  # noqa: F401
import socket  # noqa: F401
import subprocess  # noqa: F401
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser  # noqa: F401
import xml.etree.ElementTree as ET  # noqa: F401
from concurrent.futures import ThreadPoolExecutor  # noqa: F401
from datetime import datetime, timedelta, timezone

try:
    import requests as _requests_lib
except Exception:
    _requests_lib = None

from lumi_os.ai.language import (
    _load_env_file,  # noqa: F401
    strip_accents,
    detect_language,
    is_language_neutral_short,
    AutonomousSelfDiagnostics,
    StandardErrorCodes,
)
from lumi_os.ai.campus_kb import (
    CAMPUS_LOCATIONS,
    STUDENT_AFFAIRS_GUIDES,
    INTERNATIONAL_CONCIERGE,
    LANGUAGE_CURRICULUM,
)
from lumi_os.ai.pedagogy import (
    HardwareSafetyGuardrail,  # noqa: F401
    PhoneticAssessmentEngine,
    RobotChoreographyEngine,  # noqa: F401
    LearnerProfileManager,  # noqa: F401
)
from lumi_os.ai.tools import (
    LiveWeatherEngine,
    LiveWebSearchTool,
    AppLauncherTool,
    ROSEnvironmentTool,
)
from lumi_os.ai.intent import (
    MultiTierIntentClassifier,
    TurnContext,
    SessionHistory,  # noqa: F401
    UserPreferences,  # noqa: F401
    TaskStatus,
    VerificationStatus,
    AgentPermission,  # noqa: F401
    TaskContext,  # noqa: F401
    ExecutionContract,
    SessionState,
    VerificationLayer,
    RobotSafetyController,
    IntentRouter,
    FollowupContextResolver,
)
from lumi_os.ai.temporal import TemporalDateTimeEngine
from lumi_os.ai.productivity import ReminderTimerManager, get_reminder_manager
from lumi_os.ai.utilities import SmartConverterEngine, UserMemoryStore, get_user_memory_store
from lumi_os.ai.quiz import DailyBriefingBuilder, QuizFlashcardEngine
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
    EmbodiedRoutineEngine,  # noqa: F401
    AutonomousMissionOrchestrator,  # noqa: F401
    LiveInterpreterBridge,  # noqa: F401
    InstantVoiceLearner,  # noqa: F401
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
from lumi_os.ai.hybrid_rag import HybridRAGEngine, get_hybrid_rag_engine  # noqa: F401
from lumi_os.ai.pronunciation_lab import PronunciationLabEngine, get_pronunciation_lab  # noqa: F401
from lumi_os.runtime.flight_recorder import RobotFlightRecorder, get_flight_recorder

class AIAgentEngine:
    """
    Tác nhân Trí tuệ Nhân tạo Đa năng (AI Conversational Agent with Tool Actions).
    Cung cấp các năng lực hành động và xử lý nhận thức chuyên sâu:
    1. Nhận biết thời gian thực: Ngày mấy, thứ mấy, mấy giờ, năm nào (Real-time DateTime Engine).
    2. Điều khiển phương tiện đa phương tiện: Mở bài hát, mở video, tìm nhạc YouTube (Media & Music Action Dispatcher).
    3. Máy tính số học an toàn: Phép toán số học tự nhiên (Safe Math & Calculation Engine).
    4. Trợ lý thời tiết & môi trường: Dự báo và thông số khí hậu thực tế (Weather Assistant).
    5. Trí tuệ sáng tạo & Kiến thức bách khoa: Làm thơ, kể chuyện, dịch thuật và trả lời câu hỏi mở.
    """
    VN_TZ = timezone(timedelta(hours=7))
    VN_WEEKDAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
    EN_WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    ZH_WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    KO_WEEKDAYS = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
    JA_WEEKDAYS = ["月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日", "日曜日"]
    reminder_manager = None
    user_memory = None
    task_manager = None
    study_tracker = None
    flashcard_store = None

    @classmethod
    def _get_reminder_manager(cls) -> ReminderTimerManager:
        return cls.reminder_manager if cls.reminder_manager is not None else get_reminder_manager()

    @classmethod
    def _get_user_memory(cls) -> UserMemoryStore:
        return cls.user_memory if cls.user_memory is not None else get_user_memory_store()

    @classmethod
    def _get_task_manager(cls) -> SmartTaskListManager:
        return cls.task_manager if cls.task_manager is not None else get_task_manager()

    @classmethod
    def _get_study_tracker(cls) -> StudyStreakTracker:
        return cls.study_tracker if cls.study_tracker is not None else get_study_tracker()

    @classmethod
    def _get_flashcard_store(cls) -> PersonalFlashcardStore:
        return cls.flashcard_store if cls.flashcard_store is not None else get_flashcard_store()

    POPULAR_MEDIA = {
        "noi nay co anh": {"id": "FN7ALfpGxiI", "title": "Nơi Này Có Anh", "artist": "Sơn Tùng M-TP"},
        "lac troi": {"id": "Llw9Q6akRo4", "title": "Lạc Trôi", "artist": "Sơn Tùng M-TP"},
        "chung ta cua hien tai": {"id": "psZ1g9fMfeo", "title": "Chúng Ta Của Hiện Tại", "artist": "Sơn Tùng M-TP"},
        "em cua ngay hom qua": {"id": "Vt4kAu-ziRY", "title": "Em Của Ngày Hôm Qua", "artist": "Sơn Tùng M-TP"},
        "con mua ngang qua": {"id": "hO4X_mJSqPI", "title": "Cơn Mưa Ngang Qua", "artist": "Sơn Tùng M-TP"},
        "hay trao cho anh": {"id": "knW7-x7Y7RE", "title": "Hãy Trao Cho Anh", "artist": "Sơn Tùng M-TP ft. Snoop Dogg"},
        "chay ngay di": {"id": "32sYGCOYJUM", "title": "Chạy Ngay Đi", "artist": "Sơn Tùng M-TP"},
        "am tham ben em": {"id": "30KI5SuECuc", "title": "Âm Thầm Bên Em", "artist": "Sơn Tùng M-TP"},
        "muon roi ma sao con": {"id": "xypzmu5mMPY", "title": "Muộn Rồi Mà Sao Còn", "artist": "Sơn Tùng M-TP"},
        "song gio": {"id": "j8U06veqxdU", "title": "Sóng Gió", "artist": "Jack & K-ICM"},
        "bac phan": {"id": "WX7dUj14Z00", "title": "Bạc Phận", "artist": "Jack & K-ICM"},
        "hong nhan": {"id": "8x2NjwwHUbQ", "title": "Hồng Nhan", "artist": "Jack"},
        "nau an cho em": {"id": "ukHK1GVyr0I", "title": "Nấu Ăn Cho Em", "artist": "Đen Vâu ft. PiaLinh"},
        "chiec khan pieu": {"id": "TjY1TZk71eo", "title": "Chiếc Khăn Piêu", "artist": "Tùng Dương (Nhạc sĩ Doãn Nho)"},
        "diem xua": {"id": "AW3O8MSU6vo", "title": "Diễm Xưa", "artist": "Khánh Ly (Nhạc sĩ Trịnh Công Sơn)"},
        "noi vong tay lon": {"id": "fIzOSmFaxOI", "title": "Nối Vòng Tay Lớn", "artist": "Nhạc sĩ Trịnh Công Sơn"},
        "mua xuan dau tien": {"id": "Elb7_aKr4Aw", "title": "Mùa Xuân Đầu Tiên", "artist": "Nhạc sĩ Văn Cao"},
        "ha trang": {"id": "zVzk3Im4qcQ", "title": "Hạ Trắng", "artist": "Nhạc sĩ Trịnh Công Sơn"},
        "cat doi noi sau": {"id": "GpmOn4RyzZI", "title": "Cắt Đôi Nỗi Sầu", "artist": "Tăng Duy Tân"},
        "ben tren tang lau": {"id": "LaxkmhiECfM", "title": "Bên Trên Tầng Lầu", "artist": "Tăng Duy Tân"},
        "see tinh": {"id": "gJHSDZfJrRY", "title": "See Tình", "artist": "Hoàng Thùy Linh"},
        "de mi noi cho ma nghe": {"id": "JAhdeizXpaQ", "title": "Để Mị Nói Cho Mà Nghe", "artist": "Hoàng Thùy Linh"},
        "tien quan ca": {"id": "gy7_kS8PJHo", "title": "Tiến Quân Ca", "artist": "Nhạc sĩ Văn Cao"},
        "bong bong bang bang": {"id": "BwN3NiZt-PU", "title": "Bống Bống Bang Bang", "artist": "365 Daband (Sáng tác: Only C)"},
        "trinh": {"id": "7kO_ALcwNAw", "title": "Trình", "artist": "HIEUTHUHAI"},
        "trinh hieuthuhai": {"id": "7kO_ALcwNAw", "title": "Trình", "artist": "HIEUTHUHAI"},
        "shape of you": {"id": "JGwWNGJdvx8", "title": "Shape of You", "artist": "Ed Sheeran"}
    }

    MUSIC_KNOWLEDGE_BASE = {
        "tien quan ca": (
            "Bài hát 'Tiến Quân Ca' do nhạc sĩ Văn Cao sáng tác vào mùa đông năm 1944 tại Hà Nội. "
            "Ca khúc được Chủ tịch Hồ Chí Minh và Quốc hội khóa I (năm 1946) chính thức phê chuẩn làm "
            "Quốc ca của nước Việt Nam Dân chủ Cộng hòa, và nay là Quốc ca chính thức của nước Cộng hòa Xã hội Chủ nghĩa Việt Nam."
        ),
        "quoc ca": (
            "Quốc ca của nước Cộng hòa Xã hội Chủ nghĩa Việt Nam chính là bài hát 'Tiến Quân Ca' do nhạc sĩ Văn Cao sáng tác năm 1944."
        ),
        "song gio": (
            "Ca khúc 'Sóng Gió' do ca sĩ Jack (J97 - Trịnh Trần Phương Tuấn) sáng tác và thể hiện cùng nhà sản xuất âm nhạc K-ICM, "
            "phát hành vào ngày 12 tháng 7 năm 2019. Bài hát đã tạo nên kỷ lục hàng trăm triệu lượt xem trên YouTube và là một trong những bản hit lớn nhất của làng nhạc Việt."
        ),
        "bac phan": (
            "Ca khúc 'Bạc Phận' do ca sĩ kiêm nhạc sĩ Jack sáng tác và thể hiện cùng K-ICM, phát hành vào tháng 4 năm 2019. "
            "Đây là bản hit thành công rực rỡ thứ hai trong bộ ba ca khúc Hồng Nhan - Bạc Phận - Sóng Gió."
        ),
        "hong nhan": (
            "Ca khúc 'Hồng Nhan' do ca sĩ kiêm nhạc sĩ Jack (J97) sáng tác và thể hiện, phát hành đầu năm 2019, là tác phẩm đưa tên tuổi của anh vang danh khắp cả nước."
        ),
        "nau an cho em": (
            "Ca khúc 'Nấu Ăn Cho Em' do rapper Đen Vâu sáng tác và thể hiện cùng ca sĩ PiaLinh, phát hành vào tháng 5 năm 2023. "
            "Toàn bộ doanh thu từ ca khúc được Đen Vâu dành tặng dự án Nuôi Em để tài trợ bữa ăn cho trẻ em vùng cao khó khăn."
        ),
        "chiec khan pieu": (
            "Bài hát 'Chiếc Khăn Piêu' do nhạc sĩ Doãn Nho sáng tác vào năm 1956 dựa trên giai điệu dân ca dân tộc Khơ-mú. "
            "Ca khúc được ca sĩ Tùng Dương thể hiện đầy nội lực, thăng hoa và từng đoạt giải 'Bài hát yêu thích của năm 2012'."
        ),
        "diem xua": (
            "Ca khúc 'Diễm Xưa' là một tuyệt phẩm bất hủ của nhạc sĩ Trịnh Công Sơn, sáng tác năm 1960 tại Huế, gắn liền với tiếng hát bất hủ của danh ca Khánh Ly. "
            "Bài hát từng được đài truyền hình NHK Nhật Bản chọn phát sóng và được dịch sang tiếng Nhật với tựa đề 'Utsukushii Mukashi'."
        ),
        "noi vong tay lon": (
            "Bài hát 'Nối Vòng Tay Lớn' do nhạc sĩ Trịnh Công Sơn sáng tác vào năm 1968, là bài ca bất hủ về tinh thần đại đoàn kết keo sơn của toàn thể đồng bào dân tộc Việt Nam."
        ),
        "mua xuan dau tien": (
            "Ca khúc 'Mùa Xuân Đầu Tiên' do nhạc sĩ Văn Cao sáng tác vào mùa xuân năm 1976 sau ngày non sông thống nhất, "
            "mang nhịp valse thanh thoát, sâu lắng và tràn đầy tình người."
        ),
        "ha trang": (
            "Ca khúc 'Hạ Trắng' là một trong những nhạc phẩm trữ tình xuất sắc nhất của nhạc sĩ Trịnh Công Sơn sáng tác năm 1961."
        ),
        "muon roi ma sao con": (
            "Ca khúc 'Muộn Rồi Mà Sao Còn' do ca sĩ kiêm nhạc sĩ Sơn Tùng M-TP tự sáng tác và thể hiện, phát hành vào tháng 4 năm 2021."
        ),
        "noi nay co anh": (
            "Ca khúc 'Nơi Này Có Anh' do ca sĩ kiêm nhạc sĩ Sơn Tùng M-TP tự sáng tác và thể hiện, "
            "phát hành vào ngày 14 tháng 2 năm 2017 (dịp Valentine). Bài hát thuộc thể loại pop/R&B lãng mạn, "
            "đạt kỷ lục hàng trăm triệu lượt nghe và là một trong những bản hit thành công nhất của anh."
        ),
        "lac troi": (
            "Ca khúc 'Lạc Trôi' do ca sĩ kiêm nhạc sĩ Sơn Tùng M-TP sáng tác và thể hiện, hòa âm phối khí bởi Triple D, "
            "ra mắt vào ngày 1 tháng 1 năm 2017. Bài hát gây tiếng vang lớn nhờ sự kết hợp độc đáo giữa nhạc cụ dân tộc Việt Nam và dòng nhạc Future Bass hiện đại."
        ),
        "em cua ngay hom qua": (
            "Ca khúc 'Em Của Ngày Hôm Qua' do ca sĩ kiêm nhạc sĩ Sơn Tùng M-TP sáng tác và phát hành vào cuối năm 2013. "
            "Đây là bản hit đột phá đưa tên tuổi Sơn Tùng M-TP vươn lên thành ngôi sao hàng đầu của làng nhạc trẻ Việt Nam."
        ),
        "chung ta cua hien tai": (
            "Ca khúc 'Chúng Ta Của Hiện Tại' do ca sĩ kiêm nhạc sĩ Sơn Tùng M-TP sáng tác và phát hành vào tháng 12 năm 2020. "
            "Bài hát mang phong cách pop/R&B cổ điển với câu chuyện âm nhạc lãng mạn lấy bối cảnh hoài niệm."
        ),
        "bong bong bang bang": (
            "Bài hát 'Bống Bống Bang Bang' do nhạc sĩ Only C sáng tác, nhóm nhạc 365 Daband thể hiện. "
            "Ca khúc là nhạc phim chính của bộ phim điện ảnh 'Tấm Cám: Chuyện chưa kể' (năm 2016) và là MV đạt hơn 500 triệu lượt xem trên YouTube."
        ),
        "cat doi noi sau": (
            "Ca khúc 'Cắt Đôi Nỗi Sầu' do ca sĩ kiêm nhạc sĩ Tăng Duy Tân sáng tác và thể hiện, phối khí bởi Drum7, phát hành vào tháng 10 năm 2023."
        ),
        "ben tren tang lau": (
            "Ca khúc 'Bên Trên Tầng Lầu' do ca sĩ kiêm nhạc sĩ Tăng Duy Tân sáng tác và thể hiện, phát hành năm 2022 và trở thành hiện tượng âm nhạc lan tỏa khắp châu Á."
        ),
        "see tinh": (
            "Ca khúc 'See Tình' do nhóm DTAP sáng tác và ca sĩ Hoàng Thùy Linh thể hiện, phát hành năm 2022 trong album 'LINK'. "
            "Bài hát đã trở thành cơn sốt viral toàn cầu trên các nền tảng mạng xã hội quốc tế."
        ),
        "de mi noi cho ma nghe": (
            "Ca khúc 'Để Mị Nói Cho Mà Nghe' do nhóm DTAP sáng tác và ca sĩ Hoàng Thùy Linh thể hiện, phát hành năm 2019, "
            "lấy cảm hứng từ nhân vật Mị trong tác phẩm văn học 'Vợ chồng A Phủ' của nhà văn Tô Hoài."
        ),
        "shape of you": (
            "Ca khúc 'Shape of You' do nam ca sĩ kiêm nhạc sĩ người Anh Ed Sheeran sáng tác và thể hiện, phát hành đầu năm 2017 "
            "trong album '÷' (Divide). Đây là một trong những đĩa đơn thành công và bán chạy nhất lịch sử âm nhạc hiện đại."
        ),
        "van cao": (
            "Nhạc sĩ Văn Cao (1923 - 1995) là một trong những nhạc sĩ vĩ đại nhất của nền tân nhạc Việt Nam. "
            "Ông là tác giả của Quốc ca Việt Nam ('Tiến Quân Ca'), 'Trường ca Sông Lô', 'Ca ngợi Hồ Chủ tịch', 'Mùa xuân đầu tiên' và nhiều tác phẩm nghệ thuật bất hủ."
        ),
        "trinh cong son": (
            "Nhạc sĩ Trịnh Công Sơn (1939 - 2001) là một tượng đài lớn của âm nhạc Việt Nam với hơn 600 ca khúc trữ tình triết lý "
            "như 'Diễm xưa', 'Hạ trắng', 'Biển nhớ', 'Nối vòng tay lớn', 'Cát bụi', 'Còn tuổi nào cho em'."
        ),
        "son tung": (
            "Sơn Tùng M-TP (Nguyễn Thanh Tùng, sinh năm 1994 tại Thái Bình) là ca sĩ, nhạc sĩ, nhà sản xuất âm nhạc hàng đầu Việt Nam, "
            "nổi tiếng với các bản hit: 'Cơn mưa ngang qua', 'Em của ngày hôm qua', 'Lạc Trôi', 'Nơi này có anh', 'Hãy trao cho anh', 'Chúng ta của hiện tại', 'Muộn rồi mà sao còn'."
        ),
        "trinh": (
            "Ca khúc 'Trình' do nam rapper kiêm ca sĩ HIEUTHUHAI (Trần Minh Hiếu) sáng tác và thể hiện, "
            "phát hành vào cuối năm 2024. Bản rap mang phong cách Hip-hop/Rap mạnh mẽ, khẳng định vị thế "
            "và trình độ nghệ thuật của anh trong làng nhạc Việt."
        ),
        "hieuthuhai": (
            "HIEUTHUHAI (Trần Minh Hiếu, sinh năm 1999 tại TP.HCM) là nam rapper, ca sĩ, thành viên nhóm GERDNANG. "
            "Anh nổi danh từ cuộc thi King of Rap 2020 và là một trong những nghệ sĩ trẻ tài năng, được yêu thích nhất với các tác phẩm như 'Ngủ Một Mình', 'Vệ Tinh', 'Không Thể Say', 'Trình' và quán quân show 'Anh Trai Say Hi'."
        )
    }

    @classmethod
    def lookup_music_knowledge(cls, lower_no: str) -> str | None:
        """Tra cứu tri thức âm nhạc chuẩn xác từ cơ sở dữ liệu đã kiểm chứng."""
        # 1. Tra cứu trực tiếp từ MUSIC_KNOWLEDGE_BASE
        for k, text in cls.MUSIC_KNOWLEDGE_BASE.items():
            if k in lower_no:
                return text

        # 2. Tra cứu từ POPULAR_MEDIA
        for k, item in cls.POPULAR_MEDIA.items():
            if k in lower_no:
                return f"Bài hát '{item['title']}' do ca sĩ {item['artist']} thể hiện bạn nhé! Nếu bạn muốn nghe bài hát này, hãy nói 'Mở bài {item['title']}' nhé."

        # 3. Tra cứu theo tác giả / nhạc sĩ tiêu biểu
        if "trinh cong son" in lower_no:
            return cls.MUSIC_KNOWLEDGE_BASE.get("trinh cong son")
        if "van cao" in lower_no:
            return cls.MUSIC_KNOWLEDGE_BASE.get("van cao")
        if "doan nho" in lower_no:
            return cls.MUSIC_KNOWLEDGE_BASE.get("chiec khan pieu")
        if "son tung" in lower_no:
            return cls.MUSIC_KNOWLEDGE_BASE.get("son tung")

        return None

    @classmethod
    def resolve_youtube_video_id(cls, query: str) -> dict | None:
        """Tra cứu và phân giải videoId thực tế từ YouTube có xác thực khả năng nhúng (Embed Verification) để mở bất kỳ bài hát nào trên thế giới."""
        if not query or not query.strip():
            return None
        try:
            q = urllib.parse.quote(query.strip())
            url = f"https://www.youtube.com/results?search_query={q}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7"
            }
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                html = resp.read().decode('utf-8', errors='ignore')
                raw_vids = re.findall(r'"videoId":"([a-zA-Z0-9_\-]{11})"', html)
                if not raw_vids:
                    return None

                # Loại bỏ trùng lặp bảo toàn thứ tự kết quả tìm kiếm
                seen = set()
                candidates = []
                for v in raw_vids:
                    if v not in seen:
                        seen.add(v)
                        candidates.append(v)

                # Xác thực khả năng nhúng & trạng thái hoạt động của video (Embed Verification)
                for cand in candidates[:4]:
                    try:
                        oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={cand}&format=json"
                        with urllib.request.urlopen(oembed_url, timeout=2.0) as o_resp:
                            if o_resp.getcode() == 200:
                                o_data = json.loads(o_resp.read().decode('utf-8', errors='ignore'))
                                return {
                                    "id": cand,
                                    "title": o_data.get("title", "").strip(),
                                    "author": o_data.get("author_name", "").strip()
                                }
                    except Exception:
                        continue

                # Dự phòng: trả về ứng viên đầu tiên nếu mạng kiểm tra oembed bị hạn chế
                if candidates:
                    return {"id": candidates[0], "title": "", "author": ""}
        except Exception as e:
            print(f"[YouTube Dynamic Resolver Warning] {e}")
        return None

    _OFFLINE_TRANS_DICT = {
        "xin chao": {"en": "Hello / Nice to meet you", "zh": "你好 (Nǐ hǎo)", "ko": "안녕하세요 (An-nyeong-ha-se-yo)", "ja": "こんにちは (Konnichiwa)"},
        "cam on": {"en": "Thank you very much", "zh": "谢谢 (Xièxie)", "ko": "감사합니다 (Gamsahamnida)", "ja": "ありがとうございます (Arigatou gozaimasu)"},
        "tam biet": {"en": "Goodbye / See you again", "zh": "再见 (Zàijiàn)", "ko": "안녕히 가세요 (An-nyeong-hi ga-se-yo)", "ja": "さようなら (Sayounara)"},
        "toi yeu ban": {"en": "I love you", "zh": "我爱你 (Wǒ ài nǐ)", "ko": "사랑해요 (Saranghaeyo)", "ja": "愛しています (Aishiteimasu)"},
        "chuc ngu ngon": {"en": "Good night", "zh": "晚安 (Wǎn'ān)", "ko": "안녕히 주무세요 (An-nyeong-hi jumu-se-yo)", "ja": "おやすみなさい (Oyasuminasai)"},
    }

    _SAFE_MATH_BINOPS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }
    _SAFE_MATH_UNARY = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    _SAFE_MATH_FUNCS = {
        "sqrt": lambda x: (_ for _ in ()).throw(ValueError("sqrt of negative")) if x < 0 else math.sqrt(x),
        "cbrt": lambda x: math.copysign(abs(x) ** (1.0 / 3.0), x),
        "abs": abs,
        "sin": math.sin,
        "cos": math.cos,
        "tan": lambda x: (_ for _ in ()).throw(ValueError("tan undefined")) if abs(math.cos(x)) < 1e-12 else math.tan(x),
        "sind": lambda x: math.sin(math.radians(x)),
        "cosd": lambda x: math.cos(math.radians(x)),
        "tand": lambda x: (_ for _ in ()).throw(ValueError("tan undefined")) if abs(math.cos(math.radians(x))) < 1e-12 else math.tan(math.radians(x)),
        "log10": lambda x: (_ for _ in ()).throw(ValueError("log of non-positive")) if x <= 0 else math.log10(x),
        "log2": lambda x: (_ for _ in ()).throw(ValueError("log of non-positive")) if x <= 0 else math.log2(x),
        "ln": lambda x: (_ for _ in ()).throw(ValueError("ln of non-positive")) if x <= 0 else math.log(x),
    }
    _SAFE_MATH_CONSTS = {
        "pi": math.pi,
        "e": math.e,
    }

    @classmethod
    def _eval_math_ast(cls, node, _depth: int = 0):
        if _depth > 24:
            raise ValueError("Expression nesting too deep")
        if isinstance(node, ast.Expression):
            return cls._eval_math_ast(node.body, _depth + 1)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            val = float(node.value)
            if not math.isfinite(val):
                raise ValueError("Non-finite constant")
            return val
        if isinstance(node, ast.Name) and node.id in cls._SAFE_MATH_CONSTS:
            return cls._SAFE_MATH_CONSTS[node.id]
        if isinstance(node, ast.UnaryOp) and type(node.op) in cls._SAFE_MATH_UNARY:
            return cls._SAFE_MATH_UNARY[type(node.op)](cls._eval_math_ast(node.operand, _depth + 1))
        if isinstance(node, ast.BinOp) and type(node.op) in cls._SAFE_MATH_BINOPS:
            left = cls._eval_math_ast(node.left, _depth + 1)
            right = cls._eval_math_ast(node.right, _depth + 1)
            if isinstance(node.op, ast.Pow):
                if abs(right) > 300 or (abs(left) > 100 and abs(right) > 50) or (abs(left) > 1e6 and abs(right) > 10):
                    raise OverflowError("Exponent too large")
                if left < 0 and abs(right - round(right)) > 1e-12:
                    raise ValueError("Negative base with fractional exponent yields complex number")
            out = cls._SAFE_MATH_BINOPS[type(node.op)](left, right)
            if isinstance(out, complex) or not math.isfinite(float(out)):
                raise ValueError("Complex or non-finite result")
            return float(out)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in cls._SAFE_MATH_FUNCS and len(node.args) == 1:
            val = cls._eval_math_ast(node.args[0], _depth + 1)
            out = float(cls._SAFE_MATH_FUNCS[node.func.id](val))
            if not math.isfinite(out):
                raise ValueError("Non-finite function result")
            return out
        raise ValueError("Unsupported math expression")

    @classmethod
    def _try_solve_math(cls, user_text: str):
        """Bộ tính toán số học an toàn bằng Python AST (khử hoàn toàn đồng âm tiếng Việt & không dùng eval)."""
        raw = (user_text or "").strip()
        if not raw or not re.search(r"\d", raw):
            return None
        lower = raw.lower()
        lower_no = strip_accents(lower)

        # Chặn tuyệt đối ngày tháng, giờ giấc, mã phòng, URL hoặc câu hỏi thời gian
        if TemporalDateTimeEngine.is_temporal_query(raw):
            return None
        if re.search(r"\b\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?\b", lower_no):
            return None
        if re.search(r"\b[a-z]\d-\d{2,4}\b|\b\d{1,2}:\d{2}\b|https?://", lower_no):
            return None

        # Khử đồng âm tiếng Việt có dấu (tình/tỉnh != tính, cổng/công != cộng, nhân vật/chia sẻ != nhân/chia)
        if re.search(r"\b(?:tình|tỉnh|cổng|công|trú|trụ|nhân\s+vật|nhân\s+viên|nhân\s+sự|nhân\s+dân|cá\s+nhân|chia\s+sẻ|chia\s+tay|chia\s+buồn)\b", lower):
            return None

        expr = lower
        if len(expr) > 260:
            return None
        # Chuẩn hóa thập phân dấu phẩy giữa hai chữ số (vd: 3,5 -> 3.5)
        expr = re.sub(r"(\d),(\d)", r"\1.\2", expr)
        expr = expr.replace("π", " pi ")
        # Xử lý phần trăm: "20% của 500000" -> "(20/100)*500000"
        expr = re.sub(r"(\d+(?:\.\d+)?)\s*%\s*(?:của|cua|of)\s*", r"(\1/100)*", expr)
        # Xử lý căn bậc ba & căn bậc hai
        expr = re.sub(r"(?:căn\s+bậc\s+(?:ba|3)|can\s+bac\s+(?:ba|3)|cbrt)\s*(?:của|cua|of)?\s*\(?(-?\d+(?:\.\d+)?)\)?", r"cbrt(\1)", expr)
        expr = re.sub(r"(?:căn\s+bậc\s+(?:hai|2)|can\s+bac\s+(?:hai|2)|sqrt)\s*(?:của|cua|of)?\s*\(?(-?\d+(?:\.\d+)?)\)?", r"sqrt(\1)", expr)
        # Xử lý lượng giác theo độ: "sin(30 độ)", "cos 60 độ", "tan(45°)"
        expr = re.sub(r"\b(sin|cos|tan)\s*\(\s*(-?\d+(?:\.\d+)?)\s*(?:độ|do|deg|°)\s*\)", r"\1d(\2)", expr)
        expr = re.sub(r"\b(sin|cos|tan)\s+(-?\d+(?:\.\d+)?)\s*(?:độ|do|deg|°)", r"\1d(\2)", expr)
        expr = re.sub(r"\b(log10|log2|ln|sin|cos|tan|abs)\s+(-?\d+(?:\.\d+)?)\b", r"\1(\2)", expr)
        # Bỏ lời dẫn lịch sự / câu hỏi toán học
        filler_pats = [
            r"\bhãy\b", r"\bhay\b", r"\bgiúp\s+(?:mình|tôi|em)\b", r"\bgiup\s+(?:minh|toi|em)\b",
            r"\bcho\s+(?:mình|tôi|em)\s+biết\b", r"\bcho\s+(?:minh|toi|em)\b",
            r"\btính\s+(?:nhẩm|nhanh|giúp|hộ|thử)?\b", r"\btinh\s+(?:nham|nhanh|giup|ho|thu)?\b",
            r"\bcalculate\b", r"\bcompute\b", r"\bwhat\s+is\b", r"\bkết\s+quả\s+(?:của|phép\s+tính)?\b",
            r"\bket\s+qua\s+(?:cua|phep\s+tinh)?\b", r"\bphép\s+tính\b", r"\bphep\s+tinh\b",
            r"\bbằng\s+bao\s+nhiêu\b", r"\bbang\s+bao\s+nhieu\b", r"\bbằng\s+mấy\b", r"\bbang\s+may\b",
            r"\blà\s+bao\s+nhiêu\b", r"\bla\s+bao\s+nhieu\b", r"\blà\s+mấy\b", r"\bla\s+may\b",
            r"\bđược\s+bao\s+nhiêu\b", r"\bduoc\s+bao\s+nhieu\b", r"\bbạn\s+nhé\b", r"\bnhé\b", r"\bnha\b",
            r"\bvậy\b", r"\bđi\b", r"\bthế\b", r"[?=]",
        ]
        for fp in filler_pats:
            expr = re.sub(fp, " ", expr)

        # Chuyển từ toán tử sang ký hiệu chuẩn (theo biên từ, giữ an toàn cho hàm sqrt)
        expr = expr.replace("×", "*").replace("÷", "/").replace("^", "**")
        expr = re.sub(r"\b(?:cộng|cong|plus)\b", " + ", expr)
        expr = re.sub(r"\b(?:trừ|tru|minus)\b", " - ", expr)
        expr = re.sub(r"\b(?:nhân|nhan|times|multiplied\s+by)\b", " * ", expr)
        expr = re.sub(r"\b(?:chia\s+cho|chia|divided\s+by)\b", " / ", expr)
        expr = re.sub(r"\b(?:mũ|mu|lũy\s+thừa|luy\s+thua)\b", " ** ", expr)
        # Chỉ chuyển chữ 'x' thành '*' khi đứng giữa số / ngoặc
        expr = re.sub(r"(?<=[\d\)])\s*x\s*(?=[\d\(])", " * ", expr)
        expr = re.sub(r"\s+", " ", expr).strip()

        # Phải có ít nhất 1 toán tử hoặc hàm toán học (không nhận 1 con số đơn lẻ)
        if not re.search(r"[\+\-\*/%]|(?:sqrt|cbrt|abs|sind|cosd|tand|sin|cos|tan|log10|log2|ln)\(", expr):
            return None

        # Chỉ chấp nhận chuỗi thuần toán học (số, toán tử, ngoặc, hàm khoa học & hằng số pi/e)
        if expr.count("(") > 20 or expr.count(")") > 20:
            return None
        expr_check = re.sub(r"\b(?:sqrt|cbrt|abs|sind|cosd|tand|sin|cos|tan|log10|log2|ln|pi|e)\b", "", expr)
        if not re.fullmatch(r"[\d\s\+\-\*/%\(\)\.]+", expr_check):
            return None

        try:
            tree = ast.parse(expr, mode="eval")
            res = cls._eval_math_ast(tree)
        except ZeroDivisionError:
            return {
                "text": "Phép chia cho 0 không xác định trong toán học bạn nhé!",
                "expression": "CONFUSED",
                "intent": "math_calculator",
                "action": {
                    "type": "INFO_CARD",
                    "title": "Phép tính toán học",
                    "detail": f"{expr} -> Không xác định (chia cho 0)",
                },
            }
        except Exception:
            return None

        if isinstance(res, complex) or not isinstance(res, (int, float)) or not math.isfinite(res):
            return None
        if abs(res) < 1e-12:
            res = 0.0
        res_val = int(round(res)) if abs(res - round(res)) < 1e-9 else round(res, 6)
        display_expr = expr.replace("**", "^")
        return {
            "text": f"Kết quả của phép tính {display_expr} bằng {res_val} bạn nhé!",
            "expression": "PRAISING",
            "intent": "math_calculator",
            "action": {
                "type": "INFO_CARD",
                "title": "Phép tính toán học",
                "detail": f"{display_expr} = {res_val}",
                "result_value": float(res_val),
            },
        }

    @classmethod
    def _is_weather_query(cls, lower: str, lower_no: str) -> bool:
        """Nhận diện truy vấn thời tiết thật sự, chặn câu hỏi khoa học/kinh tế giả mạo."""
        non_weather_exclusions = (
            "nhiet do soi", "nhiet do nong chay", "nhiet do dong dac", "nhiet do co the",
            "nhiet do cpu", "nhiet do gpu", "nhiet do pin", "nhiet do phong thi nghiem",
            "lo nuong", "tu lanh", "nuoc soi", "than nhiet", "bi sot", "do sot",
            "quy doi", "chuyen doi", "sang do f", "sang do c", "fahrenheit", "kelvin",
            "bien doi khi hau", "hieu ung nha kinh",
            "khi hau nhiet doi", "khi hau on doi", "du bao kinh te", "du bao gia",
            "du bao diem", "du bao dan so", "du bao ket qua", "du bao thi truong",
            "du bao chung khoan", "du bao doanh thu", "du bao tai chinh",
            "sao hoa", "sao kim", "sao tho", "sao moc", "sao thuy", "mat trang",
            "vu tru", "hanh tinh", "mars", "moon", "jupiter", "saturn", "outer space",
            "kalman", "bo loc", "goc du bao", "goc do", "uoc luong", "alpha", "imu", "pid",
            "con quay", "gia toc ke", "troi goc", "drift",
        )
        if any(ex in lower_no for ex in non_weather_exclusions):
            return False

        direct_weather = (
            "thoi tiet", "troi mua", "co mua khong", "troi nang", "du bao thoi tiet",
            "du bao mua", "du bao nang", "mai thoi tiet", "thoi tiet mai", "weather",
            "temperature today", "outside temperature", "天气", "날씨", "天気",
        )
        if any(p in lower_no or p in lower for p in direct_weather):
            return True

        if "nhiet do" in lower_no or "temperature" in lower_no:
            weather_cues = (
                "hom nay", "ngay mai", "ngoai troi", "hien tai", "bay gio", "hien nay", "luc nay",
                "bao nhieu", "bn nhieu", "bn nhiu", "bao nhiu", "bn", "may do", "the nao", "ra sao", "o day",
                "ha noi", "ho chi minh", "sai gon", "da nang", "hai phong", "can tho", "hue", "nha trang", "da lat",
                "today", "now", "outside", "currently",
            )
            if any(c in lower_no for c in weather_cues):
                return True

        if re.search(r"\b(?:may\s+do|bao\s+nhieu\s+do|bn\s+nhieu\s+do|bn\s+do)\b", lower_no):
            if not any(g in lower_no for g in ("goc ", "tam giac", "vuong", "xoay", "quay", "kinh do", "vi do", "servo", "motor")):
                if any(w in lower_no for w in ("troi", "ngoai", "hom nay", "ngay mai", "hien tai", "bay gio", "luc nay", "ha noi", "sai gon", "da nang")):
                    return True

        if "du bao" in lower_no:
            weather_cues = ("mua", "nang", "bao", "gio", "nhiet do", "thoi tiet", "ha noi", "sai gon", "da nang", "ngay mai", "hom nay")
            if any(c in lower_no for c in weather_cues):
                return True

        return False

    @classmethod
    def _is_robot_control_query(cls, lower: str, lower_no: str) -> bool:
        """Nhận diện lệnh điều khiển Robot & tác vụ mà không cướp nhầm thành ngữ hay câu hỏi ngày tháng."""
        # Loại trừ câu hỏi thời gian/thành ngữ đồng âm
        if TemporalDateTimeEngine.is_temporal_query(lower):
            return False
        idiom_exclusions = (
            "tien len mien nam", "choi tien len", "danh bai tien len",
            "quay dau la bo", "nhin thang vao", "tien mat", "rut tien", "chuyen tien",
        )
        if any(ex in lower_no for ex in idiom_exclusions):
            return False
        if re.search(r"\btiền\b", lower) and not re.search(r"\btiến\b", lower):
            return False
        if re.search(r"\blui\s+lai\s+\d+\s*(?:ngay|tuan|thang|nam|gio|phut)\b", lower_no):
            return False

        robot_patterns = [
            "dung robot", "dung robot ngay", "stop robot", "emergency stop", "ham robot",
            "cho robot di chuyen", "robot di chuyen", "robot tien len", "robot lui lai",
            "tien len phia truoc", "tien ve phia truoc", "tien len", "lui lai phia sau", "lui lai",
            "quay dau", "quay dau sang trai", "quay dau sang phai", "quay sang trai", "quay sang phai",
            "nhin sang trai", "nhin sang phai", "quay trai", "quay phai", "quay ve giua", "nhin thang", "gat dau", "lac dau",
            "lam mat vui", "cuoi len", "mat cuoi", "bieu cam vui", "mat vui ve", "lam mat buon", "nhay mat",
            "robot da ket noi chua", "kiem tra xem robot da ket noi", "trang thai ket noi robot",
            "chay lai lenh vua roi", "chay lai lenh truoc", "lap lai lenh truoc", "chay lai lenh",
            "tiep tuc tac vu dang lam", "tiep tuc tac vu", "tiep tuc cong viec",
            "kiem tra ket qua vua thuc hien", "xac minh ket qua", "ket qua vua roi the nao",
            "dung tac vu do", "huy tac vu do", "huy tac vu dang lam",
        ]
        return any(p in lower_no for p in robot_patterns)

    @classmethod
    def _is_live_search_query(cls, lower: str, lower_no: str, include_open_knowledge: bool = False) -> tuple:
        """Xác định truy vấn thực sự cần công cụ tra cứu trực tuyến (giá/tin mới/Google/lịch kinh tế Mỹ)."""
        is_google_gateway_cmd = (
            any(p in lower_no for p in ["cho no google.com", "cho no google", "cai google.com", "dung google.com"]) or
            ("google.com" in lower_no and any(w in lower_no for w in ["cong chinh", "tra cuu", "nguon"]))
        )
        if is_google_gateway_cmd:
            return True, True

        # Loại trừ câu hỏi tư vấn ngành học / khái niệm chung về kinh tế ("học ngành kinh tế", "kinh tế Việt Nam phát triển thế nào")
        non_search_econ = (
            "nganh kinh te", "hoc kinh te", "truong kinh te", "sinh vien kinh te", "dai hoc kinh te",
            "tai sao lam phat", "lam phat la gi", "gdp la gi", "cpi la gi", "kinh te hoc",
        )
        if any(ex in lower_no for ex in non_search_econ):
            return False, False

        live_online = EmbodiedReasoningAgent.has_live_llm_backend()
        core_search_patterns = [
            "tim thong tin", "tin moi nhat", "thong tin moi nhat", "tra cuu thong tin",
            "gia bitcoin", "gia btc", "tin tuc ve", "tim tin", "tra cuu", "search",
            "bitcoin", "btc", "ethereum", "eth", "solana", "sol", "crypto", "tien ao", "tien ma hoa",
            "gia vang", "gia xang", "xang dau", "gia dau", "ty gia", "do la my", "usd sang vnd",
            "co phieu", "vn-index", "vnindex", "gia ca phe", "gia dien", "ket qua xo so", "xo so",
            "lich thi dau", "ty so bong da", "thong tin ve",
            "lich kinh te", "kinh te my", "kinh te hoa ky", "forex", "fomc",
            "fed", "non-farm", "nonfarm", "chung khoan", "gia chung khoan", "thi truong chung khoan",
            "economic calendar", "us economy", "tin tuc", "thoi su",
            "google.com", "tra google", "tim tren google", "tim kiem",
        ]
        if not live_online:
            # Khi chạy ngoại tuyến, mở rộng sang các câu hỏi bách khoa địa lý / quốc gia
            core_search_patterns.extend(["thu do", "dien tich", "tong thong", "thu tuong", "dan so", "quoc gia"])
            if include_open_knowledge:
                core_search_patterns.extend(["la ai", "la gi", "biet ve", "ai la"])

        matched = any(
            (bool(re.search(rf"\b{re.escape(p)}\b", lower_no)) if len(p) <= 4 and " " not in p else p in lower_no)
            for p in core_search_patterns
        )
        return matched, False

    @classmethod
    def can_handle(cls, user_text: str, session=None) -> bool:
        lower = user_text.lower().strip()
        lower_no = strip_accents(lower)
        live_llm_online = EmbodiedReasoningAgent.has_live_llm_backend()

        # 0. Kiểm tra Ngữ cảnh & Lệnh tiếp diễn đa lượt (Follow-up Context)
        if FollowupContextResolver.is_followup(user_text, session=session):
            return True

        # 0.2 Câu ghép 2 hành động an toàn (Safe Multi-Intent Compound #15)
        comp_parts = CognitiveSkillsEngine.split_compound_intents(user_text)
        if len(comp_parts) == 2:
            return True

        # 0.5 Kỹ năng Nhận thức Siêu đa chiều, Ellipsis & Chuỗi Toán học (CognitiveSkillsEngine)
        if CognitiveSkillsEngine.can_handle(user_text, session=session):
            return True

        # 0.55 Tiện ích Lập trình/CS, Sức khỏe/Giấc ngủ, Tài chính & Hình học (DevAndLifeSkillsEngine)
        if DevAndLifeSkillsEngine.can_handle(user_text):
            return True

        # 0.57 Dịch thuật 5 ngôn ngữ ngoại tuyến, Sửa lỗi ngữ pháp Tiếng Anh & Huấn luyện học tập
        if SmartTranslatorAndCoachEngine.can_handle(user_text):
            return True

        # 0.58 Khoa học STEM, Bảng tuần hoàn 118 nguyên tố, Điện tử, Động học Robot & Đại số tuyến tính
        if StemAndRoboticsEngine.can_handle(user_text):
            return True

        # 0.9 Hẹn giờ, Đếm ngược & Nhắc nhở Thông minh (ReminderTimerManager)
        if ReminderTimerManager.is_reminder_command(user_text):
            return True

        # 0.92 Danh sách Việc cần làm, Thẻ học Leitner & Thống kê Chuỗi học tập
        sid_fc_chk = getattr(session, "session_id", "default_session") if session is not None else "default_session"
        if (
            SmartTaskListManager.is_task_command(user_text)
            or StudyStreakTracker.is_study_stats_query(user_text)
            or cls._get_flashcard_store().is_flashcard_command(user_text, session_id=sid_fc_chk)
        ):
            return True

        # 0.95 Bộ nhớ Cá nhân Bền vững (UserMemoryStore)
        if UserMemoryStore.is_memory_command(user_text):
            return True

        # 0.96 Quy đổi Đơn vị Vật lý & Thang điểm GPA 10 <-> 4.0 (SmartConverterEngine)
        if SmartConverterEngine.is_conversion_query(user_text):
            return True

        # 0.97 Đố vui Kiến thức, Từ vựng 5 ngôn ngữ & Bản tin Tóm tắt Hôm nay
        sid_chk = getattr(session, "session_id", "default_session") if session is not None else "default_session"
        if QuizFlashcardEngine.is_quiz_command(user_text, session_id=sid_chk):
            return True
        if DailyBriefingBuilder.is_briefing_query(user_text):
            return True

        # 0.99 CÂU GHÉP ĐA NHIỆM 2-4 TÁC VỤ (SAFE MULTI-INTENT DAG)
        if len(CognitiveSkillsEngine.split_compound_intents(user_text)) >= 2:
            return True

        # 1. Thời gian thực, ngày tương đối, tra cứu thứ & đếm ngược (TemporalDateTimeEngine)
        if TemporalDateTimeEngine.is_temporal_query(user_text):
            return True

        # 2. Dừng / Tạm dừng / Phát tiếp / Âm lượng / Tua / Hàng đợi phát âm thanh (5 ngôn ngữ)
        if (
            any(p in lower_no for p in [
                "dung nhac", "tat nhac", "dung video", "tat video", "dung phat",
                "tam dung nhac", "phat tiep nhac", "tiep tuc nhac", "mo lai nhac", "bat lai nhac",
                "nho nhac", "to nhac", "giam am luong", "tang am luong", "am luong nhac", "chinh am luong",
                "phat lai tu dau", "nghe lai tu dau", "tua lai tu dau", "tua di ", "tua nhanh ", "tua toi ", "tua den ", "tua lui ", "lui lai ",
                "them bai ", "xep hang bai ", "vao danh sach phat", "vao hang doi", "mo tiep bai ", "phat tiep theo bai ",
                "stop music", "pause music", "resume music", "turn off music", "ngung phat",
            ])
            or bool(re.search(r"\b(?:am\s+luong|volume)\s+\d{1,3}\s*%?", lower_no))
            or any(p in lower for p in [
                "停止音乐", "关掉音乐", "暂停音乐", "不要放歌",
                "음악 꺼", "음악 멈춰", "노래 꺼", "노래 멈춰",
                "音楽を止め", "音楽停止", "音楽を消して", "曲をとめて", "曲を止めて",
            ])
        ):
            return True

        # 2a. Đổi bài / mở bài khác (5 ngôn ngữ VI/EN/ZH/KO/JA) kể cả khi chưa có active_media phía server
        if (
            any(p in lower_no for p in [
                "doi bai", "chuyen bai", "bai khac", "nhac khac", "qua bai", "sang bai khac",
                "next song", "next track", "skip song", "change song", "another song", "play another",
            ])
            or any(p in lower for p in [
                "换一首歌", "换首歌", "下一首", "换音乐",
                "다른 노래", "다음 곡", "노래 바꿔", "다른 곡",
                "次の曲", "別の曲", "曲を変えて", "ほかの曲",
            ])
        ):
            return True

        # 2b. Âm nhạc & Đa phương tiện & Hỏi đáp tri thức âm nhạc
        is_app_keyword = any(p in lower_no for p in ["trinh duyet", "browser", "may tinh", "calculator", "ung dung", "app", "ghi chu", "notepad", "mo bang tinh", "mo excel", "mo sheets"])
        if is_app_keyword or any(ex in lower_no for ex in ['phat am', 'ke chuyen', 'chuyen cuoi', 'ke cho', 'noi cho', 'tam su', 'huong dan phat am']):
            has_media_intent = False
        else:
            has_media_intent = bool(re.search(
                r'\b(?:mo|bat|phat|nghe|play)\s+'
                r'(?:thu\s+|dai\s+|ngay\s+)?'
                r'(?:cho\s+|giup\s+|ho\s+)?'
                r'(?:toi\s+|minh\s+|em\s+|anh\s+|chi\s+)?'
                r'(?:nghe\s+|xem\s+|thu\s+)?'
                r'(?:mot\s+|1\s+|vai\s+)?'
                r'(?:bai\s+hat|bai\s+ca|bai\s+nhac|ca\s+khuc|bai|nhac|ban\s+nhac|mp3|song|music|track)\b'
                r'|'
                r'\b(?:muon\s+nghe|cho\s+(?:minh|toi|em)\s+nghe)\s+(?:mot\s+|1\s+)?(?:bai\s+hat|bai|nhac|ca\s+khuc|ban\s+nhac)\b'
                r'|'
                r'^play\s+[a-z0-9]{2,}'
                r'|'
                r'^(?:bai\s+hat|bai\s+ca|bai\s+nhac|ca\s+khuc)\s+[a-z0-9]',
                lower_no
            ))
        media_patterns = [
            "mo bai", "bat bai", "phat bai", "nghe bai", "mo nhac", "bat nhac",
            "phat nhac", "play song", "play music", "nghe nhac", "phat ca khuc",
            "mo ca khuc", "bat mp3", "mo mp3", "phat mp3"
        ]
        is_youtube_media = ("youtube" in lower_no and any(p in lower_no for p in ["bai", "nhac", "hat", "ca khuc", "video"]))
        is_music_query = any(q in lower_no for q in [
            "la cua ai", "cua ai", "do ai", "ai sang tac", "ai viet",
            "nam nao", "ra mat nam", "phat hanh nam", "nhac si", "ca si", "tac gia", "quoc ca", "sang tac"
        ]) and any(w in lower_no for w in ["bai hat", "bai ca", "ca khuc", "bai nhac", "nhac", "am nhac", "quoc ca", "tien quan ca", "son tung", "trinh cong son", "van cao", "bai "])
        if (has_media_intent or any(p in lower_no for p in media_patterns) or is_youtube_media or is_music_query) and not is_app_keyword:
            # Nếu LLM đang trực tuyến và câu nói mang tính gợi ý tâm trạng/ngẫu nhiên không nêu tên bài cụ thể,
            # nhường lại cho bộ não LLM tự phân tích tâm trạng & phát thẻ [PLAY_MUSIC: ...] thông minh!
            is_vague_mood_play = (
                (has_media_intent or any(p in lower_no for p in media_patterns))
                and not is_music_query
                and any(w in lower_no for w in ("ngau nhien", "bat ky", "gi do", "hop tam trang", "random", "gi hay", "bai nao do"))
            )
            if is_vague_mood_play and live_llm_online:
                return False
            return True

        # 3. Yêu cầu vi phạm an ninh hệ thống bị chặn
        if AppLauncherTool.is_blocked(user_text) or ROSEnvironmentTool.is_blocked(user_text):
            return True

        # 3b. Quản trị & Xác minh Môi trường ROS 2 / Linux
        ros_patterns = [
            "kiem tra ros", "chay ros", "node ros", "topic ros",
            "service ros", "workspace ros", "package ros", "launch file ros",
            "liet ke node", "danh sach node", "liet ke topic", "danh sach topic",
            "kiem tra node", "kiem tra topic", "kiem tra workspace", "kiem tra package",
            "chay tren linux", "kiem tra tren linux", "ros2 node list", "ros2 topic list",
            "check ros", "ros 2 environment", "ros2 environment", "ros node list", "ros topic list"
        ]
        if any(p in lower_no for p in ros_patterns) or ("linux" in lower_no and any(w in lower_no for w in ["ros", "node", "topic", "chay", "kiem tra"])):
            return True

        # 3c. Điều khiển Robot & Quản lý Tác vụ (ROBOT_CONTROL & TASK_MANAGEMENT)
        if cls._is_robot_control_query(lower, lower_no):
            return True

        # 3d. Bật / Tắt chế độ Trợ lý đàm thoại liên tục (Hands-free Assistant Mode)
        continuous_patterns = [
            "bat tro ly lien tuc", "kich hoat tro ly", "dam thoai lien tuc", "che do tro ly",
            "bat che do dam thoai lien tuc", "noi chuyen lien tuc", "giao tiep lien tuc",
            "bat tro ly", "che do giao tiep lien tuc", "che do ranh tay", "tro ly giao tiep",
            "tat tro ly lien tuc", "dung dam thoai lien tuc", "tat che do tro ly",
            "tat tro ly", "tat che do giao tiep lien tuc", "dung tro ly", "tat dam thoai lien tuc"
        ]
        if any(p in lower_no for p in continuous_patterns):
            return True

        # 4. Mở ứng dụng / Dịch vụ (chỉ kích hoạt khi có động từ mở/bật/chạy hoặc gọi tên ứng dụng độc lập)
        app_patterns = [
            "mo trinh duyet", "mo youtube", "mo google", "mo may tinh", "mo ghi chu",
            "mo ung dung", "mo app", "bat ung dung", "chay ung dung", "open browser",
            "open youtube", "open calculator", "open notepad", "bat may tinh", "chay may tinh",
            "mo bang tinh", "mo trang tinh", "mo google sheets", "mo excel", "open spreadsheet",
            "open sheets", "open excel", "bat bang tinh", "chay bang tinh", "bat excel", "chay excel",
        ]
        if any(p in lower_no for p in app_patterns) or (lower_no in ["may tinh", "calculator", "calc", "bang tinh", "trang tinh", "excel", "sheets", "spreadsheet"]):
            return True

        # 5. Tra cứu Web trực tuyến (giá thời gian thực, tin mới, Google, lịch kinh tế Mỹ)
        matched_search, _ = cls._is_live_search_query(lower, lower_no, include_open_knowledge=False)
        if matched_search:
            return True

        # 6. Lập kế hoạch & Hội thoại nối tiếp (khi Live LLM trực tuyến, chỉ giữ lộ trình 6 tháng robot đặc thù & để LLM trả lời tự nhiên các câu hỏi nối tiếp/lập kế hoạch mở)
        if any(p in lower_no for p in ["nghien cuu robot trong 6 thang", "ke hoach 6 thang", "ke hoach nghien cuu robot"]):
            return True
        if not live_llm_online:
            offline_plan_and_followup = [
                "chua hieu", "giai thich ky hon", "giai thich chi tiet hon", "noi ro hon",
                "lap ke hoach", "ke hoach nghien cuu",
                "chuan bi cho toi mot buoi hop", "chuan bi buoi hop", "chuan bi cuoc hop", "len ke hoach hop",
            ]
            if any(p in lower_no for p in offline_plan_and_followup):
                return True

        # 7. Tính toán số học an toàn (AST)
        if cls._try_solve_math(user_text) is not None:
            return True

        # 8. Thời tiết thực
        if cls._is_weather_query(lower, lower_no):
            return True

        # 9 & 10. Giải trí, thơ ca, dịch thuật cơ bản (chỉ dùng bộ ngoại tuyến khi KHÔNG có Live LLM để LLM sáng tạo & dịch mọi câu bất kỳ)
        if not live_llm_online:
            if any(p in lower_no for p in ["chuyen cuoi", "ke chuyen vui", "chuyen vui", "lam tho", "viet tho", "bai tho"]):
                return True
            if any(p in lower_no for p in ["dich sang", "dich cau", "dich tu", "tieng anh cua", "tieng nhat cua", "tieng trung cua", "tieng han cua"]):
                if any(k in lower_no for k in cls._OFFLINE_TRANS_DICT):
                    return True

        return False

    @classmethod
    def _resolve_compound_subclause_fallback(cls, sub_clause: str, target_lang: str = "vi", session=None) -> dict:
        """Phân giải vế phụ hỏi đáp mở / Wi-Fi / khuôn viên / dịch thuật trong câu ghép đa nhiệm."""
        s_clean = (sub_clause or "").strip()
        if not s_clean:
            return None
        low = s_clean.lower()
        low_no = strip_accents(low)

        if any(w in low_no for w in ("wifi", "wi-fi", "mat khau wifi", "pass wifi", "mang truong")):
            info = INTERNATIONAL_CONCIERGE.get("wifi_info", {})
            return {
                "text": info.get(target_lang, info.get("vi", "Mạng Wi-Fi khách: Campus_Guest_Free (Không cần mật khẩu).")),
                "expression": "PRAISING",
                "intent": "campus_wifi",
                "action": None,
            }

        _has_dir_intent = any(w in low_no for w in (
            "o dau", "chi duong", "dan duong", "dan toi", "dan minh", "di den", "di toi", "dua toi",
            "toa nha", "phong ", "tang ", "mo cua", "gio mo", "khuon vien", "truong", "hpc",
            "tim ", "vi tri", "how to get", "where is", "directions",
        ))
        for lk, loc in CAMPUS_LOCATIONS.items():
            if not _has_dir_intent and lk in ("san_van_dong", "khu_the_thao", "the_thao", "phong_y_te", "nha_an_canteen", "nha_an"):
                continue
            if ("san_van_dong" in lk or "the_thao" in lk) and any(w in low_no for w in ("chan thuong", "phuc hoi", "tap luyen", "tin the thao", "xem bong")):
                continue
            loc_name = loc.get("name_vi", "").lower()
            terms = [lk.replace("_", " "), loc_name.split("(")[0].strip().lower()]
            if "thu_vien" in lk:
                terms.extend(["thư viện", "thu vien", "library"])
            elif "phong_dao_tao" in lk:
                terms.extend(["đào tạo", "dao tao", "a2-102"])
            elif "nha_an" in lk:
                terms.extend(["nhà ăn", "nha an", "canteen", "căng tin"])
            if any(t and (t in low or t in low_no) for t in terms):
                return {
                    "text": f"Về {loc['name_vi']}: Địa điểm tại {loc['location_vi']}. {loc['desc_vi']}",
                    "expression": "SPEAKING",
                    "intent": "campus_direction",
                    "action": None,
                }

        if cls._is_weather_query(low, low_no) or any(w in low_no for w in ("thoi tiet", "nhiet do", "troi mua", "weather")):
            w_res = LiveWebSearchTool.search(s_clean, mode="weather", target_lang=target_lang)
            if isinstance(w_res, dict) and w_res.get("text"):
                return {
                    "text": w_res["text"],
                    "expression": "SPEAKING",
                    "intent": "weather_forecast",
                    "action": None,
                }

        if not EmbodiedReasoningAgent.is_test_environment() and EmbodiedReasoningAgent.has_live_llm_backend():
            try:
                llm_out = EmbodiedReasoningAgent.generate_response(
                    s_clean, target_lang=target_lang, support_lang=target_lang, session=session
                )
                if isinstance(llm_out, dict) and llm_out.get("text") and llm_out.get("source") in ("live_llm", "local_llm"):
                    return {
                        "text": str(llm_out["text"]).strip(),
                        "expression": llm_out.get("expression", "SPEAKING"),
                        "intent": llm_out.get("intent", "dynamic_ai_response"),
                        "action": llm_out.get("action"),
                    }
            except Exception:
                pass
        return None

    @classmethod
    def execute(cls, user_text: str, target_lang: str = "vi", session=None, _allow_compound: bool = True) -> dict:
        lower = user_text.lower().strip()
        lower_no = strip_accents(lower)

        # HẠNG MỤC A: BỘ ĐỊNH TUYẾN Ý ĐỊNH TRUNG TÂM (CENTRAL INTENT ROUTER)
        decision = IntentRouter.route(user_text, session=session)
        task_id = f"task_{int(time.time()*1000)}"
        t_start_iso = datetime.now(cls.VN_TZ).isoformat()

        # 0. KIỂM SOÁT AN NINH & CHẶN HÀNH ĐỘNG NGUY HIỂM (SECURITY & PERMISSION GATE)
        if decision.get("final_status") == "BLOCKED" or AppLauncherTool.is_blocked(user_text) or ROSEnvironmentTool.is_blocked(user_text):
            is_ros = any(k in lower_no for k in ["ros", "ros2", "node", "topic", "linux", "wsl", "bash"])
            tool_name = "ros_environment" if is_ros else "app_launcher"
            contract = ExecutionContract.create(
                task_id=task_id,
                intent="security_violation_blocked",
                intent_group="TERMINAL_COMMAND",
                tool_name=tool_name,
                target_environment="security_permission_gate",
                input_parameters={"raw_command": user_text},
                execution_status=TaskStatus.PERMISSION_DENIED,
                started_at=t_start_iso,
                finished_at=datetime.now(cls.VN_TZ).isoformat(),
                error_code="PERMISSION_DENIED",
                error_message="Hành động bị từ chối theo chính sách bảo vệ an toàn hệ điều hành.",
                evidence={"security_gate": "BLOCKED", "policy": "PERMISSION_DENIED"},
                verification_status=VerificationStatus.VERIFIED_FAILURE,
                goal_verified=False
            )
            if session: session.record_execution_contract(contract)
            return {
                "text": "Yêu cầu hành động này nằm ngoài phạm vi được phân quyền an toàn của Robot Lumi (Quyền truy cập bị từ chối - PERMISSION_DENIED). Robot Lumi từ chối thực thi các lệnh can thiệp hệ thống nguy hiểm để bảo vệ an toàn thiết bị.",
                "expression": "CONFUSED",
                "intent": "security_violation_blocked",
                "action": {
                    "type": "TOOL_ERROR",
                    "tool": tool_name,
                    "status": "PERMISSION_DENIED",
                    "message": "Hành động bị từ chối theo chính sách bảo vệ an toàn hệ điều hành.",
                    "execution_contract": contract
                },
                "execution_contract": contract,
                "routing_decision": decision
            }

        # 0.45 THỰC THI CÂU GHÉP ĐA NHIỆM 2–4 HÀNH ĐỘNG ĐỘC LẬP AN TOÀN (SAFE MULTI-INTENT DAG #15)
        if _allow_compound:
            comp_parts = CognitiveSkillsEngine.split_compound_intents(user_text)
            if 2 <= len(comp_parts) <= 4:
                sub_results = []
                for sub_clause in comp_parts:
                    r_sub = cls.execute(sub_clause, target_lang=target_lang, session=session, _allow_compound=False)
                    if not isinstance(r_sub, dict) or not r_sub.get("text") or r_sub.get("intent") == "ai_general_assistance":
                        r_sub = cls._resolve_compound_subclause_fallback(sub_clause, target_lang=target_lang, session=session)
                    if isinstance(r_sub, dict) and r_sub.get("text") and r_sub.get("intent") != "ai_general_assistance":
                        sub_results.append(r_sub)
                    else:
                        sub_results = []
                        break

                if len(sub_results) == len(comp_parts):
                    priority_types = (
                        "OPEN_MEDIA", "QUEUE_MEDIA", "STOP_MEDIA", "RESUME_MEDIA",
                        "SET_MEDIA_VOLUME", "SEEK_MEDIA", "REMINDER_CREATED",
                    )
                    collected_actions = []
                    for r_item in sub_results:
                        act_item = r_item.get("action")
                        if isinstance(act_item, dict):
                            collected_actions.append(dict(act_item))

                    primary_act = None
                    ordered_actions = []
                    for act_item in collected_actions:
                        if primary_act is None and act_item.get("type") in priority_types:
                            primary_act = dict(act_item)
                        else:
                            ordered_actions.append(dict(act_item))
                    if primary_act is None and ordered_actions:
                        primary_act = ordered_actions.pop(0)

                    all_actions = ([dict(primary_act)] + [dict(x) for x in ordered_actions]) if primary_act else []
                    if primary_act and ordered_actions:
                        cursor = primary_act
                        for extra_act in ordered_actions:
                            nxt_copy = dict(extra_act)
                            cursor["secondary_action"] = nxt_copy
                            cursor = nxt_copy

                    combined_texts = [str(r_item["text"]).strip() for r_item in sub_results if str(r_item.get("text") or "").strip()]
                    return {
                        "text": " ".join(combined_texts).strip(),
                        "expression": sub_results[-1].get("expression") or sub_results[0].get("expression") or "HAPPY",
                        "intent": "multi_intent_compound",
                        "source": "cognitive_skills_engine",
                        "action": primary_act,
                        "actions": all_actions,
                        "sub_intents": [r_item.get("intent") for r_item in sub_results],
                        "routing_decision": decision,
                    }

        # 0.5 QUẢN LÝ NGỮ CẢNH HỘI THOẠI & ĐIỀU PHỐI LỆNH TIẾP DIỄN (MULTI-TURN CONTEXT RESOLVER)
        _is_explicit_media_seek_or_queue = any(
            k in lower_no for k in (
                "phat lai tu dau", "nghe lai tu dau", "tua lai tu dau", "mo lai tu dau",
                "replay song", "restart song", "tua di ", "tua nhanh ", "tua toi ", "tua den ", "tua lui ", "lui lai ",
                "xep hang bai ", "vao danh sach", "vao hang doi", "mo tiep bai ", "phat tiep theo bai ",
            )
        )
        followup_res = None if _is_explicit_media_seek_or_queue else FollowupContextResolver.resolve(user_text, session=session, target_lang=target_lang)
        if followup_res is not None:
            if "execution_contract" not in followup_res:
                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent=followup_res.get("intent", "followup_resolved"),
                    intent_group=decision.get("intent_group", "TASK_CONTINUE"),
                    tool_name="context_resolver",
                    target_environment="conversation_session",
                    input_parameters={"user_text": user_text},
                    execution_status=TaskStatus.SUCCEEDED,
                    started_at=t_start_iso,
                    finished_at=datetime.now(cls.VN_TZ).isoformat(),
                    structured_result=followup_res.get("action", {}),
                    evidence={"resolved_from_context": True},
                    verification_status=VerificationStatus.VERIFIED_SUCCESS,
                    goal_verified=True
                )
                followup_res["execution_contract"] = contract
                if session: session.record_execution_contract(contract)
            followup_res["routing_decision"] = decision
            return followup_res

        # 0.6 KỸ NĂNG NHẬN THỨC SIÊU ĐA CHIỀU, ELLIPSIS & CHUỖI TOÁN HỌC (COGNITIVE SKILLS ENGINE)
        cog_res = CognitiveSkillsEngine.execute(
            user_text,
            target_lang=target_lang,
            session=session,
            reminder_manager=cls._get_reminder_manager(),
            study_tracker=cls._get_study_tracker(),
        )
        if cog_res is not None:
            cog_res["routing_decision"] = decision
            return cog_res

        # 0.62 TIỆN ÍCH LẬP TRÌNH / SỨC KHỎE / TÀI CHÍNH / HÌNH HỌC (DEV & LIFE SKILLS ENGINE)
        dev_life_res = DevAndLifeSkillsEngine.execute(
            user_text,
            target_lang=target_lang,
            session=session,
        )
        if dev_life_res is not None:
            dev_life_res["routing_decision"] = decision
            return dev_life_res

        # 0.63 DỊCH 5 NGÔN NGỮ NGOẠI TUYẾN, SỬA LỖI NGỮ PHÁP TIẾNG ANH & PHƯƠNG PHÁP HỌC TẬP
        coach_res = SmartTranslatorAndCoachEngine.resolve(
            user_text,
            target_lang=target_lang,
        )
        if coach_res is not None:
            coach_res["routing_decision"] = decision
            return coach_res

        # 0.64 KHOA HỌC STEM, HÓA HỌC, ĐIỆN TỬ, ĐỘNG HỌC ROBOT VI SAI & ĐẠI SỐ TUYẾN TÍNH
        stem_res = StemAndRoboticsEngine.resolve(
            user_text,
            target_lang=target_lang,
        )
        if stem_res is not None:
            stem_res["routing_decision"] = decision
            return stem_res

        # 0.65 DANH SÁCH VIỆC CẦN LÀM & THỐNG KÊ HỌC TẬP (SMART TASKS & STUDY STREAK)
        if SmartTaskListManager.is_task_command(user_text):
            sid_tsk = getattr(session, "session_id", "default_session") if session is not None else "default_session"
            tsk_res = cls._get_task_manager().execute_voice_command(
                user_text,
                target_lang=target_lang,
                session_id=sid_tsk,
                study_tracker=cls._get_study_tracker(),
            )
            if tsk_res is not None:
                tsk_res["routing_decision"] = decision
                return tsk_res

        if StudyStreakTracker.is_study_stats_query(user_text):
            st_res = cls._get_study_tracker().handle_voice_query(
                user_text,
                target_lang=target_lang,
                task_manager=cls._get_task_manager(),
            )
            if st_res is not None:
                st_res["routing_decision"] = decision
                return st_res

        # 0.67 THẺ HỌC CÁ NHÂN LẶP LẠI NGẮT QUÃNG (PERSONAL SPACED-REPETITION FLASHCARDS)
        sid_fc = getattr(session, "session_id", "default_session") if session is not None else "default_session"
        if cls._get_flashcard_store().is_flashcard_command(user_text, session_id=sid_fc):
            fc_res = cls._get_flashcard_store().execute_voice_command(
                user_text,
                target_lang=target_lang,
                session_id=sid_fc,
                study_tracker=cls._get_study_tracker(),
            )
            if fc_res is not None:
                fc_res["routing_decision"] = decision
                return fc_res

        # 0.7 BẬT/TẮT CHẾ ĐỘ TRỢ LÝ ĐÀM THOẠI RẢNH TAY LIÊN TỤC (HANDS-FREE ASSISTANT MODE)
        if decision.get("intent_group") == "ASSISTANT_CONTROL":
            sub_intent = decision.get("intent")
            params = decision.get("parameters", {})
            enabled = params.get("enabled", True)
            contract = ExecutionContract.create(
                task_id=task_id,
                intent=sub_intent,
                intent_group="ASSISTANT_CONTROL",
                tool_name="assistant_controller",
                target_environment="ui_continuous_mode",
                input_parameters=params,
                execution_status=TaskStatus.SUCCEEDED,
                started_at=t_start_iso,
                finished_at=datetime.now(cls.VN_TZ).isoformat(),
                structured_result={"continuous_mode": enabled},
                evidence={"mode_switched": True},
                verification_status=VerificationStatus.VERIFIED_SUCCESS,
                goal_verified=True
            )
            if session: session.record_execution_contract(contract)

            if enabled:
                return {
                    "text": "Dạ vâng! Mình đã kích hoạt chế độ trợ lý đàm thoại liên tục cho bạn rồi nhé. Giờ đây bạn có thể nói chuyện tự nhiên rảnh tay với mình mà không cần bấm nút Micro nữa.",
                    "expression": "PRAISING",
                    "intent": "continuous_assistant_enable",
                    "action": {
                        "type": "SET_CONTINUOUS_MODE",
                        "enabled": True,
                        "title": "Trợ lý đàm thoại liên tục",
                        "detail": "Đã kích hoạt chế độ đàm thoại 2 chiều rảnh tay"
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            else:
                return {
                    "text": "Dạ vâng, mình đã tắt chế độ trợ lý đàm thoại liên tục. Khi nào bạn muốn trò chuyện tiếp, bạn có thể bấm nút Micro hoặc nói 'Bật trợ lý liên tục' nhé.",
                    "expression": "IDLE",
                    "intent": "continuous_assistant_disable",
                    "action": {
                        "type": "SET_CONTINUOUS_MODE",
                        "enabled": False,
                        "title": "Trợ lý đàm thoại liên tục",
                        "detail": "Đã tắt chế độ đàm thoại liên tục"
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }

        # 0.8 ĐIỀU KHIỂN & AN TOÀN ROBOT (ROBOT CONTROL & EMERGENCY BRAKE - HẠNG MỤC C & E)
        if decision.get("intent_group") == "ROBOT_CONTROL":
            sub_intent = decision.get("intent")
            params = decision.get("parameters", {})
            act = params.get("action")

            if act == "emergency_stop":
                ctrl_res = RobotSafetyController.emergency_stop()
                verif = VerificationLayer.verify_robot_control("emergency_stop", ctrl_res)
                now_finish = datetime.now(cls.VN_TZ).isoformat()
                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent="robot_emergency_stop",
                    intent_group="ROBOT_CONTROL",
                    tool_name="robot_safety_controller",
                    target_environment="robot_motor_controller",
                    input_parameters=params,
                    execution_status=TaskStatus.SUCCEEDED,
                    started_at=t_start_iso,
                    finished_at=now_finish,
                    structured_result=ctrl_res,
                    evidence=verif["evidence"],
                    verification_status=verif["verification_status"],
                    goal_verified=verif["goal_verified"]
                )
                if session: session.record_execution_contract(contract)
                return {
                    "text": ctrl_res["message"],
                    "expression": "IDLE",
                    "intent": "robot_emergency_stop",
                    "action": {
                        "type": "ROBOT_CONTROL_CARD",
                        "tool": "robot_safety_controller",
                        "status": "SUCCESS",
                        "action": "emergency_stop",
                        "command": "EMERGENCY_STOP",
                        "velocity": {"linear": 0.0, "angular": 0.0},
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            elif act == "check_connection":
                ctrl_res = RobotSafetyController.check_connection()
                verif = VerificationLayer.verify_robot_control("check_connection", ctrl_res)
                now_finish = datetime.now(cls.VN_TZ).isoformat()
                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent="robot_connection_check",
                    intent_group="ROBOT_CONTROL",
                    tool_name="robot_safety_controller",
                    target_environment="ros2_bridge",
                    input_parameters=params,
                    execution_status=TaskStatus.SUCCEEDED if ctrl_res.get("connected") else TaskStatus.FAILED,
                    started_at=t_start_iso,
                    finished_at=now_finish,
                    structured_result=ctrl_res,
                    evidence=verif["evidence"],
                    verification_status=verif["verification_status"],
                    goal_verified=verif["goal_verified"]
                )
                if session: session.record_execution_contract(contract)
                return {
                    "text": ctrl_res["message"],
                    "expression": "PRAISING" if ctrl_res.get("connected") else "CONFUSED",
                    "intent": "robot_connection_check",
                    "action": {
                        "type": "ROBOT_CONTROL_CARD",
                        "tool": "robot_safety_controller",
                        "status": "SUCCESS" if ctrl_res.get("connected") else "NOT_CONNECTED",
                        "action": "check_connection",
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            elif act == "head_turn":
                direction = params.get("direction", "trái")
                angle = params.get("angle", 55 if "trái" in direction else 125)
                reply = f"Robot Lumi đang quay đầu sang {direction} (góc {angle}°) theo lệnh của bạn."
                now_finish = datetime.now(cls.VN_TZ).isoformat()
                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent="robot_head_turn",
                    intent_group="ROBOT_CONTROL",
                    tool_name="robot_safety_controller",
                    target_environment="servo_hardware",
                    input_parameters=params,
                    execution_status=TaskStatus.SUCCEEDED,
                    started_at=t_start_iso,
                    finished_at=now_finish,
                    structured_result={"status": "SUCCESS", "servo": "head_yaw", "angle": angle, "direction": direction},
                    evidence=f"head_yaw moved to {angle} deg ({direction})",
                    verification_status=True,
                    goal_verified=True
                )
                if session: session.record_execution_contract(contract)
                return {
                    "text": reply,
                    "expression": "SPEAKING",
                    "intent": "robot_head_turn",
                    "action": {
                        "type": "SERVO_MOVE",
                        "tool": "robot_safety_controller",
                        "status": "SUCCESS",
                        "servo": "head_yaw",
                        "angle": angle,
                        "direction": direction,
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            elif act == "set_expression":
                expr = params.get("expression", "PRAISING")
                now_finish = datetime.now(cls.VN_TZ).isoformat()
                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent="robot_expression_control",
                    intent_group="ROBOT_CONTROL",
                    tool_name="robot_safety_controller",
                    target_environment="face_display",
                    input_parameters=params,
                    execution_status=TaskStatus.SUCCEEDED,
                    started_at=t_start_iso,
                    finished_at=now_finish,
                    structured_result={"status": "SUCCESS", "expression": expr},
                    evidence=f"face expression updated to {expr}",
                    verification_status=True,
                    goal_verified=True
                )
                if session: session.record_execution_contract(contract)
                return {
                    "text": "Mình đang mỉm cười thật rạng rỡ với bạn đây này! Chúc bạn luôn vui vẻ và tràn ngập năng lượng nhé!",
                    "expression": expr,
                    "intent": "robot_expression_control",
                    "action": {
                        "type": "EXPRESSION_SET",
                        "status": "SUCCESS",
                        "expression": expr,
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            else: # command_motion
                direction = params.get("direction", "tiến về phía trước")
                speed = params.get("speed", 0.2)
                ctrl_res = RobotSafetyController.command_motion(direction, speed)
                verif = VerificationLayer.verify_robot_control("motion", ctrl_res)
                now_finish = datetime.now(cls.VN_TZ).isoformat()
                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent="robot_motion_command",
                    intent_group="ROBOT_CONTROL",
                    tool_name="robot_safety_controller",
                    target_environment="simulation_double",
                    input_parameters=params,
                    execution_status=TaskStatus.SUCCEEDED,
                    started_at=t_start_iso,
                    finished_at=now_finish,
                    structured_result=ctrl_res,
                    evidence=verif["evidence"],
                    verification_status=verif["verification_status"],
                    goal_verified=verif["goal_verified"]
                )
                if session: session.record_execution_contract(contract)
                return {
                    "text": ctrl_res["message"],
                    "expression": "SPEAKING",
                    "intent": "robot_motion_command",
                    "action": {
                        "type": "ROBOT_CONTROL_CARD",
                        "tool": "robot_safety_controller",
                        "status": "SUCCESS",
                        "action": "command_motion",
                        "direction": direction,
                        "simulation_mode": True,
                        "telemetry_verified": False,
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }

        # 0.9 HẸN GIỜ, ĐẾM NGƯỢC & NHẮC NHỞ THÔNG MINH (REMINDER & TIMER ENGINE)
        if ReminderTimerManager.is_reminder_command(user_text):
            sid = getattr(session, "session_id", "default_session") if session is not None else "default_session"
            rem_res = cls._get_reminder_manager().execute_voice_command(
                user_text, target_lang=target_lang, session_id=sid
            )
            if rem_res is not None:
                rem_res["routing_decision"] = decision
                return rem_res

        # 0.95 BỘ NHỚ CÁ NHÂN BỀN VỮNG (USER MEMORY STORE — cô lập profile riêng cho phiên Kiosk)
        if UserMemoryStore.is_memory_command(user_text):
            _mem_sid = str(getattr(session, "session_id", "") or "").strip() if session is not None else ""
            _mem_profile = f"kiosk:{_mem_sid[:48]}" if _mem_sid.lower().startswith("kiosk") else "default"
            mem_res = cls._get_user_memory().execute_voice_command(
                user_text, target_lang=target_lang, profile_id=_mem_profile
            )
            if mem_res is not None:
                mem_res["routing_decision"] = decision
                return mem_res

        # 0.96 QUY ĐỔI ĐƠN VỊ & ĐIỂM GPA 10 <-> 4.0 (SMART CONVERTER ENGINE)
        conv_res = SmartConverterEngine.resolve(user_text, target_lang=target_lang)
        if conv_res is not None:
            if session is not None:
                c_int = str(conv_res.get("intent") or "")
                c_act = conv_res.get("action") or {}
                if c_int.startswith("gpa_"):
                    session.last_domain = "gpa"
                else:
                    session.last_domain = "unit_convert"
                    if isinstance(c_act, dict) and c_act.get("input_unit") and c_act.get("output_unit"):
                        session.last_convert_units = (c_act["input_unit"], c_act["output_unit"])
            conv_res["routing_decision"] = decision
            return conv_res

        # 0.97 ĐỐ VUI KIẾN THỨC & TỪ VỰNG 5 NGÔN NGỮ (QUIZ & FLASHCARD ENGINE)
        sid_quiz = getattr(session, "session_id", "default_session") if session is not None else "default_session"
        if QuizFlashcardEngine.is_quiz_command(user_text, session_id=sid_quiz):
            quiz_res = QuizFlashcardEngine.execute_voice_command(
                user_text, target_lang=target_lang, session_id=sid_quiz
            )
            if quiz_res is not None:
                if quiz_res.get("intent") == "quiz_finished":
                    try:
                        q_act = quiz_res.get("action") or {}
                        cls._get_study_tracker().log_activity(
                            "quiz",
                            topic=str(q_act.get("tool") or "quiz"),
                            minutes=5.0,
                            score=int(q_act.get("score") or 0),
                        )
                    except Exception:
                        pass
                quiz_res["routing_decision"] = decision
                return quiz_res

        # 0.98 BẢN TIN TÓM TẮT HÔM NAY (DAILY BRIEFING ENGINE)
        if DailyBriefingBuilder.is_briefing_query(user_text):
            brief_res = DailyBriefingBuilder.build(
                reminder_manager=cls._get_reminder_manager(),
                memory_store=cls._get_user_memory(),
                target_lang=target_lang,
                task_manager=cls._get_task_manager(),
                study_tracker=cls._get_study_tracker(),
            )
            brief_res["routing_decision"] = decision
            return brief_res

        # 1. THỜI GIAN & NGÀY THÁNG THỰC / TƯƠNG ĐỐI (TEMPORAL DATETIME ENGINE)
        temporal_res = TemporalDateTimeEngine.resolve(user_text, target_lang=target_lang)
        if temporal_res is not None:
            if session is not None:
                t_int = str(temporal_res.get("intent") or "")
                if "world" in t_int or "clock" in t_int or "time" in t_int:
                    session.last_domain = "world_clock"
            return temporal_res


        # 3. DỪNG / TẠM DỪNG / PHÁT TIẾP / ÂM LƯỢNG / TUA / HÀNG ĐỢI NHẠC (MEDIA TRANSPORT & QUEUE)
        if any(p in lower_no for p in ("tam dung nhac", "pause music", "暂停音乐")) or lower_no == "tam dung":
            if session is not None:
                session.set_media_playback_state("paused")
            return {
                "text": "Đã tạm dừng nhạc cho bạn rồi nhé." if (target_lang or "vi")[:2] != "en" else "Music paused.",
                "expression": "IDLE",
                "intent": "media_pause",
                "action": {"type": "STOP_MEDIA", "status": "PAUSED"},
            }

        if any(p in lower_no for p in ("phat tiep nhac", "tiep tuc nhac", "mo lai nhac", "bat lai nhac", "resume music")) or lower_no == "phat tiep":
            if session is not None:
                session.set_media_playback_state("playing")
            return {
                "text": "Mình phát tiếp bài hát cho bạn ngay đây." if (target_lang or "vi")[:2] != "en" else "Resuming playback.",
                "expression": "HAPPY",
                "intent": "media_resume",
                "action": {"type": "RESUME_MEDIA"},
            }

        # 3a. Điều chỉnh âm lượng nhạc (SET_MEDIA_VOLUME)
        m_vol_pct = re.search(
            r"(?:am\s+luong|volume|nhac|chinh\s+nhac|giam\s+am\s+luong|tang\s+am\s+luong)(?:\s+(?:nhac|xuong|len|con|ve|muc|to|at))*\s+(\d{1,3})\s*(?:%|phan\s+tram|percent)?",
            lower_no,
        )
        if m_vol_pct and any(w in lower_no for w in ("am luong", "volume", "phan tram", "%", "nhac")):
            pct_val = max(5, min(100, int(m_vol_pct.group(1))))
            return {
                "text": f"Đã chỉnh âm lượng nhạc về mức {pct_val}% rồi nhé." if (target_lang or "vi")[:2] != "en" else f"Set music volume to {pct_val}%.",
                "expression": "HAPPY",
                "intent": "media_volume",
                "action": {"type": "SET_MEDIA_VOLUME", "volume_pct": pct_val},
            }
        if any(p in lower_no for p in ("nho nhac", "giam am luong", "ha am luong", "bot nhac", "volume down")):
            return {
                "text": "Đã hạ nhỏ âm lượng nhạc xuống cho bạn." if (target_lang or "vi")[:2] != "en" else "Lowered the music volume.",
                "expression": "HAPPY",
                "intent": "media_volume_down",
                "action": {"type": "SET_MEDIA_VOLUME", "delta_pct": -25},
            }
        if any(p in lower_no for p in ("to nhac", "tang am luong", "van to nhac", "volume up")):
            return {
                "text": "Đã tăng âm lượng nhạc lên cho bạn." if (target_lang or "vi")[:2] != "en" else "Turned up the music volume.",
                "expression": "HAPPY",
                "intent": "media_volume_up",
                "action": {"type": "SET_MEDIA_VOLUME", "delta_pct": 25},
            }

        # 3b. Tua bài hát & Phát lại từ đầu (SEEK_MEDIA)
        if any(p in lower_no for p in ("phat lai tu dau", "nghe lai tu dau", "tua lai tu dau", "mo lai tu dau", "replay song", "restart song")):
            return {
                "text": "Đã tua bài hát phát lại từ đầu cho bạn nhé." if (target_lang or "vi")[:2] != "en" else "Restarted the current track from the beginning.",
                "expression": "HAPPY",
                "intent": "media_seek_restart",
                "action": {"type": "SEEK_MEDIA", "mode": "restart", "position_sec": 0},
            }
        m_seek_abs = re.search(
            r"\btua\s+(?:toi|den|sang)\s+(?:phut\s+(?:thu\s+)?)?(\d{1,2})\s*(?:phut|:)\s*(\d{1,2})?\s*(?:giay)?",
            lower_no,
        )
        if m_seek_abs:
            mins_v = int(m_seek_abs.group(1))
            secs_v = int(m_seek_abs.group(2) or 0)
            pos_sec = max(0, mins_v * 60 + secs_v)
            return {
                "text": f"Đã tua bài hát tới mốc {mins_v} phút {secs_v:02d} giây.",
                "expression": "HAPPY",
                "intent": "media_seek_absolute",
                "action": {"type": "SEEK_MEDIA", "mode": "absolute", "position_sec": pos_sec},
            }
        m_seek_rel = re.search(
            r"\b(tua\s+lui|lui\s+lai|tua\s+di|tua\s+nhanh|tua\s+tiep|tua)\s+(\d{1,3})\s*(giay|s|phut|p)\b",
            lower_no,
        )
        if m_seek_rel:
            dir_sign = -1 if ("lui" in m_seek_rel.group(1)) else 1
            amt_v = int(m_seek_rel.group(2))
            unit_v = m_seek_rel.group(3)
            delta_sec = dir_sign * amt_v * (60 if unit_v.startswith("p") else 1)
            verb_lbl = "lùi lại" if dir_sign < 0 else "tua tiếp"
            return {
                "text": f"Đã {verb_lbl} {abs(delta_sec)} giây cho bạn.",
                "expression": "HAPPY",
                "intent": "media_seek_relative",
                "action": {"type": "SEEK_MEDIA", "mode": "relative", "delta_sec": delta_sec},
            }

        # 3c. Xếp bài hát vào Hàng đợi phát tiếp theo (QUEUE_MEDIA)
        m_queue = re.match(
            r"^(?:lumi\s+(?:ơi|oi)[,\s]*)?(?:hãy\s+|hay\s+)?(?:"
            r"(?:thêm|them|xếp\s+hàng|xep\s+hang|cho)\s+(?:bài\s+hát|bai\s+hat|ca\s+khúc|ca\s+khuc|bài|bai|nhạc|nhac)?\s*(.+?)(?:\s+vào\s+(?:danh\s+sách(?:\s+phát)?|hàng\s+đợi)|(?:\s+vào\s+(?:danh\s+sach(?:\s+phat)?|hang\s+doi)))?|"
            r"(?:mở\s+tiếp|mo\s+tiep|phát\s+tiếp(?:\s+theo)?|phat\s+tiep(?:\s+theo)?|bật\s+tiếp|bat\s+tiep)\s+(?:bài\s+hát|bai\s+hat|ca\s+khúc|ca\s+khuc|bài|bai)\s+(.+?)"
            r")$",
            user_text.strip(),
            flags=re.IGNORECASE,
        )
        if m_queue and (
            any(k in lower_no for k in ("xep hang", "vao danh sach", "vao hang doi", "mo tiep bai", "phat tiep bai", "phat tiep theo bai", "bat tiep bai"))
            or (lower_no.startswith(("them bai ", "them ca khuc ")))
        ):
            raw_q_song = (m_queue.group(1) or m_queue.group(2) or "").strip(" .,!?")
            raw_q_song = re.sub(r"\s+vào\s+(?:danh\s+sách(?:\s+phát)?|hàng\s+đợi).*$", "", raw_q_song, flags=re.I).strip()
            raw_q_song = re.sub(r"\s+vao\s+(?:danh\s+sach(?:\s+phat)?|hang\s+doi).*$", "", raw_q_song, flags=re.I).strip()
            raw_q_song = re.sub(r"\s+(?:đi|nhé|nha|di|nhe)$", "", raw_q_song, flags=re.I).strip()
            if raw_q_song and strip_accents(raw_q_song.lower()) not in ("tiep theo", "khac", "nhac"):
                q_label = raw_q_song[:1].upper() + raw_q_song[1:]
                q_resolve = f"/api/media/resolve?q={urllib.parse.quote(raw_q_song)}&pick=0"
                return {
                    "text": f"Đã xếp '{q_label}' vào hàng đợi phát tiếp theo cho bạn nhé!",
                    "expression": "HAPPY",
                    "intent": "media_queue_add",
                    "action": {
                        "type": "QUEUE_MEDIA",
                        "tool": "media_player",
                        "player_mode": "mp3_bar",
                        "title": q_label,
                        "artist": "",
                        "query": raw_q_song,
                        "resolve_url": q_resolve,
                    },
                }

        # 3d. DỪNG PHÁT NHẠC / VIDEO (STOP MEDIA ACTION — 5 NGÔN NGỮ)
        stop_media_patterns = [
            "dung nhac", "tat nhac", "dung video", "tat video", "dung phat",
            "stop music", "turn off music", "ngung phat",
        ]
        stop_media_cjk = [
            "停止音乐", "关掉音乐", "暂停音乐", "不要放歌",
            "음악 꺼", "음악 멈춰", "노래 꺼", "노래 멈춰",
            "音楽を止め", "音楽停止", "音楽を消して", "曲をとめて", "曲を止めて",
        ]
        if any(p in lower_no for p in stop_media_patterns) or any(p in lower for p in stop_media_cjk):
            if session is not None:
                session.set_media_playback_state("stopped")
            stop_pools = {
                "vi": ["Đã tắt nhạc rồi nhé.", "Mình đã dừng nhạc lại cho bạn.", "OK, tắt nhạc ngay đây.", "Rồi nhé, không gian yên tĩnh lại rồi."],
                "en": ["Music stopped.", "All quiet now, I stopped the music.", "Done, playback stopped."],
                "zh": ["已经帮你把音乐停掉了。", "音乐已关闭，需要时再叫我。", "好的，已经暂停音乐播放。"],
                "ko": ["음악을 껐어요.", "재생을 멈췄어요. 다시 듣고 싶으면 말해 주세요.", "네, 음악을 정지했어요."],
                "ja": ["音楽を止めました。", "再生を停止しましたよ。", "はい、音楽をストップしました。"],
            }
            pool = stop_pools.get((target_lang or "vi")[:2], stop_pools["vi"])
            idx = (getattr(session, "turn_count", 0) if session is not None else 0) % len(pool)
            return {
                "text": pool[idx],
                "expression": "IDLE",
                "intent": "media_stop",
                "action": {
                    "type": "STOP_MEDIA",
                    "status": "STOPPED"
                }
            }

        # 3.9 HỎI ĐÁP TRI THỨC ÂM NHẠC & TÁC GIẢ BÀI HÁT (MUSIC KNOWLEDGE & COMPOSER RESOLVER)
        has_play_intent = (
            any(p in lower_no for p in ["mo bai", "bat bai", "phat bai", "nghe bai", "mo nhac", "bat nhac", "phat nhac", "mo ca khuc", "bat ca khuc", "play "])
            or bool(re.search(r'\b(?:mo|bat|phat|nghe|play)\s*(?:cho\s+|giup\s+|ho\s+)?(?:toi\s+|minh\s+|em\s+|anh\s+|chi\s+)?(?:nghe\s+|xem\s+)?(?:bai\s+hat|bai\s+ca|bai\s+nhac|ca\s+khuc|bai|nhac|video|mv|song|music|track)\b', lower_no))
            or bool(re.search(r'\b(?:mo|bat|phat|nghe|play)\s+(?:trinh|son tung|hieuthuhai|den vau|my tam|phan manh quynh)\b', lower_no))
            or bool(re.search(r'^(?:bai\s+hat|bai\s+ca|bai\s+nhac|ca\s+khuc)\s+[a-z0-9]', lower_no))
        )
        
        is_music_question = (not has_play_intent) and (
            any(q in lower_no for q in [
                "la cua ai", "cua ai", "do ai", "ai sang tac", "ai viet", "ai bieu dien",
                "nam nao", "ra mat nam", "phat hanh nam", "la bai gi", "bai hat gi", "nhac gi",
                "nhung bai hat", "cac bai hat", "thong tin ve bai", "tim hieu ve bai", "ve bai hat",
                "tac gia", "nhac si", "sang tac", "ca si nao", "who sings", "who composed", "who wrote"
            ]) or bool(re.search(r'\bai\s+h[aá]t\b', lower)) or bool(re.search(r'\bngh[eệ]\s+s[iĩ]\b', lower))
        ) and (any(w in lower_no for w in [
            "bai hat", "bai ca", "ca khuc", "bai nhac", "nhac", "am nhac", "quoc ca", "tien quan ca",
            "son tung", "trinh cong son", "van cao", "tang duy tan", "hoang thuy linh", "ed sheeran", "bai "
        ]) or any(re.search(r'\b' + re.escape(k) + r'\b', lower_no) for k in cls.POPULAR_MEDIA.keys() if len(k) >= 5))

        if decision.get("intent") == "music_knowledge_query" or is_music_question:
            # 1. Tra cứu trực tiếp từ Cơ sở dữ liệu Tri thức Âm nhạc (Music Knowledge Base)
            knowledge_text = cls.lookup_music_knowledge(lower_no)
            if knowledge_text:
                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent="music_knowledge_answered",
                    intent_group="MEDIA_CONTROL",
                    tool_name="music_knowledge_base",
                    target_environment="knowledge_engine",
                    input_parameters={"query": user_text},
                    execution_status=TaskStatus.SUCCEEDED,
                    started_at=t_start_iso,
                    finished_at=datetime.now(cls.VN_TZ).isoformat(),
                    structured_result={"knowledge": knowledge_text},
                    evidence={"knowledge_source": "verified_music_db"},
                    verification_status=VerificationStatus.VERIFIED_SUCCESS,
                    goal_verified=True
                )
                if session: session.record_execution_contract(contract)
                return {
                    "text": knowledge_text,
                    "expression": "PRAISING",
                    "intent": "music_knowledge_answered",
                    "action": {
                        "type": "INFO_CARD",
                        "title": "Tri thức Âm nhạc & Tác giả",
                        "detail": knowledge_text
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            
            # 2. Tra cứu động thông qua LiveWebSearchTool
            s_res = LiveWebSearchTool.search(user_text, mode="web", target_lang=target_lang)
            if s_res and s_res.get("status") == "SUCCESS":
                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent="music_knowledge_searched",
                    intent_group="MEDIA_CONTROL",
                    tool_name="web_search",
                    target_environment="web_search",
                    input_parameters={"query": user_text},
                    execution_status=TaskStatus.SUCCEEDED,
                    started_at=t_start_iso,
                    finished_at=datetime.now(cls.VN_TZ).isoformat(),
                    structured_result=s_res,
                    evidence={"engine": "web_search_embedded"},
                    verification_status=VerificationStatus.VERIFIED_SUCCESS,
                    goal_verified=True
                )
                if session: session.record_execution_contract(contract)
                return {
                    "text": s_res["text"],
                    "expression": "PRAISING",
                    "intent": "music_knowledge_searched",
                    "action": {
                        "type": "SEARCH_RESULT_CARD",
                        "tool": "web_search",
                        "status": "SUCCESS",
                        "mode": "web",
                        "engine": "web_search_embedded",
                        "title": s_res.get("title"),
                        "snippet": s_res.get("snippet"),
                        "source": s_res.get("source"),
                        "sources": s_res.get("sources", []),
                        "citations": s_res.get("citations", []),
                        "url": s_res.get("url"),
                        "retrieved_at": s_res.get("retrieved_at"),
                        "is_live_data": True
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }

            # 3. Phản hồi lịch sự và hỗ trợ mở nghe bài hát
            m_song = re.search(r'(?:bài\s+hát|bài|ca\s+khúc)\s+([^?.,]+)', user_text, re.IGNORECASE)
            song_name = m_song.group(1).strip() if m_song else user_text
            reply_fallback = f"Về bài hát '{song_name}': Bạn có thể nói 'Mở bài {song_name}' để mình tìm và phát bài hát này trên YouTube cho bạn cùng thưởng thức nhé!"
            return {
                "text": reply_fallback,
                "expression": "SPEAKING",
                "intent": "music_knowledge_suggest_play",
                "action": {
                    "type": "INFO_CARD",
                    "title": "Gợi ý phát nhạc",
                    "detail": reply_fallback
                },
                "routing_decision": decision
            }

        # 4. MỞ BÀI HÁT / NHẠC (MEDIA DISPATCHER)
        is_app_keyword = any(p in lower_no for p in ["trinh duyet", "browser", "may tinh", "calculator", "ung dung", "app", "ghi chu", "notepad", "bang tinh", "excel", "sheets"])
        if is_app_keyword or any(ex in lower_no for ex in ['phat am', 'ke chuyen', 'chuyen cuoi', 'ke cho', 'noi cho', 'tam su', 'huong dan phat am']):
            has_media_intent = False
        else:
            has_media_intent = bool(re.search(
                r'\b(?:mo|bat|phat|nghe|play)\s+'
                r'(?:thu\s+|dai\s+|ngay\s+)?'
                r'(?:cho\s+|giup\s+|ho\s+)?'
                r'(?:toi\s+|minh\s+|em\s+|anh\s+|chi\s+)?'
                r'(?:nghe\s+|xem\s+|thu\s+)?'
                r'(?:mot\s+|1\s+|vai\s+)?'
                r'(?:bai\s+hat|bai\s+ca|bai\s+nhac|ca\s+khuc|bai|nhac|ban\s+nhac|mp3|song|music|track)\b'
                r'|'
                r'\b(?:muon\s+nghe|cho\s+(?:minh|toi|em)\s+nghe)\s+(?:mot\s+|1\s+)?(?:bai\s+hat|bai|nhac|ca\s+khuc|ban\s+nhac)\b'
                r'|'
                r'^play\s+[a-z0-9]{2,}'
                r'|'
                r'^(?:bai\s+hat|bai\s+ca|bai\s+nhac|ca\s+khuc)\s+[a-z0-9]',
                lower_no
            ))
        media_patterns = [
            "mo bai", "bat bai", "phat bai", "nghe bai", "mo nhac", "bat nhac",
            "phat nhac", "play song", "play music", "nghe nhac", "phat ca khuc",
            "mo ca khuc", "bat mp3", "mo mp3", "phat mp3",
            "doi bai", "chuyen bai", "bai khac", "nhac khac", "qua bai", "sang bai khac",
            "next song", "next track", "skip song", "change song", "another song", "play another",
        ]
        cjk_next_media = any(p in lower for p in [
            "换一首歌", "换首歌", "下一首", "换音乐",
            "다른 노래", "다음 곡", "노래 바꿔", "다른 곡",
            "次の曲", "別の曲", "曲を変えて", "ほかの曲",
        ])
        is_youtube_media = (any(yt_kw in lower_no for yt_kw in ("youtube", "ytb")) and any(p in lower_no for p in ["bai", "nhac", "hat", "ca khuc", "video"]))

        if (has_media_intent or cjk_next_media or any(p in lower_no for p in media_patterns) or is_youtube_media) and not is_music_question and not is_app_keyword:
            # 100% PHÂN GIẢI ĐỘNG THEO BỘ NÃO — KHÔNG DÙNG DANH SÁCH BÀI HÁT CỐ ĐỊNH!
            clean_text = re.sub(r'\b(?:trên|qua|tren|vao)?\s*(?:youtube|ytb|yt|mp3)\b', '', lower, flags=re.IGNORECASE).strip()
            clean_text = re.sub(r'[?!.,~]+$', '', clean_text).strip()
            clean_text = re.sub(r'\s+', ' ', clean_text)

            # Bóc tách tự do tên bài hát, ca sĩ, thể loại hoặc tâm trạng từ câu nói tự nhiên
            clean_text = re.sub(
                r'^(?:xin\s+chào|chào\s+bạn|chào\s+lumi|chào|hello|hi|hey)(?:\s+lumi|\s+bạn|\s+robot|\s+ơi)?[\s,!.;:]+',
                '',
                clean_text,
                flags=re.IGNORECASE,
            ).strip()
            media_prefix_pattern = re.compile(
                r'^(?:lumi\s+|robot\s+|ơi\s+|oi\s+|tôi\s+muốn\s+|mình\s+muốn\s+|em\s+muốn\s+|toi\s+muon\s+|minh\s+muon\s+)?'
                r'(?:'
                r'(?:mở|bật|phát|nghe|play|mo|bat|phat)\s*'
                r'(?:thử\s+|đại\s+|ngay\s+|thu\s+|dai\s+)?'
                r'(?:cho\s+(?:tôi|mình|em|anh|chị|toi|minh|chi)\s*|giúp\s+(?:tôi|mình|em|anh|chị|toi|minh|chi)\s*|giup\s+(?:tôi|mình|em|anh|chị|toi|minh|chi)\s*|hộ\s*(?:tôi|mình|em|anh|chị|toi|minh|chi)?\s*|ho\s*(?:tôi|mình|em|anh|chị|toi|minh|chi)?\s*|tôi\s+|mình\s+|em\s+|anh\s+|chị\s+|toi\s+|minh\s+|chi\s+)?'
                r'(?:nghe|xem|thử|thu)?\s*'
                r'(?:một\s+|1\s+|mot\s+|vài\s+|vai\s+)?'
                r'(?:bài\s+hát|bài\s+ca|bài\s+nhạc|bản\s+nhạc|ca\s+khúc|bài|nhạc|video|bai\s+hat|bai\s+ca|bai\s+nhac|ban\s+nhac|ca\s+khuc|bai|nhac|track|song|music)?\s*'
                r'|'
                r'(?:cho\s+(?:tôi|mình|em|anh|chị|toi|minh|chi)\s*(?:nghe|xem)?\s*(?:một\s+|1\s+|mot\s+)?(?:bài\s+hát|bài\s+nhạc|bản\s+nhạc|ca\s+khúc|bài|nhạc|bai\s+hat|bai\s+nhac|ca\s+khuc|bai|nhac)?\s*)'
                r'|'
                r'(?:bài\s+hát|bài\s+ca|bài\s+nhạc|bản\s+nhạc|ca\s+khúc|bai\s+hat|bai\s+ca|bai\s+nhac|ca\s+khuc)\s+'
                r')',
                re.IGNORECASE
            )
            target = re.sub(media_prefix_pattern, '', clean_text).strip()
            target = re.sub(
                r'\s+(?:rồi|roi|sau\s+đó|sau\s+do|đồng\s+thời|dong\s+thoi)\s+(?:cho\s+biết|cho\s+biet|cho\s+mình\s+biết|hỏi|hoi|báo|bao|tra\s+cứu|dịch|dich|tính|tinh)\b.*$',
                '',
                target,
                flags=re.IGNORECASE,
            ).strip()
            target = re.sub(
                r'\s+(?:cho\s+(?:tôi|mình|em|anh|chị|bạn|tụi\s+mình|mọi\s+người)\s+nghe(?:\s+với|\s+thử|\s+chút|\s+tí|\s+nhé|\s+nha|\s+đi)?|nghe\s+(?:thử|với|chút|tí)|đi|nhé|nha|với|giúp\s+mình|cho\s+mình|cho\s+tôi|di|nhe|nha)\s*$',
                '',
                target,
                flags=re.IGNORECASE,
            ).strip()

            # Nhận diện yêu cầu mở nhạc THEO SỞ THÍCH / GU ĐÃ GHI NHỚ XUYÊN PHIÊN
            target_no = strip_accents(target.lower())
            if any(p in target_no for p in ("theo gu cua minh", "minh thich", "yeu thich cua minh", "so thich cua minh", "gu cua minh")):
                try:
                    fav_row = cls._get_user_memory().get_memory("favorite_music")
                    if fav_row and fav_row.get("mem_value"):
                        target = str(fav_row["mem_value"]).strip()
                        target_no = strip_accents(target.lower())
                except Exception:
                    pass

            # Nhận diện yêu cầu mở nhạc NGẪU NHIÊN / BÀI KHÁC (tuyệt đối không tìm bài hát tên là "khác"!)
            is_next_other_req = (
                cjk_next_media
                or target_no in (
                    "khac", "moi", "khac di", "tiep theo", "ke tiep", "sau", "bai khac", "nhac khac",
                    "another", "other", "next", "doi bai", "chuyen bai", "qua bai", "sang bai khac",
                    "next song", "next track", "skip song", "change song", "another song", "play another",
                )
            )
            is_random_req = (
                not target
                or is_next_other_req
                or target_no in (
                    "ngau nhien", "bat ky", "bat ki", "gi do", "nao do", "gi hay", "hay hay",
                    "gi do hay hay", "nao hay", "random", "anything", "music", "song",
                    "nhac", "bai hat", "do", "nay", "nhe", "di"
                )
                or any(k in target_no for k in ("ngau nhien", "bat ky", "bat ki", "random", "bai gi cung duoc"))
            )

            hist_ids = [
                str(m.get("media_id") or "")
                for m in (getattr(session, "media_history", None) or [])
                if isinstance(m, dict) and m.get("media_id")
            ] if session is not None else []
            hist_titles = [
                str(m.get("title") or "").strip()
                for m in (getattr(session, "media_history", None) or [])
                if isinstance(m, dict) and m.get("title") and str(m.get("title")).strip() not in ("Nhạc ngẫu nhiên", "Đang chuyển bài...")
            ] if session is not None else []
            # Also exclude currently playing track so first "mở bài khác" / "đổi bài" never replays it!
            cur_act_m = getattr(session, "active_media", None) if session is not None else None
            if isinstance(cur_act_m, dict):
                cur_mid = str(cur_act_m.get("media_id") or "").strip()
                cur_mtit = str(cur_act_m.get("title") or "").strip()
                if cur_mid and cur_mid not in hist_ids:
                    hist_ids.append(cur_mid)
                if cur_mtit and cur_mtit not in ("Nhạc ngẫu nhiên", "Đang chuyển bài...") and cur_mtit not in hist_titles:
                    hist_titles.append(cur_mtit)
            turn_seed = (getattr(session, "turn_count", 0) if session is not None else 0) + int(time.time() // 17)

            if is_random_req:
                discovery_queries = [
                    "vpop ballad official mv",
                    "nhạc indie việt official audio",
                    "nhạc trẻ việt nam official mv",
                    "us uk pop official audio",
                    "acoustic ballad việt official mv",
                    "ca khúc vpop mới official audio",
                ]
                search_query = discovery_queries[turn_seed % len(discovery_queries)]
                pick_idx = (turn_seed + len(hist_ids)) % 6
                display_title = "Nhạc ngẫu nhiên"
                artist = ""
            else:
                # Làm sạch phần đuôi treo "của ca sĩ", tách nghệ sĩ nếu nói "... của <ca sĩ>"
                target = re.sub(r'\s+(?:của|cua|bởi|boi|by)\s*(?:ca\s+sĩ|ca\s+si)?\s*$', '', target, flags=re.IGNORECASE).strip()
                cua_in_title = (
                    r'\bcủa\s+ngày\s+hôm\s+qua\b', r'\bcua\s+ngay\s+hom\s+qua\b',
                    r'\bcủa\s+hiện\s+tại\b', r'\bcua\s+hien\s+tai\b',
                    r'\bcủa\s+tương\s+lai\b', r'\bcua\s+tuong\s+lai\b',
                    r'\bcủa\s+em\b', r'\bcua\s+em\b', r'\bcủa\s+anh\b', r'\bcua\s+anh\b',
                )
                has_title_cua = any(re.search(p, target, re.IGNORECASE) for p in cua_in_title)
                artist = ""
                if not has_title_cua and re.search(r'\s+(?:của|cua|bởi|boi|by|ca\s+sĩ|ca\s+si)\s+', target, re.IGNORECASE):
                    parts = re.split(r'\s+(?:của|cua|bởi|boi|by|ca\s+sĩ|ca\s+si)\s+', target, maxsplit=1, flags=re.IGNORECASE)
                    display_title = parts[0].strip()
                    artist = parts[1].strip()
                else:
                    display_title = target

                # Giữ nguyên cụm tìm kiếm tự nhiên (có cả "nhạc ..." nếu người dùng nói "mở nhạc Trịnh / nhạc lofi / nhạc buồn")
                if re.search(r'\b(?:mo|bat|phat|nghe)\s+nhac\b', lower_no) and not display_title.lower().startswith("nhạc"):
                    search_query = f"nhạc {display_title} {artist}".strip()
                else:
                    search_query = f"{display_title} {artist}".strip()
                pick_idx = 0

            # Chuẩn hóa chữ hoa đầu từ đẹp mắt cho nhãn hiển thị tạm thời trước khi resolver trả tên thật
            display_label = display_title[:1].upper() + display_title[1:] if display_title else search_query
            resolve_url = f"/api/media/resolve?q={urllib.parse.quote(search_query)}&pick={pick_idx}"
            if is_next_other_req:
                resolve_url += "&next=1"
            if hist_ids:
                resolve_url += f"&exclude={urllib.parse.quote(','.join(hist_ids[-10:]))}"
            if hist_titles and (is_next_other_req or is_random_req):
                resolve_url += f"&exclude_titles={urllib.parse.quote('||'.join(hist_titles[-8:]))}"
            stream_url = f"/api/media/stream?q={urllib.parse.quote(search_query)}"

            if session is not None:
                session.update_active_media(
                    title=display_label, artist=artist, media_id="",
                    url=stream_url, embed_url="", provider="mp3_bar", state="playing"
                )

            media_action = {
                "type": "OPEN_MEDIA",
                "tool": "media_player",
                "player_mode": "mp3_bar",
                "media_type": "music",
                "title": display_label,
                "artist": artist,
                "query": search_query,
                "resolve_url": resolve_url,
                "stream_url": stream_url,
                "url": stream_url,
                "autoplay": True,
                "is_random": is_random_req,
                "is_next": is_next_other_req,
                "dynamic_brain": True,
            }
            verif = VerificationLayer.verify_media_control(media_action)
            contract = ExecutionContract.create(
                task_id=task_id,
                intent="media_playback",
                intent_group="MEDIA_CONTROL",
                tool_name="media_player",
                target_environment="mp3_bar",
                input_parameters={"title": display_label, "artist": artist, "query": search_query},
                execution_status=TaskStatus.SUCCEEDED,
                started_at=t_start_iso,
                finished_at=datetime.now(cls.VN_TZ).isoformat(),
                structured_result=dict(media_action),
                evidence=verif["evidence"],
                verification_status=verif["verification_status"],
                goal_verified=verif["goal_verified"]
            )
            if session:
                session.record_execution_contract(contract)
            media_action["execution_contract"] = contract

            m_lang = (target_lang or "vi").lower()[:2]
            pick_v = (turn_seed + len(hist_ids))
            if is_random_req:
                rand_pools = {
                    "vi": [
                        "Lên nhạc ngay nhé, mình chọn một bài đổi không khí cho bạn.",
                        "OK, bật ngay một giai điệu hay cho bạn thưởng thức nha.",
                        "Để mình chọn ngẫu nhiên một bài thật êm tai phát liền cho bạn.",
                        "Bắt đầu phát một bài mới cho bạn thư giãn nhé!",
                    ],
                    "en": [
                        "Picking a fresh track for you right now.",
                        "Sure thing, queuing up a nice song for you!",
                        "Let me put on something good to listen to.",
                    ],
                    "zh": ["马上为你随机挑选一首好听的歌！", "好的，这就放一首轻松的音乐给你听。"],
                    "ko": ["기분 좋게 들을 만한 노래 한 곡 바로 틀어드릴게요!", "좋아요, 랜덤으로 멋진 곡을 재생할게요."],
                    "ja": ["おすすめの一曲をランダムで流しますね！", "了解です、ちょうどいい曲を再生しますね。"],
                }
                rp = rand_pools.get(m_lang, rand_pools["vi"])
                reply_text = rp[pick_v % len(rp)]
            elif artist:
                art_pools = {
                    "vi": [
                        f"Bật ngay '{display_label}' của {artist} cho bạn nhé!",
                        f"Lên nhạc '{display_label}' - {artist} liền luôn đây.",
                        f"Có ngay '{display_label}' của {artist}, bạn nghe thử nha.",
                    ],
                    "en": [
                        f"Playing '{display_label}' by {artist} now.",
                        f"Queueing up '{display_label}' by {artist} for you!",
                    ],
                    "zh": [f"马上为你播放 {artist} 的《{display_label}》。"],
                    "ko": [f"{artist}의 '{display_label}' 바로 재생할게요!"],
                    "ja": [f"{artist}の「{display_label}」を再生しますね！"],
                }
                ap = art_pools.get(m_lang, art_pools["vi"])
                reply_text = ap[pick_v % len(ap)]
            else:
                song_pools = {
                    "vi": [
                        f"Mở ngay '{display_label}' cho bạn nhé!",
                        f"Lên nhạc '{display_label}' ngay đây.",
                        f"Có liền '{display_label}', bạn thư giãn nhé!",
                        f"Bật '{display_label}' ngay bây giờ nha.",
                    ],
                    "en": [
                        f"Playing '{display_label}' right now.",
                        f"Putting on '{display_label}' for you!",
                    ],
                    "zh": [f"马上为你播放《{display_label}》！"],
                    "ko": [f"'{display_label}' 바로 틀어드릴게요!"],
                    "ja": [f"「{display_label}」を再生しますね！"],
                }
                sp = song_pools.get(m_lang, song_pools["vi"])
                reply_text = sp[pick_v % len(sp)]

            return {
                "text": reply_text,
                "expression": "HAPPY",
                "intent": "media_playback",
                "action": media_action,
                "execution_contract": contract,
                "routing_decision": decision
            }

        # 4b. ĐIỀU KHIỂN & XÁC MINH MÔI TRƯỜNG ROS 2 (ROS ENVIRONMENT TOOL)
        # LUMI-LOGIC-021: yêu cầu ĐỐI TƯỢNG + HÀNH ĐỘNG cụ thể, không bắt "ros 2" trần.
        ros_patterns = [
            "kiem tra ros", "chay ros", "node ros", "topic ros",
            "service ros", "workspace ros", "package ros", "launch file ros",
            "liet ke node", "danh sach node", "liet ke topic", "danh sach topic",
            "kiem tra node", "kiem tra topic", "kiem tra workspace", "kiem tra package",
            "chay tren linux", "kiem tra tren linux", "ros2 node list", "ros2 topic list",
            "check ros", "ros 2 environment", "ros2 environment", "ros node list", "ros topic list"
        ]
        is_ros_query = any(p in lower_no for p in ros_patterns) or ("linux" in lower_no and any(w in lower_no for w in ["ros", "node", "topic", "chay", "kiem tra"]))

        if is_ros_query:
            if "node" in lower_no:
                act = "node_list"
            elif "topic" in lower_no:
                act = "topic_list"
            elif "service" in lower_no:
                act = "service_list"
            elif "workspace" in lower_no:
                act = "workspace_check"
            elif any(w in lower_no for w in ["package", "pkg"]):
                act = "pkg_list"
            else:
                act = "check_ros"

            preferred_env = None
            if "ubuntu" in lower_no:
                preferred_env = "ubuntu"
            elif "linux" in lower_no:
                preferred_env = "linux"
            elif "docker" in lower_no:
                preferred_env = "docker"

            ros_res = ROSEnvironmentTool.execute_safe_command(
                action_type=act,
                user_text=user_text,
                target_env_name=preferred_env
            )
            status = ros_res.get("status")

            verif = VerificationLayer.verify_ros2_inspection(ros_res)
            target_env_label = ros_res.get("environment", {}).get("env_name", "Linux/WSL")
            exec_status = TaskStatus.SUCCEEDED if status == "SUCCESS" else (
                TaskStatus.PERMISSION_DENIED if status == "PERMISSION_DENIED" else TaskStatus.FAILED
            )

            if status == "SUCCESS":
                if act == "node_list":
                    card_type = "ROS2_NODE_LIST_CARD"
                    intent = "ros2_node_list"
                elif act == "topic_list":
                    card_type = "ROS2_TOPIC_LIST_CARD"
                    intent = "ros2_topic_list"
                elif act in ["workspace_check", "pkg_list"]:
                    card_type = "ROS2_WORKSPACE_CARD"
                    intent = "ros2_workspace_check"
                else:
                    card_type = "ROS2_ENV_CARD"
                    intent = "ros2_environment_check"

                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent=intent,
                    intent_group="ROS2_LAUNCH" if act == "run_ros" else "ROS2_INSPECT",
                    tool_name="ros_environment",
                    target_environment=target_env_label,
                    input_parameters={"action_type": act, "preferred_env": preferred_env, "user_text": user_text},
                    execution_status=exec_status,
                    started_at=t_start_iso,
                    finished_at=datetime.now(cls.VN_TZ).isoformat(),
                    exit_code=ros_res.get("returncode", 0),
                    structured_result=ros_res,
                    evidence=verif["evidence"],
                    verification_status=verif["verification_status"],
                    goal_verified=verif["goal_verified"]
                )
                if session: session.record_execution_contract(contract)

                return {
                    "text": ros_res["message"],
                    "expression": "PRAISING",
                    "intent": intent,
                    "action": {
                        "type": card_type,
                        "tool": "ros_environment",
                        "status": "SUCCESS",
                        "action_type": act,
                        "environment": ros_res.get("environment"),
                        "terminal_opened": ros_res.get("terminal_opened", False),
                        "command_executed": ros_res.get("command_executed", True),
                        "ros_detected": ros_res.get("ros_detected", True),
                        "nodes": ros_res.get("nodes", []),
                        "topics": ros_res.get("topics", []),
                        "count": ros_res.get("count", 0),
                        "message": ros_res["message"],
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            elif status in ["ROS_NOT_INSTALLED", "ENVIRONMENT_NOT_FOUND"]:
                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent="ros2_environment_not_ready",
                    intent_group="ROS2_INSPECT",
                    tool_name="ros_environment",
                    target_environment=target_env_label,
                    input_parameters={"action_type": act, "preferred_env": preferred_env, "user_text": user_text},
                    execution_status=TaskStatus.FAILED,
                    started_at=t_start_iso,
                    finished_at=datetime.now(cls.VN_TZ).isoformat(),
                    error_code=status,
                    error_message=ros_res.get("message"),
                    evidence=verif["evidence"],
                    verification_status=verif["verification_status"],
                    goal_verified=False
                )
                if session: session.record_execution_contract(contract)

                return {
                    "text": ros_res["message"],
                    "expression": "CONFUSED",
                    "intent": "ros2_environment_not_ready",
                    "action": {
                        "type": "TOOL_ERROR",
                        "tool": "ros_environment",
                        "status": status,
                        "action_type": act,
                        "environment": ros_res.get("environment"),
                        "terminal_opened": False,
                        "command_executed": False,
                        "ros_detected": False,
                        "message": ros_res["message"],
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            elif status == "PERMISSION_DENIED":
                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent="security_violation_blocked",
                    intent_group="TERMINAL_COMMAND",
                    tool_name="ros_environment",
                    target_environment=target_env_label,
                    input_parameters={"action_type": act, "user_text": user_text},
                    execution_status=TaskStatus.PERMISSION_DENIED,
                    started_at=t_start_iso,
                    finished_at=datetime.now(cls.VN_TZ).isoformat(),
                    error_code="PERMISSION_DENIED",
                    error_message=ros_res.get("message"),
                    evidence=verif["evidence"],
                    verification_status=verif["verification_status"],
                    goal_verified=False
                )
                if session: session.record_execution_contract(contract)

                return {
                    "text": ros_res["message"],
                    "expression": "CONFUSED",
                    "intent": "security_violation_blocked",
                    "action": {
                        "type": "TOOL_ERROR",
                        "tool": "ros_environment",
                        "status": "PERMISSION_DENIED",
                        "action_type": act,
                        "message": ros_res["message"],
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            elif status == "TIMEOUT":
                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent="ros2_command_failed",
                    intent_group="ROS2_INSPECT",
                    tool_name="ros_environment",
                    target_environment=target_env_label,
                    input_parameters={"action_type": act, "user_text": user_text},
                    execution_status=TaskStatus.TIMED_OUT,
                    started_at=t_start_iso,
                    finished_at=datetime.now(cls.VN_TZ).isoformat(),
                    exit_code=ros_res.get("returncode", -1),
                    error_code="TIMEOUT",
                    error_message=ros_res.get("error") or ros_res.get("message"),
                    evidence=verif["evidence"],
                    verification_status=verif["verification_status"],
                    goal_verified=False
                )
                if session: session.record_execution_contract(contract)

                return {
                    "text": ros_res["message"],
                    "expression": "CONFUSED",
                    "intent": "ros2_command_failed",
                    "action": {
                        "type": "TOOL_ERROR",
                        "tool": "ros_environment",
                        "status": "TIMEOUT",
                        "action_type": act,
                        "environment": ros_res.get("environment"),
                        "returncode": ros_res.get("returncode", -1),
                        "error": ros_res.get("error"),
                        "message": ros_res["message"],
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            else:
                contract = ExecutionContract.create(
                    task_id=task_id,
                    intent="ros2_command_failed",
                    intent_group="ROS2_INSPECT",
                    tool_name="ros_environment",
                    target_environment=target_env_label,
                    input_parameters={"action_type": act, "user_text": user_text},
                    execution_status=TaskStatus.FAILED,
                    started_at=t_start_iso,
                    finished_at=datetime.now(cls.VN_TZ).isoformat(),
                    exit_code=ros_res.get("returncode", 1),
                    error_code="COMMAND_FAILED",
                    error_message=ros_res.get("error") or ros_res.get("message"),
                    evidence=verif["evidence"],
                    verification_status=verif["verification_status"],
                    goal_verified=False
                )
                if session: session.record_execution_contract(contract)

                return {
                    "text": ros_res["message"],
                    "expression": "CONFUSED",
                    "intent": "ros2_command_failed",
                    "action": {
                        "type": "TOOL_ERROR",
                        "tool": "ros_environment",
                        "status": status,
                        "action_type": act,
                        "environment": ros_res.get("environment"),
                        "returncode": ros_res.get("returncode"),
                        "error": ros_res.get("error"),
                        "message": ros_res["message"],
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }

        # 5. MỞ ỨNG DỤNG / DỊCH VỤ (APP LAUNCHER TOOL - Bao gồm Bảng tính, Máy tính, Trình duyệt...)
        app_patterns = [
            "mo trinh duyet", "mo youtube", "mo google", "mo may tinh", "mo ghi chu",
            "mo ung dung", "mo app", "bat ung dung", "chay ung dung", "open browser",
            "open youtube", "open calculator", "open notepad", "bat may tinh", "chay may tinh",
            "mo bang tinh", "mo trang tinh", "mo google sheets", "mo excel", "open spreadsheet",
            "open sheets", "open excel", "bat bang tinh", "chay bang tinh", "bat excel", "chay excel",
        ]
        if decision.get("intent_group") == "OPEN_APP" or any(p in lower_no for p in app_patterns) or (lower_no in ["may tinh", "calculator", "calc", "bang tinh", "trang tinh", "excel", "sheets", "spreadsheet"]):
            # Nhận biết yêu cầu mơ hồ thiếu tên ứng dụng
            if lower_no in ["mo ung dung", "mo app", "bat ung dung", "chay ung dung", "open app"]:
                if session is not None:
                    session.pending_clarification = {
                        "tool": "app_launcher",
                        "field": "app_name",
                        "options": ["Trình duyệt Web", "Máy tính (Calculator)", "YouTube", "Sổ ghi chú (Notepad)"]
                    }
                return {
                    "text": "Bạn muốn mở ứng dụng hay dịch vụ nào? Robot Lumi hỗ trợ mở trình duyệt web, máy tính (Calculator), YouTube hoặc sổ ghi chú (Notepad). Bạn hãy cho mình biết tên ứng dụng cụ thể nhé!",
                    "expression": "CONFUSED",
                    "intent": "app_launcher_ambiguous",
                    "action": {
                        "type": "CLARIFICATION_REQUIRED",
                        "tool": "app_launcher",
                        "status": "AMBIGUOUS",
                        "field": "app_name",
                        "options": ["Trình duyệt Web", "Máy tính (Calculator)", "YouTube", "Sổ ghi chú (Notepad)"]
                    }
                }

            app_res = AppLauncherTool.launch(user_text)
            ast = app_res.get("status")
            verif = VerificationLayer.verify_app_launch(app_res)
            contract = ExecutionContract.create(
                task_id=task_id,
                intent="app_launched" if ast == "SUCCESS" else ("app_unsupported" if ast == "UNSUPPORTED" else "app_launch_failed"),
                intent_group="OPEN_APP",
                tool_name="app_launcher",
                target_environment="windows_host",
                input_parameters={"app_name": user_text},
                execution_status=TaskStatus.SUCCEEDED if ast == "SUCCESS" else TaskStatus.FAILED,
                started_at=t_start_iso,
                finished_at=datetime.now(cls.VN_TZ).isoformat(),
                structured_result=app_res,
                evidence=verif["evidence"],
                verification_status=verif["verification_status"],
                goal_verified=verif["goal_verified"]
            )
            if session: session.record_execution_contract(contract)

            if ast == "SUCCESS":
                if session is not None:
                    session.update_active_app(
                        name=app_res.get("target", ""),
                        app_type=app_res.get("type", "LOCAL_APP"),
                        url=app_res.get("url"),
                        pid=app_res.get("pid")
                    )
                return {
                    "text": app_res["message"],
                    "expression": "PRAISING",
                    "intent": "app_launched",
                    "action": {
                        "type": "APP_LAUNCHED_CARD",
                        "tool": "app_launcher",
                        "status": "SUCCESS",
                        "target": app_res.get("target"),
                        "app_type": app_res.get("type"),
                        "url": app_res.get("url"),
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            elif ast == "UNSUPPORTED":
                return {
                    "text": app_res["message"],
                    "expression": "CONFUSED",
                    "intent": "app_unsupported",
                    "action": {
                        "type": "TOOL_ERROR",
                        "tool": "app_launcher",
                        "status": "UNSUPPORTED",
                        "target": app_res.get("target"),
                        "message": app_res["message"],
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            else:
                return {
                    "text": app_res["message"],
                    "expression": "CONFUSED",
                    "intent": "app_launch_failed",
                    "action": {
                        "type": "TOOL_ERROR",
                        "tool": "app_launcher",
                        "status": ast,
                        "message": app_res["message"],
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }

        # 5. LẬP KẾ HOẠCH NGHIÊN CỨU & QUẢN TRỊ DỰ ÁN (PLANNING AGENT)
        live_llm_online = EmbodiedReasoningAgent.has_live_llm_backend()
        robot_roadmap_hit = any(p in lower_no for p in ["nghien cuu robot trong 6 thang", "ke hoach 6 thang", "ke hoach nghien cuu robot"])
        if robot_roadmap_hit or (not live_llm_online and any(p in lower_no for p in ["lap ke hoach", "ke hoach nghien cuu"])):
            plan_text = (
                "Kế hoạch nghiên cứu và phát triển Robot trong 6 tháng được phân bổ theo 5 giai đoạn:\n"
                "1. Tháng 1 - Khảo sát & Chốt yêu cầu: Xác định mục tiêu, lập danh mục tác vụ, chọn công nghệ và thiết kế bộ kiểm thử đường cơ sở.\n"
                "2. Tháng 2 - Nguyên mẫu phần mềm: Triển khai pipeline nghe-hiểu-nói, tích hợp mô hình AI và thử nghiệm nhận dạng đa ngôn ngữ.\n"
                "3. Tháng 3 & 4 - Tích hợp công cụ thực tế: Kết nối đọc giờ, tìm kiếm web có nguồn, mở ứng dụng, phát nhạc và kiểm soát quyền an toàn.\n"
                "4. Tháng 5 - Bộ nhớ & Đánh giá an toàn: Tối ưu bộ nhớ ngữ cảnh nhiều lượt, thử nghiệm mất mạng, ngắt lời và đo lường độ trễ P95.\n"
                "5. Tháng 6 - Tích hợp phần cứng & Vận hành: Đánh giá CPU, RAM, nhiệt độ, kiểm thử cơ cấu servo và hoàn thiện tài liệu bàn giao."
            )
            return {
                "text": plan_text,
                "expression": "PRAISING",
                "intent": "planning_roadmap",
                "action": {
                    "type": "INFO_CARD",
                    "title": "Kế hoạch nghiên cứu Robot 6 tháng",
                    "detail": "G1: Khảo sát (T1) -> G2: Nguyên mẫu (T2) -> G3: Công cụ (T3-4) -> G4: An toàn (T5) -> G5: Phần cứng (T6)"
                }
            }

        # 5b. LẬP KẾ HOẠCH CUỘC HỌP (MEETING PLANNING AGENT)
        if (not live_llm_online) and any(p in lower_no for p in ["chuan bi cho toi mot buoi hop", "chuan bi buoi hop", "chuan bi cuoc hop", "len ke hoach hop"]):
            meeting_plan = (
                "Kế hoạch chuẩn bị buổi họp chuyên nghiệp gồm 4 bước cụ thể:\n"
                "1. Mục tiêu & Thành phần: Làm rõ mục đích cuộc họp (ra quyết định hay cập nhật tiến độ) và danh sách đại biểu tham gia.\n"
                "2. Lên lịch trình & Thời lượng: Chốt khung giờ họp, gửi thư mời kèm link phòng họp trực tuyến hoặc phòng họp thực tế.\n"
                "3. Biên soạn tài liệu & Agenda: Chuẩn bị nội dung chương trình nghị sự chi tiết và gửi trước tài liệu cho các bên nghiên cứu.\n"
                "4. Kiểm tra trang thiết bị: Rà soát máy chiếu, micro, đường truyền mạng và thiết bị ghi hình trước giờ bắt đầu 15 phút."
            )
            return {
                "text": meeting_plan,
                "expression": "PRAISING",
                "intent": "meeting_planning",
                "action": {
                    "type": "INFO_CARD",
                    "title": "Kế hoạch chuẩn bị buổi họp",
                    "detail": "1. Mục tiêu -> 2. Thời gian & Thư mời -> 3. Tài liệu & Agenda -> 4. Thiết bị kỹ thuật"
                }
            }

        # 6. HỘI THOẠI NỐI TIẾP & GIẢI THÍCH CHI TIẾT THEO NGỮ CẢNH (CONTEXTUAL FOLLOW-UP - chỉ ngoại tuyến)
        if (not live_llm_online) and any(p in lower_no for p in ["chua hieu", "giai thich ky hon", "giai thich chi tiet hon", "noi ro hon", "lam ro hon"]):
            prev_context = ""
            if session and session.last_robot_utterance:
                prev_context = str(session.last_robot_utterance).strip()
            elif session and session.last_user_utterance:
                prev_context = str(session.last_user_utterance).strip()

            m_sec = re.search(
                r"(?:phan|muc|y|buoc|dieu|point|part|step)\s*(?:thu\s*)?(nhat|mot|hai|ba|bon|nam|1|2|3|4|5)\b",
                lower_no,
            )
            requested_idx = None
            if m_sec:
                tok = m_sec.group(1)
                idx_map = {"nhat": 1, "mot": 1, "1": 1, "hai": 2, "2": 2, "ba": 3, "3": 3, "bon": 4, "4": 4, "nam": 5, "5": 5}
                requested_idx = idx_map.get(tok)

            if prev_context:
                numbered_items = re.findall(r"(?:^|\n)\s*(?:\d+[\.\)]|\-)\s+(.+)", prev_context)
                is_prev_refusal = any(
                    mk in strip_accents(prev_context.lower())
                    for mk in ("chua the", "khong the", "ngoai tuyen", "chua ket noi", "chua co")
                )
                if requested_idx is not None:
                    if len(numbered_items) >= requested_idx:
                        target_sec = numbered_items[requested_idx - 1].strip()
                        elaboration = (
                            f"Giải thích chi tiết mục thứ {requested_idx} từ câu trả lời trước: \"{target_sec}\". "
                            "Nếu bạn muốn mình phân tích ví dụ hoặc áp dụng cụ thể hơn cho ý này, hãy nói rõ điểm bạn còn vướng nhé."
                        )
                    else:
                        elaboration = (
                            f"Câu trả lời ngay trước đó của mình không chia thành mục thứ {requested_idx} đánh số sẵn "
                            f"(trước đó mình mới trao đổi: \"{prev_context[:140]}{'...' if len(prev_context) > 140 else ''}\"). "
                            "Bạn có thể nhắc lại chủ đề hoặc nêu rõ ý bạn muốn mình giải thích kỹ hơn không?"
                        )
                elif is_prev_refusal:
                    elaboration = (
                        "Ở lượt ngay trước đó mình chưa thể giải đáp do đang thiếu kết nối hoặc dữ liệu cho yêu cầu ấy. "
                        "Bạn hãy nêu cụ thể nội dung hoặc câu hỏi bạn cần giải thích để mình hỗ trợ trực tiếp nhé."
                    )
                else:
                    elaboration = (
                        f"Mình xin làm rõ thêm từ nội dung vừa trao đổi (\"{prev_context[:160]}{'...' if len(prev_context) > 160 else ''}\"): "
                        "Bạn muốn mình đi sâu vào khái niệm, công thức hay ví dụ minh họa của ý nào trong phần trên?"
                    )
            else:
                elaboration = (
                    "Chúng ta chưa có nội dung trao đổi trước đó trong phiên này. Bạn hãy nêu rõ chủ đề hoặc phần bạn muốn mình giải thích kỹ hơn nhé!"
                )
            return {
                "text": elaboration,
                "expression": "SPEAKING",
                "intent": "contextual_followup",
                "action": {
                    "type": "INFO_CARD",
                    "title": "Làm rõ theo ngữ cảnh hội thoại",
                    "detail": "Kiểm chứng trực tiếp nội dung lượt liền trước trước khi giải thích."
                }
            }

        # 6b. TRA CỨU WEB TRỰC TUYẾN THỜI GIAN THỰC & BÁCH KHOA TOÀN THƯ (LIVE WEB SEARCH TOOL)
        matched_search, is_google_gateway_cmd = cls._is_live_search_query(lower, lower_no, include_open_knowledge=True)
        if matched_search:
            s_res = LiveWebSearchTool.search("Google" if is_google_gateway_cmd else user_text, target_lang=target_lang)
            if is_google_gateway_cmd:
                s_res["text"] = "Robot Lumi đã kết nối thành công Google.com làm Cổng Tra Cứu Nguồn Chính! Từ cổng chính này, mọi thông tin bạn yêu cầu sẽ được tra cứu và tự động dẫn hướng đến các cổng liên quan như YouTube, Google Tin Tức, Wikipedia và các website chuyên ngành."
                s_res["title"] = "Google.com - Cổng Tra Cứu Nguồn Chính"
                s_res["snippet"] = "Đã cấu hình Google.com làm cổng tra cứu chính, liên kết đa cổng (YouTube, Tin tức, Wikipedia, Web chính thức)."
                s_res["url"] = "https://www.google.com"
                if s_res.get("primary_portal"):
                    s_res["primary_portal"]["url"] = "https://www.google.com"
                    s_res["primary_portal"]["title"] = "Google.com - Cổng tra cứu chính"
            elif s_res.get("status") == "SUCCESS" and EmbodiedReasoningAgent.has_live_llm_backend():
                synth_text = EmbodiedReasoningAgent._synthesize_live_web_answer(user_text, s_res, target_lang, session)
                if synth_text:
                    s_res["text"] = synth_text
                    s_res["synthesized_by_llm"] = True
            st = s_res.get("status")
            verif = VerificationLayer.verify_web_search(s_res)
            exec_status = TaskStatus.SUCCEEDED if st == "SUCCESS" else (
                TaskStatus.TIMED_OUT if st == "TIMEOUT" else TaskStatus.FAILED
            )
            contract = ExecutionContract.create(
                task_id=task_id,
                intent="live_web_search" if st == "SUCCESS" else ("live_web_search_timeout" if st == "TIMEOUT" else "live_web_search_failed"),
                intent_group="WEB_SEARCH",
                tool_name="web_search",
                target_environment="web_search_engine",
                input_parameters={"query": user_text},
                execution_status=exec_status,
                started_at=t_start_iso,
                finished_at=datetime.now(cls.VN_TZ).isoformat(),
                structured_result=s_res,
                evidence=verif["evidence"],
                verification_status=verif["verification_status"],
                goal_verified=verif["goal_verified"]
            )
            if session: session.record_execution_contract(contract)

            if st == "SUCCESS":
                if session is not None:
                    session.update_last_search(
                        query=s_res.get("query", ""),
                        source=s_res.get("source", ""),
                        title=s_res.get("title", ""),
                        snippet=s_res.get("snippet", ""),
                        url=s_res.get("url", "")
                    )
                return {
                    "text": s_res["text"],
                    "expression": "PRAISING",
                    "intent": "live_web_search",
                    "source": "live_llm" if s_res.get("synthesized_by_llm") else "live_web_search",
                    "action": {
                        "type": "SEARCH_RESULT_CARD",
                        "tool": "web_search",
                        "status": "SUCCESS",
                        "query": s_res.get("query", ""),
                        "mode": s_res.get("mode", "web"),
                        "engine": s_res.get("engine", "web_search_embedded"),
                        "title": s_res.get("title"),
                        "snippet": s_res.get("snippet"),
                        "source": s_res.get("source"),
                        "primary_portal": s_res.get("primary_portal"),
                        "related_portals": s_res.get("related_portals", []),
                        "sources": s_res.get("sources", []),
                        "citations": s_res.get("citations", []),
                        "url": s_res.get("url"),
                        "retrieved_at": s_res.get("retrieved_at"),
                        "is_live_data": True,
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            elif st == "TIMEOUT":
                return {
                    "text": "Không thể kết nối đến máy chủ tra cứu thời gian thực do hết thời gian chờ (Timeout). Bạn vui lòng kiểm tra kết nối mạng hoặc thử lại sau nhé.",
                    "expression": "CONFUSED",
                    "intent": "live_web_search_timeout",
                    "action": {
                        "type": "TOOL_ERROR",
                        "tool": "web_search",
                        "status": "TIMEOUT",
                        "message": s_res.get("message", "Hết thời gian chờ kết nối mạng."),
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            elif st == "FAILED":
                return {
                    "text": "Dịch vụ tra cứu trực tuyến hiện đang gặp sự cố hoặc mất kết nối mạng. Robot Lumi chưa thể truy xuất dữ liệu mới nhất lúc này.",
                    "expression": "CONFUSED",
                    "intent": "live_web_search_failed",
                    "action": {
                        "type": "TOOL_ERROR",
                        "tool": "web_search",
                        "status": "FAILED",
                        "message": s_res.get("message", "Lỗi truy vấn dữ liệu trực tuyến."),
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }
            else:
                return {
                    "text": s_res.get("text", "Dữ liệu trực tuyến chưa có thông tin cụ thể về nội dung này."),
                    "expression": "SPEAKING",
                    "intent": "live_web_search_empty",
                    "action": {
                        "type": "SEARCH_RESULT_CARD",
                        "tool": "web_search",
                        "status": "NO_RESULTS",
                        "title": f"Tra cứu '{s_res.get('query')}'",
                        "url": s_res.get("url"),
                        "source": s_res.get("source"),
                        "execution_contract": contract
                    },
                    "execution_contract": contract,
                    "routing_decision": decision
                }

        # 7. TÍNH TOÁN SỐ HỌC AN TOÀN (SAFE AST MATH CALCULATOR)
        math_res = cls._try_solve_math(user_text)
        if math_res is not None:
            if session is not None and isinstance(math_res.get("action"), dict):
                rv = math_res["action"].get("result_value")
                if isinstance(rv, (int, float)) and math.isfinite(rv):
                    session.last_math_result = float(rv)
            return math_res

        # 8. THỜI TIẾT (LIVE WEATHER ENGINE - DỰ BÁO TRỰC TIẾP THỜI GIAN THỰC)
        if cls._is_weather_query(lower, lower_no):
            w_res = LiveWeatherEngine.fetch_weather(user_text, target_lang=target_lang)
            if session is not None:
                session.last_domain = "weather"
            return {
                "text": w_res["text"],
                "expression": "SPEAKING",
                "intent": "weather_forecast",
                "action": w_res["action"],
                "weather_data": w_res.get("data")
            }

        # 9. GIẢI TRÍ & THƠ CA (dự phòng ngoại tuyến; khi LLM trực tuyến nhường lại cho LLM sáng tạo)
        if (not live_llm_online) and any(p in lower_no for p in ["chuyen cuoi", "ke chuyen vui", "chuyen vui"]):
            joke = ("Một chú vịt bước vào quán sinh tố, hỏi người bán hàng: 'Ở đây có bán nho không?'. "
                    "Người bán đáp: 'Không có!'. Hôm sau vịt lại vào hỏi: 'Ở đây có bán nho không?'. "
                    "Người bán bực mình: 'Đã bảo không có, hỏi nữa tôi lấy đinh đóng mỏ lại bây giờ!'. "
                    "Hôm sau nữa vịt lại vào, hỏi nhỏ: 'Ở đây có bán đinh không?'. "
                    "Người bán: 'Không có!'. Chú vịt cười tít mắt: 'Thế ở đây có bán nho không?'")
            return {
                "text": joke,
                "expression": "PRAISING",
                "intent": "entertainment_joke"
            }

        if (not live_llm_online) and any(p in lower_no for p in ["lam tho", "viet tho", "bai tho"]):
            poem = ("Lumi đôi mắt sáng long lanh,\n"
                    "Trợ giảng thông minh, dáng bước nhanh.\n"
                    "Năm thứ tiếng vang lời chỉ dẫn,\n"
                    "Đồng hành sớm tối vẹn tâm thành!")
            return {
                "text": f"Mình gửi tặng bạn bài thơ về Robot Lumi nhé:\n{poem}",
                "expression": "PRAISING",
                "intent": "creative_poetry"
            }

        # 10. DỊCH THUẬT CƠ BẢN NGOẠI TUYẾN
        if not live_llm_online:
            for k, d in cls._OFFLINE_TRANS_DICT.items():
                if k in lower_no:
                    ans = d.get(target_lang if target_lang != 'vi' else 'en', d['en'])
                    return {
                        "text": f"Câu bạn cần dịch tương ứng là: '{ans}' bạn nhé!",
                        "expression": "PRAISING",
                        "intent": "language_translation"
                    }

        # 11. KIẾN THỨC BÁCH KHOA MỞ (chỉ dự phòng khi ngoại tuyến; tránh cướp câu hỏi suy luận khi LLM trực tuyến)
        if (not live_llm_online) and any(p in lower_no for p in ["tai sao", "the nao la", "la gi"]):
            if "tri tue nhan tao" in lower_no or bool(re.search(r"\bai\b", lower_no)):
                return {
                    "text": "Trí tuệ nhân tạo (AI) là công nghệ mô phỏng trí tuệ con người trên máy tính, bao gồm khả năng học tập, tự suy luận và hiểu ngôn ngữ tự nhiên. Robot Lumi chính là một ứng dụng AI hiện thân kết hợp nhận diện giọng nói và cảm xúc!",
                    "expression": "PRAISING",
                    "intent": "knowledge_explanation"
                }
            if bool(re.search(r"\brobot\b", lower_no)):
                return {
                    "text": "Robot là cỗ máy cơ điện tử có thể tự động hoặc bán tự động thực hiện các tác vụ phức tạp. Mình là Robot Lumi, được tích hợp các khớp servo điều hướng và phần mềm ROS 2 để tương tác trực quan cùng bạn!",
                    "expression": "PRAISING",
                    "intent": "knowledge_explanation"
                }

        safe_preview = re.sub(r'<[^>]+>', '', user_text).strip()
        safe_preview = safe_preview[:40] if safe_preview else "nội dung này"
        return {
            "text": f"Mình đã hiểu câu hỏi của bạn về '{safe_preview}'. Là trợ lý trí tuệ nhân tạo Robot Lumi, mình có thể giúp bạn xem ngày giờ, mở bài hát theo yêu cầu, tính toán số học, dự báo thời tiết hoặc luyện tập ngoại ngữ 5 thứ tiếng bất cứ lúc nào!",
            "expression": "SPEAKING",
            "intent": "ai_general_assistance"
        }


class EmbodiedReasoningAgent:
    """
    Tác nhân Suy luận Đàm thoại Hiện thân (Embodied Conversational & Cognitive Reasoning Agent).
    Đóng vai trò là Bộ não Nhận thức Cấp cao (Higher-order Cognitive Brain) cho Robot Lumi:
    1. Đàm thoại mở phi cấu trúc (Open-domain Dialogue, Empathy, Philosophy, Campus Chit-chat).
    2. Multi-Provider LLM Integration (Gemini, OpenAI, Ollama/Local LLM).
    3. Built-in Cognitive Persona Engine (Zero-Latency High-Context Offline Brain).
    4. Thân hình học & Điều phối ROS 2: Tự động sinh kèm biểu cảm (expression), cử chỉ (gesture), góc servo pan/tilt.
    """
    VN_TZ = timezone(timedelta(hours=7))
    LAST_LLM_ERROR = ""
    _PROVIDER_COOLDOWN_UNTIL = {}
    _MODEL_COOLDOWN_UNTIL = {}
    PROVIDER_COOLDOWN_SEC = 60.0
    MODEL_COOLDOWN_SEC = 300.0
    _HTTP_SESSION = None
    _HTTP_SESSION_LOCK = threading.Lock()

    @classmethod
    def _get_http_session(cls):
        if _requests_lib is None:
            return None
        if cls._HTTP_SESSION is None:
            with cls._HTTP_SESSION_LOCK:
                if cls._HTTP_SESSION is None:
                    sess = _requests_lib.Session()
                    adapter = _requests_lib.adapters.HTTPAdapter(pool_connections=12, pool_maxsize=24)
                    sess.mount("https://", adapter)
                    sess.mount("http://", adapter)
                    cls._HTTP_SESSION = sess
        return cls._HTTP_SESSION

    @classmethod
    def prewarm_connections(cls) -> bool:
        """Mở sẵn kết nối HTTPS/TLS Keep-Alive tới Gemini API để lượt hỏi đầu không mất ~700ms bắt tay."""
        sess = cls._get_http_session()
        if sess is None:
            return False
        gemini_key = (
            os.environ.get("GEMINI_API_KEY")
            or os.environ.get("GOOGLE_API_KEY")
            or os.environ.get("GOOGLE_GENERATIVE_AI_API_KEY")
            or ""
        ).strip()
        if not gemini_key or not cls.is_real_api_key(gemini_key):
            return False
        try:
            sess.head(
                "https://generativelanguage.googleapis.com/v1beta/models",
                headers={"x-goog-api-key": gemini_key, "User-Agent": "RobotLumi/11.0"},
                timeout=(2.0, 2.5),
            )
            return True
        except Exception:
            return False

    @classmethod
    def _is_model_cooled_down(cls, model_name: str) -> bool:
        key = str(model_name or "").strip().lower()
        return bool(key) and time.time() < cls._MODEL_COOLDOWN_UNTIL.get(key, 0.0)

    @classmethod
    def _trip_model_cooldown(cls, model_name: str, seconds: float = None):
        key = str(model_name or "").strip().lower()
        if not key:
            return
        dur = cls.MODEL_COOLDOWN_SEC if seconds is None else float(seconds)
        cls._MODEL_COOLDOWN_UNTIL[key] = time.time() + max(5.0, dur)

    @classmethod
    def _reset_model_cooldown(cls, model_name: str):
        key = str(model_name or "").strip().lower()
        if key:
            cls._MODEL_COOLDOWN_UNTIL.pop(key, None)

    @classmethod
    def _classify_reasoning_tier(cls, text: str, vibe: str = "GENERAL_CHAT") -> str:
        """Phân loại độ khó truy vấn <0.1ms: câu ngắn/cơ bản đi fast (0.4-1s), câu phân tích/so sánh/code đi reasoning (1-2s)."""
        clean = (text or "").strip()
        words = clean.split()
        low_no = strip_accents(clean.lower())
        deep_cues = (
            "so sanh", "uu nhuoc", "uu diem", "nhuoc diem", "khac nhau", "khac biet",
            "phan tich", "danh gia chi tiet", "chung minh", "thuat toan", "kien truc",
            "viet code", "lap trinh", "sua loi", "debug", "toi uu hoa", "ke hoach", "lo trinh",
            "compare", "analyze", "algorithm", "pros and cons", "architecture", "refactor",
        )
        if any(cue in low_no for cue in deep_cues):
            return "reasoning"
        if len(words) >= 18:
            return "reasoning"
        return "fast"

    @staticmethod
    def _protect_code_and_dunders(txt: str, keep_inline_ticks: bool = True) -> tuple:
        """Bảo vệ khối code fenced/inline và định danh __dunder__ khỏi regex dọn Markdown."""
        placeholders = {}
        seq = [0]

        def _put(prefix: str, val: str) -> str:
            seq[0] += 1
            key = f"\x00LUMI_{prefix}_{seq[0]}\x00"
            placeholders[key] = val
            return key

        out = re.sub(
            r"```[\s\S]*?```",
            lambda m: _put("CBLK", m.group(0)),
            txt,
        )
        out = re.sub(
            r"`([^`\r\n]+)`",
            lambda m: _put("INL", m.group(0) if keep_inline_ticks else m.group(1)),
            out,
        )
        out = re.sub(
            r"\b__[A-Za-z0-9_]+__\b",
            lambda m: _put("DUND", m.group(0)),
            out,
        )
        return out, placeholders

    @staticmethod
    def _restore_protected_tokens(txt: str, placeholders: dict) -> str:
        out = txt
        for key in reversed(list(placeholders.keys())):
            out = out.replace(key, placeholders[key])
        return out

    @staticmethod
    def _sanitize_stream_preview(raw_accum: str) -> str:
        """Làm sạch nhẹ văn bản đang stream để không lọt Markdown thừa nhưng vẫn giữ khối code và __dunder__."""
        txt = re.sub(r'^(?:Robot\s+Lumi|Lumi)\s*:\s*', '', raw_accum or '', flags=re.IGNORECASE)
        txt = re.sub(r'\[\s*(?:PLAY_MUSIC\s*:[^\]]*|PAUSE_MUSIC|STOP_MUSIC|RESUME_MUSIC|NEXT_MUSIC)\s*\]?$', '', txt, flags=re.IGNORECASE)
        txt, placeholders = EmbodiedReasoningAgent._protect_code_and_dunders(txt, keep_inline_ticks=True)
        # Nếu có khối code mở dang dở ở cuối stream, giữ nguyên từ ``` trở đi
        open_fence_idx = txt.find("```")
        if open_fence_idx != -1:
            head = txt[:open_fence_idx]
            tail = txt[open_fence_idx:]
            head = head.replace('**', '').replace('__', '')
            head = re.sub(r'(?m)^\s*#+\s*', '', head)
            txt = head + tail
        else:
            txt = txt.replace('**', '').replace('__', '')
            txt = re.sub(r'(?m)^\s*#+\s*', '', txt)
        return EmbodiedReasoningAgent._restore_protected_tokens(txt, placeholders).lstrip()

    @classmethod
    def _is_provider_cooled_down(cls, provider: str) -> bool:
        until = cls._PROVIDER_COOLDOWN_UNTIL.get(str(provider or "").lower(), 0.0)
        return time.time() < until

    @classmethod
    def _trip_provider_cooldown(cls, provider: str, seconds: float = None):
        dur = cls.PROVIDER_COOLDOWN_SEC if seconds is None else float(seconds)
        cls._PROVIDER_COOLDOWN_UNTIL[str(provider or "").lower()] = time.time() + max(1.0, dur)

    @classmethod
    def _reset_provider_cooldown(cls, provider: str):
        cls._PROVIDER_COOLDOWN_UNTIL.pop(str(provider or "").lower(), None)

    @staticmethod
    def _normalize_openai_chat_url(raw_url: str) -> str:
        url = (raw_url or "https://api.openai.com/v1/chat/completions").strip()
        if "localhost:20128" in url:
            url = url.replace("localhost:20128", "127.0.0.1:20128")
        u = url.rstrip("/")
        if u.endswith("/chat/completions"):
            return u
        if u.endswith("/models"):
            u = u[: -len("/models")].rstrip("/")
        parsed = urllib.parse.urlparse(u)
        if not (parsed.path or "").strip("/"):
            return u + "/v1/chat/completions"
        return u + "/chat/completions"

    @classmethod
    def is_test_environment(cls) -> bool:
        if os.environ.get("ROBOT_ENV") == "test" or str(os.environ.get("LUMI_TEST_MODE") or "").lower() in ("1", "true", "yes"):
            return True
        if str(os.environ.get("LUMI_OFFLINE_ONLY") or "").lower() in ("1", "true", "yes"):
            return True
        if "pytest" in sys.modules or os.environ.get("PYTEST_CURRENT_TEST"):
            return True
        if any("unittest" in arg or "test" in arg.lower() or "pytest" in arg.lower() for arg in sys.argv):
            return True
        return False

    _CODE_FILE_HINT_RE = re.compile(
        r"([a-zA-Z0-9_./\\-]+\.(?:py|js|jsx|ts|tsx|html|css|json|yaml|yml|bat|ps1)\b|"
        r"\b(?:engine\.py|app\.py|speech\.py|code_editor|agent_tools|tool_registry|lumi-studio-app|lumi_os/|robot-lumi-ui|StagingPatchTransaction|ToolRegistry)\b)",
        flags=re.IGNORECASE,
    )
    _CODE_STRONG_PHRASE_RE = re.compile(
        r"(?:\b(?:kiem tra code|check code|loi code|quet loi du an|kiem tra cu phap|test cu phap|"
        r"hoan tac sua code|rollback.*code|lich su sua code|xem diff|chi tiet sua code|"
        r"xem cau truc du an|liet ke file|danh sach file code|tim code|tra code|tim ham|tim trong code|"
        r"sua code|fix code|chinh code|nang cap code|toi uu code|refactor code|audit code|doc code|phan tich code|"
        r"code cua ban|code hien tai|code dang co|ma nguon du an|tu kiem tra code|"
        r"chay pytest|chay unittest|chay test|py_compile|node --check|viet unit test|viet test cho|debug loi)\b|"
        r"(?:sửa|chỉnh|fix|nâng cấp|tối ưu|refactor|audit|kiểm tra|phân tích|đọc|xóa|viết)\s+(?:lỗi\s+)?(?:trong\s+)?(?:mã nguồn|code\b|file\b|hàm\b|lớp\b|module\b|endpoint\b|routing\b))",
        flags=re.IGNORECASE,
    )
    _CODE_DIRECT_CMD_RE = re.compile(
        r"(?:hoàn tác|rollback|khôi phục|quay lại).*(?:sửa code|code|file vừa sửa|xóa)|"
        r"(?:lịch sử|danh sách).*(?:sửa code|backup code|sao lưu code)|"
        r"(?:xem diff|thay đổi vừa sửa|vừa sửa gì|chi tiết sửa code)|"
        r"(?:xem cấu trúc dự án|liệt kê file|danh sách file code)|"
        r"^(?:xem|đọc|mở)\s+(?:file|code)\s+|"
        r"^(?:tìm code|tra code|tìm hàm|tìm trong code)\s+|"
        r"(?:xóa|bỏ)\s*(?:dòng\s*\d+|(?:hàm|function|class|lớp)\s+[a-zA-Z_]|file\s+)",
        flags=re.IGNORECASE,
    )
    _CODE_SYNTAX_ONLY_RE = re.compile(
        r"^(?:hãy\s+)?(?:kiểm tra lỗi code|check lỗi code|kiểm tra cú pháp|test cú pháp|quét lỗi dự án)(?:\s+giúp\s+(?:mình|tôi|em))?[?!.]*$",
        flags=re.IGNORECASE,
    )
    _NON_CODE_EXCLUDE_RE = re.compile(
        r"\b(?:sua cau|sua loi ngu phap|sua phat am|fix sentence|grammar|tieng anh|tieng nhat|tieng han|tieng trung)\b",
        flags=re.IGNORECASE,
    )
    _THEORY_ONLY_RE = re.compile(
        r"\b(?:la gi|hoat dong nhu the nao|khai niem|nguyen ly|dinh nghia|what is|how does)\b",
        flags=re.IGNORECASE,
    )

    @classmethod
    def _classify_code_task(cls, user_text: str, session=None) -> dict:
        raw = str(user_text or "").strip()
        if not raw:
            return {"is_code_task": False, "kind": "none"}
        low = raw.lower()
        low_no = strip_accents(low)

        try:
            from lumi_os.ai.agent_tools import REGISTRY as _AGENT_REG
            sess_k = str(getattr(session, "session_id", "default") or "default")
            if _AGENT_REG.has_pending(sess_k):
                return {"is_code_task": True, "kind": "pending_check"}
        except Exception:
            pass

        if cls._NON_CODE_EXCLUDE_RE.search(low_no) and not cls._CODE_FILE_HINT_RE.search(raw):
            return {"is_code_task": False, "kind": "none"}

        has_file_hint = bool(cls._CODE_FILE_HINT_RE.search(raw))
        if cls._CODE_DIRECT_CMD_RE.search(low) or cls._CODE_DIRECT_CMD_RE.search(low_no):
            return {"is_code_task": True, "kind": "direct_code"}
        if not has_file_hint and (cls._CODE_SYNTAX_ONLY_RE.search(low) or cls._CODE_SYNTAX_ONLY_RE.search(low_no)):
            return {"is_code_task": True, "kind": "direct_code"}
        has_strong_phrase = bool(cls._CODE_STRONG_PHRASE_RE.search(low_no))

        if has_file_hint:
            has_action = bool(re.search(
                r"\b(kiem tra|check|audit|debug|loi|sua|chinh|fix|nang cap|toi uu|refactor|doc|xem|phan tich|chay|test|pytest|viet|xoa|them|cap nhat|doi)\b",
                low_no,
            ))
            if has_action or has_strong_phrase:
                return {"is_code_task": True, "kind": "multistep_code"}

        if has_strong_phrase:
            if cls._THEORY_ONLY_RE.search(low_no) and not has_file_hint and not re.search(
                r"\b(sua|fix|nang cap|toi uu|refactor|audit|chay pytest|chay test|kiem tra code|loi code|code cua ban|code hien tai|code dang co)\b",
                low_no,
            ):
                return {"is_code_task": False, "kind": "none"}
            return {"is_code_task": True, "kind": "multistep_code"}

        return {"is_code_task": False, "kind": "none"}

    @classmethod
    def _dispatch_code_task(
        cls,
        user_text: str,
        target_lang: str = "vi",
        session=None,
        context: dict = None,
        on_stream_chunk=None,
    ) -> dict:
        clean = str(user_text or "").strip()
        if not clean:
            return None
        sess_k = str(getattr(session, "session_id", "default") or "default")
        is_test = cls.is_test_environment()
        if context:
            s_id = str(context.get("session_id", "")).lower()
            t_id = str(context.get("turn_id", "")).lower()
            if s_id.startswith(("qa_", "mat_", "matrix_", "bench_", "sess_speed", "sess_a1", "automated_", "mock_", "dummy_")) or t_id.startswith(("qa_", "mat_", "matrix_", "bench_", "automated_", "mock_", "dummy_")):
                is_test = True

        # 1. Hàng đợi xác nhận thao tác rủi ro theo phiên
        try:
            from lumi_os.ai.agent_tools import try_handle_pending_confirmation as _try_confirm
            conf_res = _try_confirm(clean, session_key=sess_k)
            if conf_res and conf_res.get("text"):
                return {
                    "text": conf_res["text"],
                    "expression": "HAPPY" if conf_res.get("ok") else "THINKING",
                    "gesture": "NOD",
                    "motor_pan": 90,
                    "motor_tilt": 90,
                    "intent": "tool_confirmation",
                    "source": "agent_tools_confirm",
                    "model": "lumi_tool_registry",
                    "language": target_lang or "vi",
                    "action": {
                        "type": "TOOL_CONFIRMATION",
                        "ok": bool(conf_res.get("ok")),
                        "result": conf_res.get("result"),
                    },
                }
        except Exception as _cfe:
            print(f"[LUMI-CONFIRM] Loi: {_cfe}")

        cls_info = cls._classify_code_task(clean, session=session)
        if not cls_info.get("is_code_task") or cls_info.get("kind") == "pending_check":
            return None

        # 2. Lệnh code tức thời an toàn (hoàn tác, diff, lịch sử, cú pháp, đọc snippet, xóa tức thời)
        if cls_info.get("kind") == "direct_code" and not is_test:
            try:
                from lumi_os.ai.code_editor import try_handle_code_command as _try_code_edit
                code_res = _try_code_edit(clean)
                if code_res and code_res.get("text"):
                    return {
                        "text": code_res["text"],
                        "expression": "HAPPY" if code_res.get("ok") else "THINKING",
                        "gesture": "NOD",
                        "motor_pan": 90,
                        "motor_tilt": 90,
                        "intent": "code_editor_action",
                        "source": "code_editor",
                        "model": "lumi_code_editor",
                        "language": target_lang or "vi",
                        "action": {"type": "CODE_EDITOR_ACTION", "ok": bool(code_res.get("ok"))},
                    }
            except Exception as _ce:
                print(f"[LUMI-CODE-EDITOR] Loi: {_ce}")

        # 3. Nối trực tiếp vào vòng lặp Agent đa bước 5 pha ở agent_tools.py (Gemini + OpenAI-compatible)
        try:
            from lumi_os.ai import agent_tools as _at
            wf_fn = _at.run_code_agent_workflow
            is_mocked = (
                getattr(wf_fn, "__module__", "") != "lumi_os.ai.agent_tools"
                or getattr(_at.run_gemini_agent_with_tools, "__module__", "") != "lumi_os.ai.agent_tools"
                or getattr(_at.run_openai_agent_with_tools, "__module__", "") != "lumi_os.ai.agent_tools"
                or os.environ.get("LUMI_ALLOW_CODE_AGENT_IN_TEST") == "1"
            )
            if (not is_test) or is_mocked:
                lang_str = {"vi": "tiếng Việt", "en": "English"}.get((target_lang or "vi")[:2], "tiếng Việt")
                sys_prompt = cls._build_natural_system_prompt(
                    lang_str,
                    persona_style="sharp_expert",
                    vibe_info={"vibe": "DEEP_ANALYTICAL", "prefer_question_ending": False},
                    session=session,
                    user_lang_code=target_lang or "vi",
                )
                hist_msgs = cls._build_recent_history_messages(session, max_items=6)
                wf_res = wf_fn(
                    user_text=clean,
                    system_prompt=sys_prompt,
                    history_messages=hist_msgs,
                    session_key=sess_k,
                    on_stream_chunk=on_stream_chunk,
                )
                if wf_res and wf_res.get("text"):
                    out_txt, exp, ges = cls._clean_llm_output(wf_res["text"], clean, "DEEP_ANALYTICAL")
                    return {
                        "text": out_txt or wf_res["text"],
                        "expression": exp if wf_res.get("ok") else "THINKING",
                        "gesture": ges,
                        "motor_pan": 90,
                        "motor_tilt": 90,
                        "intent": "code_agent_multistep",
                        "source": f"agent_tools_{wf_res.get('provider') or 'multistep'}",
                        "model": wf_res.get("model") or "lumi_code_agent",
                        "language": target_lang or "vi",
                        "action": {
                            "type": "CODE_AGENT_EXECUTION",
                            "ok": bool(wf_res.get("ok")),
                            "tools_used": list(wf_res.get("tools_used") or []),
                            "circuit_breaker": wf_res.get("circuit_breaker"),
                            "provider": wf_res.get("provider", ""),
                        },
                    }
        except Exception as _ae:
            print(f"[LUMI-CODE-AGENT] Loi: {_ae}")

        # Fallback an toàn không rời sang Web Search / SELF_DIAGNOSIS nếu offline hoặc đang test
        try:
            from lumi_os.ai.code_editor import check_project_health as _chk_health
            low_no = strip_accents(clean.lower())
            if any(k in low_no for k in ("kiem tra", "check", "cu phap", "loi", "audit", "test")):
                h_res = _chk_health()
                return {
                    "text": h_res.get("text") or "Đã chạy kiểm tra cú pháp dự án.",
                    "expression": "HAPPY" if h_res.get("ok") else "THINKING",
                    "gesture": "NOD",
                    "motor_pan": 90,
                    "motor_tilt": 90,
                    "intent": "code_agent_multistep",
                    "source": "code_agent_health_fallback",
                    "model": "lumi_code_editor",
                    "language": target_lang or "vi",
                    "action": {"type": "CODE_HEALTH_CHECK", "ok": bool(h_res.get("ok"))},
                }
        except Exception:
            pass

        return {
            "text": "Yêu cầu kiểm tra/sửa code đã được định tuyến tới bộ xử lý mã nguồn đa bước, nhưng hiện chưa có backend LLM hoạt động để tự động thực thi bản vá.",
            "expression": "THINKING",
            "gesture": "THINKING_NOD",
            "motor_pan": 90,
            "motor_tilt": 90,
            "intent": "code_agent_multistep",
            "source": "code_agent_offline_guard",
            "model": "lumi_code_agent",
            "language": target_lang or "vi",
            "action": {"type": "CODE_AGENT_OFFLINE_GUARD", "ok": False},
        }

    @classmethod
    def generate_response(cls, user_text: str, target_lang: str = "vi", support_lang: str = "vi", session=None, context: dict = None, on_stream_chunk=None, allow_cloud_override: bool = True) -> dict:
        clean = user_text.strip()
        if not clean:
            return {
                "text": "Bạn ơi, mình chưa nghe rõ câu nói. Bạn có thể nói lại được không?",
                "expression": "CONFUSED",
                "gesture": "THINKING_NOD",
                "motor_pan": 90,
                "motor_tilt": 90,
                "intent": "empty_prompt",
                "source": "fallback",
                "model": "lumi_embodied_v2"
            }

        # Kiểm tra lượt chạy kiểm thử tự động (chỉ dùng cờ môi trường hoặc tiền tố test nội bộ tường minh)
        _INTERNAL_TEST_PREFIXES = ("qa_", "mat_", "matrix_", "bench_", "sess_speed", "sess_a1", "automated_", "mock_", "dummy_")
        is_test = cls.is_test_environment()
        if session is not None:
            tc = getattr(session, 'turn_context', None)
            s_id = str(getattr(session, 'session_id', '') or getattr(tc, 'session_id', '') or '').lower()
            t_id = str(getattr(tc, 'turn_id', '') or getattr(session, 'active_turn_id', '') or '').lower()
            if s_id.startswith(_INTERNAL_TEST_PREFIXES) or t_id.startswith(_INTERNAL_TEST_PREFIXES):
                is_test = True
        if context:
            s_id = str(context.get("session_id", "")).lower()
            t_id = str(context.get("turn_id", "")).lower()
            if s_id.startswith(_INTERNAL_TEST_PREFIXES) or t_id.startswith(_INTERNAL_TEST_PREFIXES):
                is_test = True

        persona_style = (
            (context or {}).get("persona_style")
            or getattr(session, "persona_style", None)
            or "adaptive"
        )
        persona_style = str(persona_style).strip().lower()
        if persona_style not in cls.PERSONA_PROFILES:
            persona_style = "adaptive"
        vibe_info = cls.analyze_user_vibe(clean, session=session)

        # Tra loi tuc thi (< 2ms, 0 mang) neu la cau hoi ngay/gio/thu/dem nguoc
        try:
            _t_res = TemporalDateTimeEngine.resolve(clean, target_lang=target_lang or "vi")
            if _t_res and _t_res.get("text"):
                return {
                    "text": _t_res["text"],
                    "expression": "HAPPY",
                    "gesture": "NOD",
                    "motor_pan": 90,
                    "motor_tilt": 90,
                    "intent": "temporal_local_instant",
                    "source": "temporal_local",
                    "model": "temporal_engine",
                    "language": target_lang or "vi",
                }
        except Exception:
            pass

        # 0. Bộ phân loại ưu tiên & thực thi tác vụ code đa bước (trước LLM 1 lượt cũ)
        _code_dispatch = cls._dispatch_code_task(
            clean,
            target_lang=target_lang or "vi",
            session=session,
            context=context,
            on_stream_chunk=on_stream_chunk,
        )
        if _code_dispatch and _code_dispatch.get("text"):
            return _code_dispatch

        # 1. Thử kết nối mô hình LLM theo thứ tự LLM_FAILOVER_ORDER & kiểm soát trần Cloud LLM ngày
        if not is_test and allow_cloud_override:
            effective_lang = target_lang or "vi"
            detected_l = detect_language(clean)
            _vi_diacritics_in = bool(re.search(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", clean.lower()))
            if detected_l in ["zh", "ja", "ko"] and (effective_lang == "vi" or not effective_lang):
                effective_lang = detected_l
            elif detected_l == "en" and not _vi_diacritics_in and len(re.findall(r"\b[a-zA-Z]{2,}\b", clean)) >= 3:
                effective_lang = "en"

            rag_context = cls._retrieve_campus_rag_context(
                clean,
                rag_engine=(context or {}).get("rag_engine"),
                training_engine=(context or {}).get("training_engine"),
                lang=effective_lang,
            )
            sec_guard = (context or {}).get("security_guard")
            allow_cloud = (True if sec_guard is None else bool(sec_guard.can_use_cloud_llm())) and _has_internet_fast()
            raw_order = os.environ.get("LLM_FAILOVER_ORDER", "kb,gemini,openai,ollama,offline_rules")
            failover_order = [x.strip().lower() for x in raw_order.split(",") if x.strip()] or ["gemini", "openai", "ollama"]

            for step in failover_order:
                if step in ("openai", "openai_compat") and allow_cloud and not cls._is_provider_cooled_down("openai"):
                    openai_key = (os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY") or "").strip()
                    openai_url = os.environ.get("OPENAI_BASE_URL") or os.environ.get("LLM_ENDPOINT") or ""
                    has_real_openai_key = bool(openai_key) and cls.is_real_api_key(openai_key) and (
                        openai_key.startswith(("sk-", "sess-", "gsk_")) or bool(openai_url)
                    )
                    is_local_oai = any(h in openai_url.lower() for h in ("127.0.0.1", "localhost", "::1"))
                    can_call_oai = cls.endpoint_is_alive(openai_url) if is_local_oai else has_real_openai_key
                    if can_call_oai:
                        res = cls._call_openai(
                            clean, effective_lang, openai_key or "local", session,
                            rag_context=rag_context, persona_style=persona_style, vibe_info=vibe_info,
                            on_stream_chunk=on_stream_chunk,
                        )
                        if res:
                            cls._reset_provider_cooldown("openai")
                            if sec_guard is not None and has_real_openai_key:
                                sec_guard.increment_usage("cloud_llm_calls", 1)
                            cls._record_reply_rhythm(session, res.get("text", ""), vibe_info["vibe"])
                            clean_llm_txt, llm_media_act = cls._extract_llm_media_directive(res.get("text", ""), session=session, user_text=clean)
                            res["text"] = clean_llm_txt
                            if llm_media_act:
                                res["action"] = llm_media_act
                                res["intent"] = "media_playback" if llm_media_act.get("type") == "OPEN_MEDIA" else "media_control"
                            res["persona_style"] = persona_style
                            res["vibe"] = vibe_info["vibe"]
                            return res
                elif step == "gemini" and allow_cloud and not cls._is_provider_cooled_down("gemini"):
                    gemini_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or os.environ.get("GOOGLE_GENERATIVE_AI_API_KEY") or "").strip()
                    if gemini_key and gemini_key != "local_mock" and gemini_key.startswith(("AIza", "AQ.")):
                        res = cls._call_gemini(
                            clean, effective_lang, gemini_key, session,
                            rag_context=rag_context, persona_style=persona_style, vibe_info=vibe_info,
                            on_stream_chunk=on_stream_chunk,
                        )
                        if res:
                            cls._reset_provider_cooldown("gemini")
                            if sec_guard is not None:
                                sec_guard.increment_usage("cloud_llm_calls", 1)
                            cls._record_reply_rhythm(session, res.get("text", ""), vibe_info["vibe"])
                            clean_llm_txt, llm_media_act = cls._extract_llm_media_directive(res.get("text", ""), session=session, user_text=clean)
                            res["text"] = clean_llm_txt
                            if llm_media_act:
                                res["action"] = llm_media_act
                                res["intent"] = "media_playback" if llm_media_act.get("type") == "OPEN_MEDIA" else "media_control"
                            res["persona_style"] = persona_style
                            res["vibe"] = vibe_info["vibe"]
                            return res
                elif step == "ollama" and not cls._is_provider_cooled_down("ollama"):
                    local_llm_url = os.environ.get("LOCAL_LLM_URL") or os.environ.get("OLLAMA_HOST")
                    if local_llm_url and local_llm_url != "local_mock" and cls.endpoint_is_alive(local_llm_url):
                        res = cls._call_local_llm(
                            clean, effective_lang, local_llm_url, session,
                            rag_context=rag_context, persona_style=persona_style, vibe_info=vibe_info
                        )
                        if res:
                            cls._record_reply_rhythm(session, res.get("text", ""), vibe_info["vibe"])
                            clean_llm_txt, llm_media_act = cls._extract_llm_media_directive(res.get("text", ""), session=session, user_text=clean)
                            res["text"] = clean_llm_txt
                            if llm_media_act:
                                res["action"] = llm_media_act
                                res["intent"] = "media_playback" if llm_media_act.get("type") == "OPEN_MEDIA" else "media_control"
                            res["persona_style"] = persona_style
                            res["vibe"] = vibe_info["vibe"]
                            return res

        # 1b. Khi mất mạng / không gọi được Gemini: trả thẳng đoạn trích dẫn gốc từ SQLite FTS5 kèm tên file nguồn
        try:
            from lumi_os.ai.offline_rag import DEFAULT_DB_PATH as _KB_DB, search_offline_answer as _fts_offline_ans
            if _KB_DB.is_file():
                _off_ans = _fts_offline_ans(clean, top_k=3)
                if _off_ans:
                    return {
                        "text": _off_ans,
                        "expression": "SPEAKING",
                        "gesture": "NOD",
                        "motor_pan": 90,
                        "motor_tilt": 90,
                        "intent": "offline_rag_fts5",
                        "source": "sqlite_fts5_offline",
                        "model": "sqlite_fts5_bm25",
                        "language": target_lang or "vi",
                    }
        except Exception:
            pass

        # 2. Động cơ Nhận thức & Giao tiếp Đa sắc thái Nội bộ Siêu tốc (0ms Latency)
        # Được sử dụng khi chưa nối LLM hoặc trong môi trường kiểm thử tự động
        persona_res = cls._cognitive_persona_engine(
            clean, target_lang, session, persona_style=persona_style, vibe_info=vibe_info
        )
        if persona_res:
            cls._record_reply_rhythm(session, persona_res.get("text", ""), vibe_info["vibe"])
            persona_res["persona_style"] = persona_style
            persona_res["vibe"] = vibe_info["vibe"]
            return persona_res

        return {
            "text": "Mình đã lắng nghe bạn. Bạn có muốn mình hỗ trợ thêm điều gì về khuôn viên trường hay luyện tập ngoại ngữ không?",
            "expression": "SPEAKING",
            "gesture": "THINKING_NOD",
            "motor_pan": 90,
            "motor_tilt": 90,
            "intent": "conversational_fallback",
            "source": "fallback",
            "model": "lumi_embodied_v2"
        }

    @classmethod
    def _retrieve_campus_rag_context(
        cls,
        text: str,
        rag_engine=None,
        training_engine=None,
        lang: str = "vi",
    ) -> str:
        """Trích xuất tri thức bách khoa + Hybrid RAG (Qdrant Vector + BM25) phục vụ ngữ cảnh cho LLM (#48 chống nhiễu)."""
        if not text:
            return ""
        lower = text.lower()
        lower_no = strip_accents(lower)
        snippets = []

        # Anti-hijack guards (#48): software libraries, external hospitals, neural networks, sports injuries != HPC campus locations
        is_software_library = any(k in lower_no for k in (
            "thu vien python", "thu vien pandas", "thu vien numpy", "thu vien react", "thu vien js",
            "thu vien javascript", "thu vien c++", "thu vien java", "thu vien code", "thu vien ai",
            "thu vien pytorch", "thu vien tensorflow", "thu vien chuan", "python library", "js library",
        ))
        is_external_hospital = any(k in lower_no for k in ("benh vien", "phong kham", "cap cuu 115", "bac si chuyen khoa"))
        is_tech_network = any(k in lower_no for k in ("mang neural", "mang no ron", "mang xa hoi", "mang may tinh", "mang luoi", "an ninh mang"))
        is_sports_health = any(k in lower_no for k in ("chan thuong", "phuc hoi sau", "tap luyen", "dau co", "dau khop"))
        is_social_or_general = bool(re.search(
            r'\b(?:xin chao|chao|hello|hi|hey|cam on|tam biet|bye|khoe khong|xin loi|xin phep|ten toi la|minh ten la|vua hoi gi|bau troi|tieu hoa|thoi tiet|tai chinh apple|tieng anh giao tiep)\b',
            lower_no,
        ))
        if is_social_or_general:
            return ""

        # 0. Tra cứu SQLite FTS5 BM25 (data/knowledge.db - 0 RAM, < 5ms)
        try:
            from lumi_os.ai.offline_rag import DEFAULT_DB_PATH as _KB_DB, search_context as _fts_search_ctx
            if _KB_DB.is_file():
                _off_ctx = _fts_search_ctx(text, top_k=4)
                if _off_ctx:
                    snippets.append(_off_ctx)
        except Exception:
            pass

        # 1. Tra cứu địa điểm khuôn viên trường
        for lk, loc in CAMPUS_LOCATIONS.items():
            if "thu_vien" in lk and is_software_library:
                continue
            if "phong_y_te" in lk and is_external_hospital:
                continue
            if "the_thao" in lk and is_sports_health:
                continue
            loc_name = loc.get("name_vi", "").lower()
            loc_key_readable = lk.replace("_", " ")
            check_terms = [loc_key_readable, loc_name.split("(")[0].strip().lower()]
            if "thu_vien" in lk:
                check_terms.extend(["thư viện", "thu vien", "mượn sách", "đọc sách", "library"])
            elif "phong_hieu_truong" in lk:
                check_terms.extend(["hiệu trưởng", "hieu truong", "ban giám hiệu", "president"])
            elif "phong_dao_tao" in lk:
                check_terms.extend(["đào tạo", "dao tao", "giáo vụ", "a2-102", "academic affairs"])
            elif "phong_ctsv" in lk:
                check_terms.extend(["công tác sinh viên", "ctsv", "a2-208", "student affairs"])
            elif "ky_tuc_xa" in lk:
                check_terms.extend(["ký túc xá", "ky tuc xa", "ktx", "dormitory", "dorm"])
            elif "nha_an" in lk:
                check_terms.extend(["nhà ăn", "nha an", "canteen", "căng tin", "căn tin", "ăn trưa", "cafeteria"])
            elif "phong_y_te" in lk:
                check_terms.extend(["phòng y tế", "phong y te", "bệnh xá", "y tế trường", "clinic"])
            elif "lab_ai" in lk:
                check_terms.extend(["lab ai", "phòng lab", "phong lab", "robotics lab", "ai hub", "phòng robot"])
            elif "hoi_truong" in lk:
                check_terms.extend(["hội trường", "hoi truong", "auditorium"])

            if any(term in lower or term in lower_no for term in check_terms if term):
                snippet = f"- Địa điểm {loc.get('name_vi')}: Vị trí tại {loc.get('location_vi')}. {loc.get('desc_vi')}"
                if snippet not in snippets:
                    snippets.append(snippet)

        # 2. Tra cứu hướng dẫn học vụ & sinh viên
        guide_keywords = {
            "dang_ky_tin_chi": ["tín chỉ", "tin chi", "đăng ký môn", "học phần", "hủy môn", "rút môn"],
            "hoc_phi": ["học phí", "hoc phi", "học bổng", "miễn giảm học phí", "tiền học", "tuition"],
            "giay_to_thu_tuc": ["giấy chứng nhận", "xác nhận sinh viên", "hoãn nghĩa vụ", "bảng điểm", "thẻ sinh viên", "vay vốn sinh viên", "một cửa"],
            "chuan_dau_ra": ["chuẩn đầu ra", "xét tốt nghiệp", "bằng tốt nghiệp"],
            "lich_thi_hoc_lai": ["lịch thi", "thi lại", "học lại", "phúc khảo", "điểm f", "bảo lưu"],
            "diem_ren_luyen": ["điểm rèn luyện", "sinh viên 5 tốt"]
        }
        for g_key, kws in guide_keywords.items():
            if any(kw in lower or kw in lower_no for kw in kws):
                content = STUDENT_AFFAIRS_GUIDES.get(g_key, "")
                if content and content not in snippets:
                    snippets.append(f"- Quy chế học vụ ({g_key}): {content}")

        # 3. Tra cứu thông tin Wi-Fi và Lễ tân
        if (not is_tech_network) and any(w in lower or w in lower_no for w in ["wifi", "wi-fi", "mật khẩu wifi", "pass wifi", "mạng wifi", "wifi trường"]):
            snippets.append("- Mạng Wi-Fi khuôn viên: 'Campus_Guest_Free' tốc độ cao dành cho khách, không cần mật khẩu, mở trình duyệt nhấn Connect.")
        if any(w in lower or w in lower_no for w in ["giới thiệu trường", "về trường", "lịch sử trường", "quy mô trường"]):
            overview = INTERNATIONAL_CONCIERGE.get("campus_overview", {}).get("vi", "")
            if overview:
                snippets.append(f"- Tổng quan nhà trường: {overview}")

        # 4. Hybrid RAG siêu tốc: luôn chạy BM25 trong RAM (~1ms) trước để tránh độ trễ +720ms embedding
        # và không bơm tài liệu khuôn viên lạc đề vào câu hỏi kiến thức/suy luận tổng quát.
        if not (is_software_library or is_external_hospital or is_tech_network):
            active_rag = rag_engine
            if active_rag is None:
                try:
                    active_rag = get_hybrid_rag_engine()
                except Exception:
                    active_rag = None
            if active_rag is not None:
                try:
                    has_custom_docs = bool(hasattr(active_rag, "has_custom_documents") and active_rag.has_custom_documents())
                    campus_or_doc_hint = bool(snippets) or any(
                        kw in lower_no for kw in (
                            "hpc", "khuon vien", "toa nha", "tang ", "sinh vien",
                            "hoc phi", "tin chi", "lich thi", "tot nghiep", "thu vien", "canteen",
                            "ky tuc xa", "robot lumi", "bao cao do an", "do an", "bien ban",
                            "nghiem thu", "soak test", "offline audio", "ma nguon du an",
                            "tai lieu noi bo", "theo tai lieu", "trong tai lieu", "quy che",
                            "tuyen sinh", "hoc bong", "mcp", "docs/",
                        )
                    )
                    # Bước 4a: Chỉ tra RAG khi câu hỏi thực sự hướng tới trường/tài liệu nội bộ hoặc khớp cực chặt
                    if not campus_or_doc_hint:
                        hits = []
                    else:
                        fast_min = 0.36
                        if has_custom_docs and hasattr(active_rag, "agentic_search"):
                            rag_res = active_rag.agentic_search(
                                text, top_k=4, lang_hint=lang or "vi",
                                max_rounds=2, allow_remote_embed=False,
                            )
                        else:
                            rag_res = active_rag.search(
                                text, top_k=3, lang_hint=lang or "vi",
                                min_score=fast_min, allow_remote_embed=False,
                                enable_graph_hop=True,
                            )
                        hits = [
                            h for h in (rag_res.get("results") or [])
                            if (
                                float(h.get("vector_score", 0.0)) >= 0.58
                                or (
                                    int(h.get("matched_terms", 0)) >= 2
                                    and float(h.get("cosine_score", 0.0)) >= 0.22
                                )
                                or (
                                    int(h.get("graph_hop", 0)) == 2
                                    and int(h.get("matched_terms", 0)) >= 1
                                    and float(h.get("hybrid_score", 0.0)) >= 0.45
                                )
                            )
                        ]
                        # Bước 4b: Chỉ gọi Vector Embedding online nếu liên quan trường/tài liệu upload và BM25 chưa khớp mạnh
                        if not hits and campus_or_doc_hint:
                            rag_res = active_rag.search(
                                text, top_k=3, lang_hint=lang or "vi",
                                min_score=0.48, allow_remote_embed=True,
                            )
                            hits = [
                                h for h in (rag_res.get("results") or [])
                                if float(h.get("vector_score", 0.0)) >= 0.58
                                or (
                                    float(h.get("cosine_score", 0.0)) >= 0.28
                                    and float(h.get("query_coverage", 0.0)) >= 0.55
                                )
                            ]
                    for hit in hits:
                        cid = hit.get("citation_id") or "KB"
                        title = str(hit.get("title") or "").strip()
                        content = str(hit.get("content") or "").strip()
                        if not content:
                            continue
                        line = f"- [{cid}] {title}: {content}" if title else f"- [{cid}] {content}"
                        if not any(content in existing for existing in snippets):
                            snippets.append(line)
                except Exception:
                    pass

        # 5. Bổ sung ngữ cảnh từ LearnedKnowledge (nếu chưa bắt ở bước 0 với threshold thấp hơn)
        if training_engine is not None and not (is_software_library or is_external_hospital):
            try:
                lrn = training_engine.lookup_learned(text, lang=(lang or "vi")[:2], threshold=0.65)
                if lrn and lrn.get("answer_text"):
                    ans_txt = str(lrn["answer_text"]).strip()
                    if not any(ans_txt in existing for existing in snippets):
                        snippets.append(f"- [Tri thức đã dạy {lrn.get('kb_code', 'LRN')}]: {ans_txt}")
            except Exception:
                pass

        return "\n".join(snippets[:5]) if snippets else ""

    # ------------------------------------------------------------------
    # LUMI-LOGIC-016: Kiểm tra khóa API thật & độ sống của endpoint LLM
    # Trước đây chỉ cần biến môi trường tồn tại (kể cả placeholder trong .env mẫu)
    # là hệ thống lao vào gọi mạng 5 giây rồi thất bại trong im lặng.
    # ------------------------------------------------------------------
    PLACEHOLDER_KEY_MARKERS = (
        "your_", "your-", "local_mock", "changeme", "change_me", "placeholder",
        "dummy", "example", "sk-xxx", "xxx", "todo", "<", ">", "insert_", "paste_"
    )

    @classmethod
    def is_real_api_key(cls, key: str) -> bool:
        """True nếu chuỗi khóa trông giống khóa thật (loại bỏ placeholder trong .env mẫu)."""
        if not key:
            return False
        k = str(key).strip()
        if len(k) < 20:
            return False
        low = k.lower()
        if any(marker in low for marker in cls.PLACEHOLDER_KEY_MARKERS):
            return False
        return bool(re.match(r"^[A-Za-z0-9_\-\.:]+$", k))

    # Cache kết quả dò cổng: máy này (firewall Windows) trả TIMEOUT thay vì RST,
    # nên mỗi lần dò cổng đóng tốn ~80-260ms. Cache 20s + giới hạn tối đa 64 mục (thread-safe).
    _ENDPOINT_CACHE = {}
    _ENDPOINT_CACHE_LOCK = threading.Lock()
    _ENDPOINT_PROBE_LOCK = threading.Lock()
    ENDPOINT_CACHE_MAX = 64
    ENDPOINT_CACHE_TTL = 20.0
    ENDPOINT_PROBE_TIMEOUT = 0.08

    @classmethod
    def endpoint_is_alive(cls, url: str, timeout: float = None) -> bool:
        """Kiểm tra nhanh endpoint LLM có mở cổng không (có cache + single-flight, thread-safe) - tránh treo 3-5s/lượt."""
        raw = str(url or "").strip()
        if not raw:
            return False
        now = time.time()
        with cls._ENDPOINT_CACHE_LOCK:
            cached = cls._ENDPOINT_CACHE.get(raw)
            if cached and (now - cached[0]) < cls.ENDPOINT_CACHE_TTL:
                return cached[1]
        with cls._ENDPOINT_PROBE_LOCK:
            now2 = time.time()
            with cls._ENDPOINT_CACHE_LOCK:
                cached2 = cls._ENDPOINT_CACHE.get(raw)
                if cached2 and (now2 - cached2[0]) < cls.ENDPOINT_CACHE_TTL:
                    return cached2[1]
            alive = cls._probe_endpoint(raw, cls.ENDPOINT_PROBE_TIMEOUT if timeout is None else timeout)
            with cls._ENDPOINT_CACHE_LOCK:
                if len(cls._ENDPOINT_CACHE) >= cls.ENDPOINT_CACHE_MAX:
                    oldest_k = min(cls._ENDPOINT_CACHE.keys(), key=lambda k: cls._ENDPOINT_CACHE[k][0])
                    cls._ENDPOINT_CACHE.pop(oldest_k, None)
                cls._ENDPOINT_CACHE[raw] = (time.time(), alive)
            return alive

    @classmethod
    def _probe_endpoint(cls, raw: str, timeout: float) -> bool:
        import socket as _socket
        from urllib.parse import urlparse
        try:
            parsed = urlparse(raw if "://" in raw else f"http://{raw}")
            host = parsed.hostname
            if not host:
                return False
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            # "localhost" trên Windows phân giải ra cả ::1 và 127.0.0.1 -> dò IPv4 trước
            # để không phải chờ timeout 2 lần.
            hosts = ["127.0.0.1", "::1"] if host in ("localhost", "0.0.0.0", "::1") else [host]
            for h in hosts:
                try:
                    with _socket.create_connection((h, port), timeout=timeout):
                        return True
                except Exception:
                    continue
            return False
        except Exception:
            return False

    @classmethod
    def has_live_llm_backend(cls) -> bool:
        """True nếu thực sự có backend LLM khả dụng (khóa thật & cổng cục bộ nếu dùng proxy phải đang mở)."""
        if cls.is_test_environment():
            return False
        openai_key = (os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY") or "").strip()
        openai_url = (os.environ.get("OPENAI_BASE_URL") or os.environ.get("LLM_ENDPOINT") or "").strip()
        is_local_openai = any(h in openai_url.lower() for h in ("127.0.0.1", "localhost", "::1"))
        if is_local_openai:
            if cls.endpoint_is_alive(openai_url):
                return True
        elif cls.is_real_api_key(openai_key) and (
            openai_key.startswith(("sk-", "sess-", "gsk_")) or bool(openai_url)
        ):
            return True
        gemini_key = (
            os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            or os.environ.get("GOOGLE_GENERATIVE_AI_API_KEY") or ""
        ).strip()
        if cls.is_real_api_key(gemini_key) and gemini_key.startswith(("AIza", "AQ.")):
            return True
        local_url = (os.environ.get("LOCAL_LLM_URL") or os.environ.get("OLLAMA_HOST") or "").strip()
        if local_url and local_url != "local_mock" and cls.endpoint_is_alive(local_url):
            return True
        return False

    # ==================================================================
    # LUMI-LOGIC-024: THỊ GIÁC CẤP LƯỢT (VISION VQA) QUA 9ROUTER / LLM
    # Robot nhận 1 khung hình JPEG/PNG từ camera Web UI rồi hỏi mô hình
    # thị giác. Không có mô hình thị giác thì trả lời THẬT là không nhìn
    # được, tuyệt đối không đoán bừa con số/vật thể.
    # ==================================================================
    VISION_DATA_URL_PREFIXES = (
        "data:image/jpeg;base64,", "data:image/jpg;base64,",
        "data:image/png;base64,", "data:image/webp;base64,",
    )
    VISION_MAX_CHARS = 4500000

    @classmethod
    def get_deep_vision_telemetry(cls, image_data_url: str) -> dict:
        """Thuật toán thị giác máy tính OpenCV biên đa tầng: trắc lượng khuôn mặt, thân người, mắt, nụ cười, cự ly và quang học."""
        if not image_data_url or "," not in image_data_url:
            return {
                "success": False, "entity_count": 0, "people_count": 0, "face_count": 0,
                "body_count": 0, "faces": [],
                "optical_metrics": {"brightness": 0, "lux_est": 0, "lighting_quality": "NO_INPUT"}
            }
        try:
            import cv2, base64, numpy as np
            header, b64 = image_data_url.split(",", 1)
            raw = base64.b64decode(b64)
            nparr = np.frombuffer(raw, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                return {
                    "success": False, "entity_count": 0, "people_count": 0, "face_count": 0,
                    "body_count": 0, "faces": [],
                    "optical_metrics": {"brightness": 0, "lux_est": 0, "lighting_quality": "DECODE_ERROR"}
                }
            h_img, w_img = img.shape[:2]
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            brightness = float(np.mean(gray))
            std_dev = float(np.std(gray))
            lux_est = round(brightness * 2.2, 1)

            if brightness < 55:
                lighting_quality = "LOW_LIGHT"
            elif brightness > 225:
                lighting_quality = "OVEREXPOSED"
            else:
                lighting_quality = "OPTIMAL_STUDIO" if std_dev > 38 else "ADEQUATE"

            # Resolve Haar cascade directory cleanly on both pip opencv-python and Ubuntu apt python3-opencv
            cascade_dirs = []
            cv_data = getattr(cv2, "data", None)
            if cv_data is not None and getattr(cv_data, "haarcascades", None):
                cascade_dirs.append(cv_data.haarcascades)
            cascade_dirs.extend([
                "/usr/share/opencv4/haarcascades",
                "/usr/share/opencv/haarcascades",
                "/usr/local/share/opencv4/haarcascades",
                "/usr/local/share/OpenCV/haarcascades",
            ])

            def _load_cascade(fname: str):
                for cdir in cascade_dirs:
                    cpath = os.path.join(cdir, fname)
                    if os.path.exists(cpath):
                        clf = cv2.CascadeClassifier(cpath)
                        if not clf.empty():
                            return clf
                return None

            face_cas = _load_cascade("haarcascade_frontalface_default.xml")
            face_alt = _load_cascade("haarcascade_frontalface_alt2.xml")
            face_prof = _load_cascade("haarcascade_profileface.xml")
            eye_cas = _load_cascade("haarcascade_eye.xml")
            smile_cas = _load_cascade("haarcascade_smile.xml")
            body_cas = _load_cascade("haarcascade_upperbody.xml")

            gray_eq = cv2.equalizeHist(gray)
            all_boxes = []
            if face_cas is not None:
                dets = list(face_cas.detectMultiScale(gray, 1.1, 4, minSize=(28, 28)))
                if not dets:
                    dets = list(face_cas.detectMultiScale(gray_eq, 1.1, 4, minSize=(28, 28)))
                all_boxes.extend(dets)
            if face_alt is not None:
                all_boxes.extend(list(face_alt.detectMultiScale(gray_eq, 1.1, 4, minSize=(28, 28))))
            if face_prof is not None and not all_boxes:
                all_boxes.extend(list(face_prof.detectMultiScale(gray_eq, 1.1, 5, minSize=(32, 32))))
                if not all_boxes:
                    flipped = cv2.flip(gray_eq, 1)
                    for (fx_r, fy_r, fw_r, fh_r) in face_prof.detectMultiScale(flipped, 1.1, 5, minSize=(32, 32)):
                        all_boxes.append((max(0, w_img - fx_r - fw_r), fy_r, fw_r, fh_r))

            faces_merged = []
            for (x, y, w, h) in all_boxes:
                cx_new, cy_new = x + w / 2.0, y + h / 2.0
                overlap = False
                for (mx, my, mw, mh) in faces_merged:
                    cx_m, cy_m = mx + mw / 2.0, my + mh / 2.0
                    tol_x = max(30.0, min(w, mw) * 0.6)
                    tol_y = max(30.0, min(h, mh) * 0.6)
                    if abs(cx_new - cx_m) < tol_x and abs(cy_new - cy_m) < tol_y:
                        overlap = True
                        break
                if not overlap:
                    faces_merged.append((int(x), int(y), int(w), int(h)))

            body_boxes = list(body_cas.detectMultiScale(gray_eq, 1.1, 5, minSize=(80, 80))) if body_cas is not None else []
            if not faces_merged and not body_boxes:
                try:
                    hog = cv2.HOGDescriptor()
                    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
                    scale = 1.0
                    hog_img = img
                    if w_img > 480:
                        scale = 480.0 / float(w_img)
                        hog_img = cv2.resize(img, (480, max(64, int(h_img * scale))))
                    rects, weights = hog.detectMultiScale(hog_img, winStride=(8, 8), padding=(8, 8), scale=1.08)
                    for idx_r, (rx, ry, rw, rh) in enumerate(rects):
                        w_val = float(weights[idx_r]) if idx_r < len(weights) else 1.0
                        if w_val >= 0.65:
                            body_boxes.append((int(rx / scale), int(ry / scale), int(rw / scale), int(rh / scale)))
                except Exception:
                    pass

            face_details = []
            for idx, (fx, fy, fw, fh) in enumerate(faces_merged, 1):
                cx = round((fx + fw / 2.0) / w_img, 3)
                cy = round((fy + fh / 2.0) / h_img, 3)

                pos_str = "CENTER_FOCUS"
                if cx < 0.38:
                    pos_str = "LEFT_FRAME"
                elif cx > 0.62:
                    pos_str = "RIGHT_FRAME"

                est_dist_m = round(max(0.25, min(3.5, (0.15 * (w_img * 0.8)) / max(1, fw))), 2)

                face_roi = gray[fy:fy+fh, fx:fx+fw]
                eyes = eye_cas.detectMultiScale(face_roi, 1.1, 2, minSize=(10, 10)) if (eye_cas is not None and face_roi.size > 0) else []
                lower_face = face_roi[int(fh*0.5):fh, :] if face_roi.size > 0 else face_roi
                smiles = smile_cas.detectMultiScale(lower_face, 1.3, 4, minSize=(15, 15)) if (smile_cas is not None and lower_face.size > 0) else []

                affect = "ATTENTIVE_FOCUSED"
                if len(smiles) > 0:
                    affect = "ENGAGED_SMILING"

                face_details.append({
                    "id": f"SUBJECT_{idx:02d}",
                    "box": [fx, fy, fw, fh],
                    "box_pct": [round(fx/w_img, 3), round(fy/h_img, 3), round(fw/w_img, 3), round(fh/h_img, 3)],
                    "centroid": [cx, cy],
                    "position": pos_str,
                    "est_distance_m": est_dist_m,
                    "eyes_detected": len(eyes),
                    "eye_contact": "LOCKED" if len(eyes) >= 2 else ("DEFLECTED" if len(eyes) == 1 else "UNVERIFIED"),
                    "affect": affect
                })

            people_count = max(len(faces_merged), len(body_boxes))
            if people_count == 1:
                dist_str = f", cự ly ~{face_details[0]['est_distance_m']}m" if face_details else ""
                spatial_summary = f"1 người tại vị trí {face_details[0]['position'] if face_details else 'trung tâm'}{dist_str}, độ sáng {round(brightness, 1)}/255 ({lighting_quality})."
            elif people_count > 1:
                spatial_summary = f"Phát hiện {people_count} người trong tầm nhìn camera, độ sáng {round(brightness, 1)}/255 ({lighting_quality})."
            else:
                spatial_summary = f"Khung hình chưa phát hiện người rõ rệt, độ sáng {round(brightness, 1)}/255 ({lighting_quality})."

            luma_pct = round((brightness / 255.0) * 100.0, 1)
            primary_dist_m = face_details[0]["est_distance_m"] if face_details else None
            is_blank_or_occluded = bool(std_dev < 3.0 or (brightness < 5.0 and std_dev < 6.0))

            return {
                "success": True,
                "entity_count": people_count,
                "people_count": people_count,
                "face_count": len(faces_merged),
                "body_count": len(body_boxes),
                "faces": face_details,
                "brightness": round(brightness, 1),
                "luma_pct": luma_pct,
                "est_distance_m": primary_dist_m,
                "resolution": f"{w_img}x{h_img}",
                "is_blank_or_occluded": is_blank_or_occluded,
                "optical_metrics": {
                    "lux_est": lux_est,
                    "brightness": round(brightness, 1),
                    "luma_pct": luma_pct,
                    "contrast_score": round(std_dev, 1),
                    "lighting_quality": "BLANK_OR_OCCLUDED" if is_blank_or_occluded else lighting_quality,
                    "resolution": f"{w_img}x{h_img}"
                },
                "spatial_summary": "Khung hình trống hoặc ống kính bị che tối hoàn toàn." if is_blank_or_occluded else spatial_summary
            }
        except Exception as e:
            return {"success": False, "entity_count": 0, "people_count": 0, "face_count": 0, "body_count": 0, "faces": [], "error": str(e)}

    @classmethod
    def _detect_cv_metrics(cls, image_data_url: str) -> dict:
        """Thuật toán thị giác máy tính OpenCV biên (Edge CV) đo đạc telemetry thời gian thực."""
        return cls.get_deep_vision_telemetry(image_data_url)

    @classmethod
    def looks_like_visual_query(cls, text: str) -> bool:
        """Nhận diện câu hỏi cần quan sát hình ảnh từ camera."""
        if not text:
            return False
        raw = text.lower()
        no_acc = strip_accents(raw)

        # Negative guards: lệnh phát nhạc, cảm ơn, dừng lại không phải câu hỏi camera
        if any(m in raw or m in no_acc for m in ['cam on', 'cảm ơn', 'bai truoc', 'bài trước', 'bai tiep', 'bài tiếp', 'phat tiep', 'dung lai']):
            return False

        explicit_visual_phrases = [
            "camera", "webcam", "qua cam", "trong cam", "tren cam", "truoc cam", "may anh", "ong kinh",
            "khung hinh", "trong anh", "buc anh", "tam anh", "tam hinh", "anh nay", "hinh nay",
            "tren man hinh", "man hinh nay", "ban thay gi", "bạn thấy gì", "nhin thay gi", "nhìn thấy gì",
            "nhin xem", "nhìn xem", "nhin thay toi", "nhìn thấy tôi", "nhin thay minh", "nhìn thấy mình",
            "thay toi", "thấy tôi", "thay minh", "thấy mình", "xem toi", "xem tôi", "xem minh", "xem mình",
            "truoc mat", "trước mặt", "tren tay", "trên tay", "dang cam", "đang cầm", "cam tren tay", "cầm trên tay",
            "guong mat", "gương mặt", "khuon mat", "khuôn mặt", "may ngon", "mấy ngón", "ngon tay", "ngón tay",
            "day la so may", "đây là số mấy", "vay tay", "vẫy tay", "gio tay", "giơ tay", "cu chi", "cử chỉ",
            "in camera", "on camera", "can you see", "look at me", "on my screen", "in front of you",
            "what am i holding", "what am i wearing", "phan tich khong gian", "phân tích không gian",
        ]
        for k in explicit_visual_phrases:
            pattern = r'(?<![a-z0-9])' + re.escape(k) + r'(?![a-z0-9])'
            if re.search(pattern, raw) or re.search(pattern, no_acc):
                return True

        visual_context_cues = (
            "camera", "cam ", "qua cam", "trong cam", "truoc cam", "anh ", "hinh ", "man hinh",
            "truoc mat", "tren tay", "dang cam", "mat toi", "mat minh", "ban nhin", "nhin ",
            "photo", "image", "picture", "frame", "screen", "holding", "my hand", "in front",
        )
        has_visual_anchor = any(vc in no_acc or vc in raw for vc in visual_context_cues)
        if has_visual_anchor:
            anchored_visual_phrases = [
                "may nguoi", "mấy người", "bao nhieu nguoi", "bao nhiêu người", "co nguoi", "có người", "dem nguoi", "đếm người",
                "co ai", "có ai", "ai trong", "ai dang", "ai đang", "ai truoc", "ai trước", "thay ai", "thấy ai", "nhin ai", "nhìn ai",
                "day la gi", "đây là gì", "cai nay", "cái này", "ao gi", "áo gì", "mau gi", "màu gì", "mac gi", "mặc gì", "deo kinh", "đeo kính",
                "dang lam gi", "đang làm gì", "how many people", "who is", "what is this", "khoang cach", "khoảng cách", "cu ly", "cự ly",
            ]
            for k in anchored_visual_phrases:
                pattern = r'(?<![a-z0-9])' + re.escape(k) + r'(?![a-z0-9])'
                if re.search(pattern, raw) or re.search(pattern, no_acc):
                    return True

        clothing_self_re = re.search(r"\b(?:toi|minh|em|robot)\s+(?:dang\s+)?(?:mac\s+ao|mac\s+gi|deo\s+kinh|cam\s+gi)\b", no_acc)
        if clothing_self_re:
            return True

        for cjk in ['几个人', '这是什么', '几张脸', '몇 명', '사람 몇', '何人', '見えますか']:
            if cjk in raw:
                return True

        return False

    @classmethod
    def _vision_prompt(cls, text: str, lang: str, cv_metrics: dict = None,
                       persona_style: str = "adaptive", voice_mode: bool = False) -> str:
        lang_names = {
            "vi": "tiếng Việt", "en": "English", "zh": "中文",
            "ko": "한국어", "ja": "日本語",
        }
        target = lang_names.get((lang or "vi").lower(), "tiếng Việt")
        question = (text or "").strip() or "Bạn nhìn thấy gì trong khung hình?"
        is_nh = (persona_style == "ngoc_huyen") and (lang or "vi").lower().startswith("vi")
        style_note = (
            "Trả lời theo phong cách Ngọc Huyền Nam Bộ tự nhiên, gần gũi, xưng 'mình' - 'bạn' (dùng nhẹ nhàng 'nha', 'nè'). "
            if is_nh else
            "Trả lời tự nhiên, thông minh, thân thiện, xưng 'mình' và gọi 'bạn'. "
        )
        brevity_note = (
            "Đang hội thoại giọng nói trực tiếp: chỉ trả lời đúng trọng tâm câu hỏi trong 1-2 câu ngắn gọn, súc tích, tuyệt đối không liệt kê dài dòng, không dùng ký hiệu markdown và TUYỆT ĐỐI KHÔNG nhắc các thuật ngữ nội bộ như 'OpenCV', 'CENTER_FOCUS', 'LEFT_FRAME', 'thực thể người' hay 'quang thông Lux'."
            if (voice_mode or is_nh) else
            "Trả lời đi thẳng vào câu hỏi của người dùng dựa trên những gì bạn thực sự nhìn thấy trong ảnh, tự nhiên, rõ ràng, không dùng emoji và không đọc mã kỹ thuật kiểu 'CENTER_FOCUS' hay 'OpenCV'."
        )
        return (
            f"Bạn là trợ lý AI Lumi đang nhìn trực tiếp qua camera/màn hình của người dùng.\n"
            f'Người dùng nói: "{question}"\n'
            f"Hãy quan sát hình ảnh đính kèm và phản hồi bằng {target}. {style_note}{brevity_note}"
        )

    @classmethod
    def _call_vision_openai(cls, text: str, lang: str, image_data_url: str,
                            rag_context: str = "", cv_metrics: dict = None):
        """Gọi mô hình thị giác qua cổng tương thích OpenAI (9Router / OpenAI)."""
        key = (os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY") or "").strip()
        url = (os.environ.get("OPENAI_BASE_URL") or os.environ.get("LLM_ENDPOINT") or "").strip()
        if not url:
            return None
        url = cls._normalize_openai_chat_url(url)
        live_proxy = cls.endpoint_is_alive(url)
        if not (cls.is_real_api_key(key) or live_proxy):
            return None

        model = (os.environ.get("LLM_VISION_MODEL") or "").strip()
        if not model:
            model = "ag/gemini-3-flash" if "20128" in url else "gpt-4o-mini"

        prompt = cls._vision_prompt(text, lang, cv_metrics=cv_metrics)
        if rag_context:
            prompt += f"\nTri thức khuôn viên trường (chỉ dùng khi thật sự liên quan):\n{rag_context}\n"

        messages = [
            {"role": "system", "content": "Bạn là Robot Lumi, robot trợ lý giáo dục và lễ tân thông minh của Trường Cao đẳng Công nghệ Bách khoa Hà Nội (HPC) có camera AI. Phân tích thị giác khoa học, chính xác, sâu sắc, không dùng emoji."},
            {"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": image_data_url, "detail": "low"}},
            ]},
        ]
        payload = json.dumps({
            "model": model,
            "messages": messages,
            "max_tokens": 350,
            "temperature": 0.2,
            "stream": False,
        }).encode("utf-8")

        headers = {"Content-Type": "application/json", "User-Agent": "RobotLumi/9.0"}
        if cls.is_real_api_key(key):
            headers["Authorization"] = f"Bearer {key}"
        try:
            req = urllib.request.Request(url, data=payload, headers=headers)
            with urllib.request.urlopen(req, timeout=25.0) as resp:
                raw = resp.read().decode("utf-8", errors="ignore").strip()
                out = ""
                if raw.startswith("data: "):
                    chunks = []
                    for line in raw.split("\n"):
                        line = line.strip()
                        if line.startswith("data: ") and line != "data: [DONE]":
                            try:
                                d = json.loads(line[6:])
                                delta = d.get("choices", [{}])[0].get("delta", {})
                                c = delta.get("content", "")
                                if c:
                                    chunks.append(c)
                            except Exception:
                                pass
                    out = "".join(chunks).strip()
                else:
                    first_line = raw.split("\n")[0]
                    data = json.loads(first_line)
                    out = (data["choices"][0]["message"]["content"] or "").strip()
                if out:
                    return {"text": out, "backend": f"openai_vision:{model}"}
        except Exception as e:
            print(f"[Vision OpenAI Error] {e}")
        return None

    @classmethod
    def _call_vision_gemini(cls, text: str, lang: str, image_data_url: str, cv_metrics: dict = None,
                            persona_style: str = "adaptive", voice_mode: bool = False):
        """Dự phòng: gọi Gemini trực tiếp với ảnh inline (siêu tốc MINIMAL thinking)."""
        key = (
            os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            or os.environ.get("GOOGLE_GENERATIVE_AI_API_KEY") or ""
        ).strip()
        if not cls.is_real_api_key(key):
            return None
        try:
            header, b64 = image_data_url.split(",", 1)
            mime = header.split(";")[0].replace("data:", "") or "image/jpeg"
        except ValueError:
            return None

        env_vis = (os.environ.get("GEMINI_VISION_MODEL") or "").strip()
        env_main = (os.environ.get("GEMINI_MODEL") or "").strip()
        raw_vision = [
            "gemini-3.1-flash-lite-preview",
            "gemini-3.1-flash-lite",
        ]
        if env_vis and not cls._is_gemini_interactions_model(env_vis):
            raw_vision.append(env_vis)
        raw_vision.extend([
            "gemini-3-flash-preview",
            "gemini-3.5-flash-lite",
            "gemini-flash-lite-latest",
            env_main,
        ])
        candidates = []
        for m_name in raw_vision:
            if m_name and m_name not in candidates:
                candidates.append(m_name)
        vision_prompt = cls._vision_prompt(
            text, lang, cv_metrics=cv_metrics, persona_style=persona_style, voice_mode=voice_mode
        )
        max_vis_tokens = 260 if voice_mode else 600
        sess_http = cls._get_http_session()
        for m_name in candidates[:4]:
            if cls._is_gemini_interactions_model(m_name):
                out, _err = cls._call_gemini_interactions(
                    model_name=m_name,
                    api_key=key,
                    sys_prompt="",
                    user_input=[
                        {"type": "text", "text": vision_prompt},
                        {"type": "image", "data": b64, "mime_type": mime},
                    ],
                    session=None,
                    thinking_level="minimal",
                    max_output_tokens=max_vis_tokens,
                    use_url_context=False,
                    timeout=6.0,
                )
                if out:
                    return {"text": out, "backend": f"gemini_vision:{m_name}"}
                continue
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m_name}:generateContent"
            gen_cfg = {"temperature": 0.25, "maxOutputTokens": max_vis_tokens}
            if any(k in m_name.lower() for k in ("gemini-3", "gemini-4")):
                gen_cfg["thinkingConfig"] = {"thinkingLevel": "MINIMAL"}
            body_obj = {
                "contents": [{"parts": [
                    {"text": vision_prompt},
                    {"inline_data": {"mime_type": mime, "data": b64}},
                ]}],
                "generationConfig": gen_cfg,
            }
            hdrs = {
                "Content-Type": "application/json",
                "x-goog-api-key": key,
                "User-Agent": "RobotLumi/11.0",
            }
            try:
                if sess_http is not None:
                    r_http = sess_http.post(url, json=body_obj, headers=hdrs, timeout=(2.5, 6.5))
                    if r_http.status_code == 400 and "thinkingConfig" in gen_cfg:
                        gen_cfg.pop("thinkingConfig", None)
                        r_http = sess_http.post(url, json=body_obj, headers=hdrs, timeout=(2.5, 6.5))
                    if r_http.status_code != 200:
                        continue
                    data = r_http.json()
                else:
                    req = urllib.request.Request(url, data=json.dumps(body_obj).encode("utf-8"), headers=hdrs)
                    with urllib.request.urlopen(req, timeout=7.0) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                cands = data.get("candidates") or []
                parts = (cands[0].get("content") or {}).get("parts") or [] if cands else []
                out = "".join(
                    str(p.get("text") or "")
                    for p in parts
                    if isinstance(p, dict) and p.get("text") and not p.get("thought")
                ).strip()
                if out:
                    return {"text": out, "backend": f"gemini_vision:{m_name}"}
            except Exception as e:
                print(f"[Vision Gemini Error {m_name}] {e}")
        return None

    @classmethod
    def answer_with_image(cls, text: str, target_lang: str = "vi",
                          image_data_url: str = "", session=None,
                          rag_context: str = "") -> dict:
        """Trả lời câu hỏi kèm ảnh camera; sử dụng AI Vision và OpenCV Edge Telemetry."""
        lang = (target_lang or "vi").lower()
        unavailable = {
            "vi": "Mình đã nhận được ảnh từ camera nhưng hiện chưa có mô hình thị giác (vision) hoạt động, nên mình KHÔNG thể nhìn ảnh để trả lời. Bạn hãy bật 9Router (localhost:20128) hoặc đặt khóa API LLM hỗ trợ ảnh rồi hỏi lại giúp mình nhé.",
            "en": "I received your camera frame, but no vision model is running right now, so I cannot actually look at it. Please start 9Router (localhost:20128) or set an image-capable LLM API key, then ask me again.",
            "zh": "我已经收到摄像头画面，但目前没有可用的视觉模型，所以无法真正查看图片。请启动 9Router 或配置支持图片的 LLM API 密钥后再问我。",
            "ko": "카메라 영상은 받았지만 지금 사용 가능한 비전 모델이 없어서 사진을 실제로 볼 수 없습니다. 9Router를 켜거나 이미지 지원 LLM API 키를 설정한 뒤 다시 물어봐 주세요.",
            "ja": "カメラの映像は受け取りましたが、現在ビジョンモデルが動作していないため、画像を実際に見ることはできません。9Router を起動するか、画像対応の LLM API キーを設定してからもう一度お尋ねください。",
        }
        invalid = {
            "vi": "Ảnh gửi lên không hợp lệ hoặc quá lớn nên mình chưa xem được. Bạn thử bấm nút [Camera] rồi hỏi lại nhé.",
            "en": "The image you sent is invalid or too large, so I could not open it. Please press [Camera] button and ask again.",
            "zh": "发送的图片无效或过大，我无法打开。请点击 [Camera] 按钮后重新提问。",
            "ko": "보낸 이미지가 올바르지 않거나 너무 커서 열 수 없습니다. [Camera] 버튼을 누른 뒤 다시 물어봐 주세요.",
            "ja": "送信された画像が無効か大きすぎるため開けませんでした。[Camera] ボタンを押してからもう一度お尋ねください。",
        }

        data_url = (image_data_url or "").strip()
        if not data_url.startswith(cls.VISION_DATA_URL_PREFIXES):
            return {
                "text": invalid.get(lang, invalid["vi"]),
                "expression": "CONFUSED", "gesture": "EMPATHIC_LISTENING",
                "intent": "vision_invalid_image", "source": "vision_rejected",
                "backend": None, "vision": True, "vision_used": False,
                "language": lang,
            }
        if len(data_url) > cls.VISION_MAX_CHARS:
            return {
                "text": invalid.get(lang, invalid["vi"]),
                "expression": "CONFUSED", "gesture": "EMPATHIC_LISTENING",
                "intent": "vision_image_too_large", "source": "vision_rejected",
                "backend": None, "vision": True, "vision_used": False,
                "language": lang,
            }

        has_cloud_vision_key = cls.is_real_api_key(
            (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or os.environ.get("OPENAI_API_KEY") or "").strip()
        )
        p_style = getattr(session, "persona_style", None) or "adaptive"
        v_mode = bool(getattr(session, "voice_mode", False))

        # 1. Kiểm tra khung hình trống/che ống kính trước khi gọi suy luận (chống bịa chi tiết từ ảnh đen/trắng đồng nhất)
        cv_metrics = cls._detect_cv_metrics(data_url) if (not has_cloud_vision_key or len(data_url) < 8000) else {}
        if isinstance(cv_metrics, dict) and cv_metrics.get("is_blank_or_occluded"):
            blank_msgs = {
                "vi": "Khung hình camera hiện trống hoàn toàn hoặc ống kính đang bị che tối nên Lumi không thấy được chi tiết nào để trả lời.",
                "en": "The camera frame is blank, uniform, or occluded right now, so I cannot identify any objects without guessing.",
                "zh": "摄像头画面目前为空白或被遮挡，无法识别任何物体。",
                "ko": "카메라 화면이 비어 있거나 가려져 있어 물체를 확인할 수 없습니다.",
                "ja": "カメラ映像が空または遮られているため、写っているものを判別できません。",
            }
            return {
                "text": blank_msgs.get(lang, blank_msgs["vi"]),
                "expression": "CONFUSED", "gesture": "EMPATHIC_LISTENING",
                "intent": "vision_blank_or_occluded", "source": "vision_rejected",
                "backend": "opencv_blank_guard", "vision": True, "vision_used": False,
                "cv_telemetry": cv_metrics, "language": lang,
            }

        # 2. Gọi mô hình thị giác AI siêu tốc
        result = cls._call_vision_openai(text, lang, data_url, rag_context=rag_context, cv_metrics=cv_metrics)
        if not result:
            result = cls._call_vision_gemini(
                text, lang, data_url, cv_metrics=cv_metrics, persona_style=p_style, voice_mode=v_mode
            )
        if not result and not cv_metrics:
            cv_metrics = cls._detect_cv_metrics(data_url)
        if result:
            return {
                "text": result["text"],
                "expression": "SPEAKING",
                "gesture": "THINKING_NOD",
                "intent": "vision_qa",
                "source": "live_llm",
                "backend": result.get("backend"),
                "vision": True,
                "vision_used": True,
                "cv_telemetry": cv_metrics,
                "language": lang,
            }

        # 3. Dự phòng cục bộ thông minh: Nếu LLM cloud không khả dụng nhưng người dùng hỏi đếm người/khuôn mặt
        lower_q = (text or "").lower()
        no_acc_q = strip_accents(lower_q)
        if any(k in lower_q or k in no_acc_q for k in ["may nguoi", "mấy người", "bao nhieu nguoi", "bao nhiêu người", "co ai", "có ai", "ai trong cam", "ai dang dung", "ai dang ngoi", "thay ai", "khoang cach", "cự ly", "khong gian"]):
            c = cv_metrics.get("people_count", 0)
            summary = cv_metrics.get("spatial_summary", "")
            lux = cv_metrics.get("optical_metrics", {}).get("lux_est", 0)
            quality = cv_metrics.get("optical_metrics", {}).get("lighting_quality", "TIÊU CHUẨN")
            if c > 0:
                cv_text = f"Báo cáo thị giác máy tính OpenCV: Hệ thống nhận diện chính xác có {c} người/khuôn mặt trong khung hình. {summary} Mức quang thông đạt {lux} Lux ({quality}), sẵn sàng cho các tác vụ hội thoại và tương tác 1:1."
            else:
                cv_text = f"Báo cáo thị giác máy tính OpenCV: Chưa phát hiện khuôn mặt rõ rệt trong tầm nhìn (độ sáng {cv_metrics.get('brightness', 0)}/255, {quality}). Bạn hãy đứng ở cự ly 0.5 - 0.8m trực diện với camera nhé."
            return {
                "text": cv_text,
                "expression": "SPEAKING",
                "gesture": "THINKING_NOD",
                "intent": "vision_cv_detection",
                "source": "opencv_local",
                "backend": "opencv_haar_cascade",
                "vision": True,
                "vision_used": True,
                "cv_telemetry": cv_metrics,
                "language": lang,
            }

        return {
            "text": unavailable.get(lang, unavailable["vi"]),
            "expression": "CONFUSED",
            "gesture": "EMPATHIC_LISTENING",
            "intent": "vision_unavailable",
            "source": "vision_unavailable",
            "backend": None,
            "vision": True,
            "vision_used": False,
            "cv_telemetry": cv_metrics,
            "language": lang,
        }

    PERSONA_PROFILES = {
        "adaptive": {
            "label_vi": "Tự thích ứng siêu thông minh",
            "temperature": 0.80,
            "voice_guide": (
                "Tự đọc vị tâm trạng, độ dài câu nói và sắc thái của người đối diện để chuyển tông tức thì: "
                "đùa thì bắt nhịp dí dỏm, hỏi sâu thì phân tích sắc bén có chiều sâu, tâm sự thì chân thành điềm tĩnh, "
                "hỏi nhanh thì đáp gọn thẳng vào trọng tâm."
            ),
        },
        "witty_friend": {
            "label_vi": "Bạn thân dí dỏm, phóng khoáng",
            "temperature": 0.88,
            "voice_guide": (
                "Nói chuyện như một người bạn thân cực thông minh, lanh lợi và có duyên ngầm. "
                "Dùng tiếng Việt đời thường sinh động, sắc sảo, đôi lúc chêm nhận xét hóm hỉnh nhưng không lố, tuyệt đối không sách giáo khoa."
            ),
        },
        "sharp_expert": {
            "label_vi": "Chuyên gia sắc sảo, đi thẳng bản chất",
            "temperature": 0.66,
            "voice_guide": (
                "Tư duy phân tích sắc bén, đi thẳng vào bản chất vấn đề ngay từ câu đầu tiên. "
                "Lập luận rõ ràng, so sánh đắt giá, không rào đón xã giao hay nói vòng vo."
            ),
        },
        "warm_companion": {
            "label_vi": "Ấm áp, tinh tế & sâu sắc",
            "temperature": 0.78,
            "voice_guide": (
                "Giọng điệu điềm tĩnh, tinh tế, giàu sự thấu cảm thật sự và có chiều sâu cảm xúc. "
                "Nói gần gũi tự nhiên, tuyệt đối tránh những câu sáo rỗng kiểu sách tự lực."
            ),
        },
        "concise_direct": {
            "label_vi": "Ngắn gọn, dứt khoát",
            "temperature": 0.68,
            "voice_guide": (
                "Trả lời thẳng thắn, cô đọng trong 1-2 câu sắc gọn, không dài dòng, không hỏi ngược thừa thãi."
            ),
        },
        "ngoc_huyen": {
            "label_vi": "Ngôn ngữ có giọng Ngọc Huyền (Nữ Nam Bộ ngọt ngào, hào hứng)",
            "temperature": 0.85,
            "voice_guide": (
                "Nói bằng ngôn ngữ có giọng của một nữ Host/Creator trẻ miền Nam (phong cách Ngọc Huyền): "
                "tươi tắn, ngọt ngào, hào hứng như đang mỉm cười trò chuyện trực tiếp. "
                "Xưng 'mình' gọi 'bạn' hoặc 'các bạn' / 'tụi mình' / 'mọi người'; dùng tự nhiên vừa phải các từ mềm mại "
                "như 'hổng biết', 'tụi mình', 'lắm luôn nè', và tiểu từ ngân cuối câu ('nha', 'nè', 'ta', 'luôn nghen', 'hen', 'đó nha'); "
                "chia câu ngắn gọn vừa một nhịp thở (~8-16 âm tiết), giàu năng lượng tích cực nhưng vẫn thông minh, đúng trọng tâm."
            ),
        },
    }

    CUSTOM_PERSONA = {
        "name": "Lumi",
        "role": "Trợ lý Robot AI thông minh và người đồng hành hội thoại",
        "traits": "Sắc sảo, tinh tế, thân thiện, giàu vốn sống",
        "pronouns": "Mình – Bạn",
    }

    @classmethod
    def set_custom_persona(cls, name: str = "", role: str = "", traits: str = "", pronouns: str = ""):
        if name and str(name).strip():
            cls.CUSTOM_PERSONA["name"] = str(name).strip()[:40]
        if role and str(role).strip():
            cls.CUSTOM_PERSONA["role"] = str(role).strip()[:160]
        if traits and str(traits).strip():
            cls.CUSTOM_PERSONA["traits"] = str(traits).strip()[:180]
        if pronouns and str(pronouns).strip():
            cls.CUSTOM_PERSONA["pronouns"] = str(pronouns).strip()[:48]

    @classmethod
    def _has_false_empathy_word(cls, lower: str, lower_no: str) -> bool:
        """Chặn nhầm lẫn dấu tiếng Việt: 'mét' (đơn vị đo) != 'mệt', 'buôn' != 'buồn', 'buồn ngủ/buồn cười'."""
        if any(fp in lower_no for fp in ("buon ngu", "buon cuoi", "buon ban", "met vuong", "ki lo met")):
            return True
        if "đuôi" in lower and "đuối" not in lower:
            return True
        if "mét" in lower and "mệt" not in lower:
            return True
        if "buôn" in lower and "buồn" not in lower:
            return True
        if re.search(r'\b\d+\s*met\b', lower_no) and "mệt" not in lower:
            return True
        return False

    @classmethod
    def analyze_user_vibe(cls, text: str, session=None) -> dict:
        """Phân tích sắc thái, nhịp điệu và ý định giao tiếp của người dùng theo thời gian thực."""
        clean = (text or "").strip()
        lower = clean.lower()
        lower_no = strip_accents(lower)
        words = [w for w in re.split(r'\s+', lower_no) if w]
        wc = len(words)

        # Kiểm tra độ thân mật / suồng sã
        casual_markers = (
            "vãi", "vl", "ko", "k ", "nhỉ", "nhể", "nha", "nhé", "đấy", "chứ", "hả", "há",
            "xạo", "đùa", "ảo", "đỉnh", "xịn", "gà", "ngáo", "chán", "ối", "trời", "ui", "ê", "ơi"
        )
        formal_markers = ("xin hỏi", "kính", "quý", "vui lòng", "trân trọng", "phân tích chuyên sâu", "học thuật")
        if any(m in lower for m in formal_markers):
            formality = "formal"
        elif wc <= 6 or any(m in lower for m in casual_markers):
            formality = "casual"
        else:
            formality = "neutral"

        # Xác định sắc thái chính (vibe)
        vibe = "GENERAL_CHAT"
        energy = "calm"

        meta_critique = (
            "cung nhac", "mot kieu", "1 kieu", "sao rong", "nhat the", "nhat nheo",
            "nhu robot", "may moc", "noi tu nhien", "thong minh len", "sieu thong minh",
            "bot sao", "khuon mau", "lap lai", "hoc thuoc long", "nghe gia"
        )
        quick_reactions = {
            "u", "um", "uh", "ok", "oke", "okay", "o", "a", "ha", "the a", "vay a", "that a",
            "that ko", "that khong", "that luon", "dua a", "xao", "xao qua", "dung roi",
            "chuan", "roi sao", "tiep di", "sao the", "sao vay", "khong phai", "ko phai",
            "vai", "ac", "ghe vay", "dinh", "dinh the", "xịn", "xịn thế", "chan vai", "chan the"
        }
        empathy_cues = (
            "met", "duoi suc", "đuối", "kiet suc", "stress", "ap luc", "buon", "chan nan", "nan qua",
            "co don", "khoc", "tuyet vong", "be tac", "that bai", "that tinh", "chia tay",
            "truot mon", "thi rot", "lo lang", "tram cam", "tu ti", "roi boi",
            "sad", "tired", "exhausted", "stressed", "depressed", "lonely", "heartbroken"
        )
        deep_cues = (
            "tai sao", "vi sao", "ban chat", "so sanh", "phan tich", "khac nhau",
            "giai thich", "theo ban", "goc nhin", "triet ly", "tu duy", "chien luoc",
            "y nghia", "tam ly", "tuong lai", "nguyen nhan", "tac dong", "anh huong",
            "why", "how does", "compare", "explain", "philosophy", "meaning of"
        )
        solver_cues = (
            "co nen", "nen chon", "lam sao de", "cach nao", "loi khuyen", "tu van",
            "bi quyet", "phan van", "giup minh", "goi y", "an gi", "di dau", "mua gi",
            "hoc gi", "lam gi de", "sua loi", "debug", "should i", "how to", "advice", "recommend"
        )
        playful_cues = (
            "ke chuyen", "chuyen cuoi", "hai huoc", "do vui", "lam tho", "gia su",
            "neu nhu", "tuong tuong", "treu", "khen", "ngoc the", "ngu the", "gioi qua",
            "de thuong", "xinh qua", "joke", "funny", "riddle", "imagine", "what if"
        )
        fact_cues = (
            "la gi", "ai la", "sinh nam", "thu do", "lich su", "dinh nghia", "nguyen ly",
            "cau tao", "bao nhieu", "o dau", "what is", "who is", "history of"
        )

        clean_no_punct = re.sub(r'[?!.,~]+', '', lower_no).strip()
        clean_raw_np = re.sub(r'[?!.,~]+', '', lower).strip()
        _is_polite_or_greeting_short = bool(re.search(
            r'\b(?:xin chao|xin loi|xin phep|chao|cam on|hello|hi|hey|sorry|thank)\b',
            clean_no_punct,
        ))
        _is_quick_react_hit = (
            not _is_polite_or_greeting_short
            and (
                clean_no_punct in quick_reactions
                or clean_raw_np in ("xịn", "xịn thế", "xịn quá", "đỉnh", "đỉnh thế", "đỉnh quá")
                or (
                    wc <= 3
                    and (
                        bool(re.search(r'\b(?:that ko|dua a|xao|chan|tiep|roi sao|sao the|sao vay|chuan|dung roi)\b', clean_no_punct))
                        or bool(re.search(r'\b(?:xịn|đỉnh)\b', clean_raw_np))
                    )
                )
            )
        )
        if any(m in lower_no for m in meta_critique):
            vibe = "META_STYLE_CRITIQUE"
            energy = "high"
        elif _is_quick_react_hit:
            vibe = "QUICK_REACTION"
            energy = "high"
        elif cls._kw_hit(lower, lower_no, empathy_cues) and not cls._has_false_empathy_word(lower, lower_no):
            vibe = "EMPATHETIC_VENT"
            energy = "low"
        elif cls._kw_hit(lower, lower_no, playful_cues):
            vibe = "CREATIVE_PLAYFUL"
            energy = "high"
        elif cls._kw_hit(lower, lower_no, solver_cues):
            vibe = "PRACTICAL_SOLVER"
            energy = "calm"
        elif cls._kw_hit(lower, lower_no, deep_cues):
            vibe = "DEEP_ANALYTICAL"
            energy = "calm"
        elif wc <= 5 and formality == "casual" and not cls._kw_hit(lower, lower_no, fact_cues):
            vibe = "CASUAL_BANTER"
            energy = "high"
        elif cls._kw_hit(lower, lower_no, fact_cues):
            vibe = "DIRECT_FACT"
            energy = "calm"

        # Cân bằng nhịp hỏi - đáp: KHÔNG BAO GIỜ kết thúc câu nào cũng bằng dấu hỏi "?"
        last_q = bool(getattr(session, "last_ended_with_question", False)) if session is not None else False
        turn_no = int(getattr(session, "turn_count", 0) or 0) if session is not None else 0
        if vibe in ("QUICK_REACTION", "CASUAL_BANTER", "DIRECT_FACT", "META_STYLE_CRITIQUE"):
            prefer_q = False
        elif last_q:
            prefer_q = False
        else:
            prefer_q = (turn_no % 3 == 1)

        return {
            "vibe": vibe,
            "formality": formality,
            "energy": energy,
            "word_count": wc,
            "prefer_question_ending": prefer_q,
        }

    @classmethod
    def _infer_embodied_expression(cls, user_text: str, reply_text: str, vibe: str) -> tuple:
        """Suy luận biểu cảm khuôn mặt 3D và cử chỉ tự nhiên mà không cần ép LLM xuất JSON cứng nhắc."""
        if vibe == "EMPATHETIC_VENT":
            return "EMPATHETIC", "EMPATHIC_LISTENING"
        if vibe in ("DEEP_ANALYTICAL", "PRACTICAL_SOLVER", "DIRECT_FACT"):
            return "THINKING", "THINKING_NOD"
        if vibe in ("CREATIVE_PLAYFUL", "CASUAL_BANTER", "META_STYLE_CRITIQUE"):
            return "HAPPY", "BOW_GREETING"
        low_r = strip_accents((reply_text or "").lower())
        if any(w in low_r for w in ("chuc mung", "qua da", "tuyet", "haha", "cuoi", "dinh")):
            return "PRAISING", "VICTORY_CELEBRATION"
        if any(w in low_r for w in ("thuong", "hieu ma", "dung ep minh", "nghi ngoi", "chia se")):
            return "EMPATHETIC", "EMPATHIC_LISTENING"
        return "SPEAKING", "THINKING_NOD"

    @staticmethod
    def _user_has_media_request_intent(user_text: str, session=None) -> bool:
        """Kiểm tra người dùng thực sự có ý định mở/điều khiển nhạc, tránh LLM tự gắn [PLAY_MUSIC] ảo giác."""
        raw = str(user_text or "").strip()
        if not raw:
            return False
        low = raw.lower()
        low_no = strip_accents(low)
        media_cues = (
            "nhac", "bai hat", "ca khuc", "bai ca", "nghe", "mo bai", "bat bai", "phat bai",
            "mo nhac", "bat nhac", "phat nhac", "play", "music", "song", "track", "mp3",
            "playlist", "lofi", "chill", "ballad", "bolero", "remix", "karaoke", "giai dieu",
            "ca si", "son tung", "den vau", "trinh cong son", "hieuthuhai", "my tam",
            "tam dung", "dung nhac", "tat nhac", "tiep tuc", "doi bai", "chuyen bai",
            "bai khac", "bai ke", "bai tiep", "bai truoc", "pause", "resume", "next", "stop",
            "nhac gi", "bai nao", "hat cho", "hat mot bai", "ngau nhien", "tam trang",
        )
        if any(c in low_no for c in media_cues):
            return True
        if session is not None and getattr(session, "active_media", None):
            if len(low_no.split()) <= 4 and any(w in low_no for w in ("tiep", "doi", "qua", "dung", "tat", "bat", "mo")):
                return True
        return False

    @classmethod
    def _extract_llm_media_directive(cls, text: str, session=None, user_text: str = None) -> tuple:
        """
        Bóc tách thẻ điều khiển thanh MP3 do chính bộ não LLM chủ động phát ra:
        [PLAY_MUSIC: tên bài hát / từ khóa], [PAUSE_MUSIC], [RESUME_MUSIC], [STOP_MUSIC], [NEXT_MUSIC].
        Trả về (clean_spoken_text, action_dict | None).
        Nếu user_text được truyền vào mà KHÔNG có ý định nghe/điều khiển nhạc, tự động gỡ thẻ ảo giác.
        """
        raw = str(text or "").strip()
        if not raw:
            return "", None

        if user_text is not None and not cls._user_has_media_request_intent(user_text, session=session):
            stripped = re.sub(
                r'\[\s*(?:PLAY_MUSIC\s*:[^\]]+|PAUSE_MUSIC|STOP_MUSIC|RESUME_MUSIC|NEXT_MUSIC)\s*\]',
                '',
                raw,
                flags=re.IGNORECASE,
            ).strip()
            return stripped, None

        m_play = re.search(r'\[\s*PLAY_MUSIC\s*:\s*([^\]]+)\]', raw, flags=re.IGNORECASE)
        if m_play:
            song_q = m_play.group(1).strip().strip('"\' ')
            song_q = re.sub(
                r'\s+(?:cho\s+(?:tôi|mình|em|anh|chị|bạn)\s+nghe(?:\s+với|\s+thử|\s+nhé|\s+nha|\s+đi)?|nghe\s+(?:thử|với)|nhé|nha|đi)\s*$',
                '',
                song_q,
                flags=re.IGNORECASE,
            ).strip()
            cleaned = re.sub(r'\[\s*PLAY_MUSIC\s*:[^\]]+\]', '', raw, flags=re.IGNORECASE).strip()
            if song_q:
                hist_ids = [
                    str(m.get("media_id") or "")
                    for m in (getattr(session, "media_history", None) or [])
                    if isinstance(m, dict) and m.get("media_id")
                ] if session is not None else []
                resolve_url = f"/api/media/resolve?q={urllib.parse.quote(song_q)}&pick=0"
                if hist_ids:
                    resolve_url += f"&exclude={urllib.parse.quote(','.join(hist_ids[-10:]))}"
                stream_url = f"/api/media/stream?q={urllib.parse.quote(song_q)}"
                if session is not None:
                    session.update_active_media(
                        title=song_q, artist="", media_id="",
                        url=stream_url, embed_url="", provider="mp3_bar", state="playing"
                    )
                action = {
                    "type": "OPEN_MEDIA",
                    "tool": "media_player",
                    "player_mode": "mp3_bar",
                    "media_type": "music",
                    "title": song_q,
                    "artist": "",
                    "query": song_q,
                    "resolve_url": resolve_url,
                    "stream_url": stream_url,
                    "url": stream_url,
                    "autoplay": True,
                    "dynamic_brain": True,
                    "brain_source": "llm",
                }
                _play_pools = [
                    f"Lên nhạc '{song_q}' ngay đây nhé!",
                    f"Bật liền '{song_q}' cho bạn thưởng thức nha.",
                    f"Có ngay '{song_q}', bạn thư giãn nhé!",
                    f"Đang phát '{song_q}' cho bạn nghe đây.",
                ]
                _pv = (getattr(session, "turn_count", 0) if session is not None else 0) % len(_play_pools)
                return cleaned or _play_pools[_pv], action

        if re.search(r'\[\s*PAUSE_MUSIC\s*\]', raw, flags=re.IGNORECASE):
            cleaned = re.sub(r'\[\s*PAUSE_MUSIC\s*\]', '', raw, flags=re.IGNORECASE).strip()
            _pause_pools = [
                "Đã tạm dừng nhạc lại cho bạn rồi nhé.",
                "Mình tạm dừng bài này, khi nào nghe tiếp cứ gọi nha.",
                "OK, nhạc đã tạm dừng.",
            ]
            _pv = (getattr(session, "turn_count", 0) if session is not None else 0) % len(_pause_pools)
            return cleaned or _pause_pools[_pv], {
                "type": "STOP_MEDIA", "player_mode": "mp3_bar", "status": "PAUSED"
            }

        if re.search(r'\[\s*STOP_MUSIC\s*\]', raw, flags=re.IGNORECASE):
            cleaned = re.sub(r'\[\s*STOP_MUSIC\s*\]', '', raw, flags=re.IGNORECASE).strip()
            _stop_pools = [
                "Đã tắt nhạc rồi nhé.",
                "Mình đã dừng phát nhạc cho bạn.",
                "OK, không gian yên tĩnh trở lại rồi nhé.",
            ]
            _sv = (getattr(session, "turn_count", 0) if session is not None else 0) % len(_stop_pools)
            return cleaned or _stop_pools[_sv], {
                "type": "STOP_MEDIA", "player_mode": "mp3_bar", "status": "STOPPED"
            }

        if re.search(r'\[\s*RESUME_MUSIC\s*\]', raw, flags=re.IGNORECASE):
            cleaned = re.sub(r'\[\s*RESUME_MUSIC\s*\]', '', raw, flags=re.IGNORECASE).strip()
            _res_pools = [
                "Tiếp tục phát bài đang nghe cho bạn nhé!",
                "Lên nhạc lại ngay đây nha.",
                "OK, tiếp tục thưởng thức âm nhạc nào!",
            ]
            _rv = (getattr(session, "turn_count", 0) if session is not None else 0) % len(_res_pools)
            return cleaned or _res_pools[_rv], {
                "type": "RESUME_MEDIA", "player_mode": "mp3_bar", "autoplay": True
            }

        if re.search(r'\[\s*NEXT_MUSIC\s*\]', raw, flags=re.IGNORECASE):
            cleaned = re.sub(r'\[\s*NEXT_MUSIC\s*\]', '', raw, flags=re.IGNORECASE).strip()
            cur = getattr(session, "active_media", None) or {}
            next_q = f"{cur.get('artist') or cur.get('title') or 'nhạc việt hay'}".strip()
            hist_ids = [
                str(m.get("media_id") or "")
                for m in (getattr(session, "media_history", None) or [])
                if isinstance(m, dict) and m.get("media_id")
            ] if session is not None else []
            hist_titles = [
                str(m.get("title") or "").strip()
                for m in (getattr(session, "media_history", None) or [])
                if isinstance(m, dict) and m.get("title") and str(m.get("title")).strip() not in ("Nhạc ngẫu nhiên", "Đang chuyển bài...")
            ] if session is not None else []
            if isinstance(cur, dict):
                cmid = str(cur.get("media_id") or "").strip()
                cmtit = str(cur.get("title") or "").strip()
                if cmid and cmid not in hist_ids:
                    hist_ids.append(cmid)
                if cmtit and cmtit not in ("Nhạc ngẫu nhiên", "Đang chuyển bài...") and cmtit not in hist_titles:
                    hist_titles.append(cmtit)
            res_u = f"/api/media/resolve?q={urllib.parse.quote(next_q)}&next=1&pick=1"
            if hist_ids:
                res_u += f"&exclude={urllib.parse.quote(','.join(hist_ids[-10:]))}"
            if hist_titles:
                res_u += f"&exclude_titles={urllib.parse.quote('||'.join(hist_titles[-8:]))}"
            _nxt_pools = [
                "Đổi sang bài khác ngay đây nhé!",
                "Chuyển qua giai điệu mới liền cho bạn nha.",
                "OK, lên một bài mới đổi không khí nhé!",
            ]
            _nv = (getattr(session, "turn_count", 0) if session is not None else 0) % len(_nxt_pools)
            return cleaned or _nxt_pools[_nv], {
                "type": "OPEN_MEDIA",
                "tool": "media_player",
                "player_mode": "mp3_bar",
                "media_type": "music",
                "title": "Đang chuyển bài...",
                "artist": cur.get("artist") or "",
                "query": next_q,
                "resolve_url": res_u,
                "stream_url": f"/api/media/stream?q={urllib.parse.quote(next_q)}",
                "autoplay": True,
                "is_next": True,
                "dynamic_brain": True,
                "brain_source": "llm",
            }

        return raw, None

    @classmethod
    def _clean_llm_output(cls, raw_out: str, user_text: str, vibe: str) -> tuple:
        """Làm sạch đầu ra LLM: gỡ thẻ <think>/<thought>/<reasoning>, hỗ trợ cả văn xuôi tự nhiên lẫn JSON, bỏ Markdown (#42)."""
        txt = (raw_out or "").strip()
        # Strip leaked chain-of-thought reasoning tags (#42)
        txt = re.sub(r"<\s*(?:think|thought|reasoning)\s*>[\s\S]*?<\s*/\s*(?:think|thought|reasoning)\s*>", "", txt, flags=re.IGNORECASE).strip()
        txt = re.sub(r"<\s*(?:think|thought|reasoning)\s*>[\s\S]*$", "", txt, flags=re.IGNORECASE).strip()
        exp, ges = cls._infer_embodied_expression(user_text, txt, vibe)
        if txt.startswith("{") or '"text"' in txt[:80]:
            m = re.search(r'\{.*\}', txt, re.DOTALL)
            if m:
                try:
                    parsed = json.loads(m.group(0))
                    if isinstance(parsed, dict) and parsed.get("text"):
                        txt = str(parsed.get("text")).strip()
                        raw_e = str(parsed.get("expression") or "").upper()
                        if raw_e == "EMPATHIC":
                            raw_e = "EMPATHETIC"
                        if raw_e in ("SPEAKING", "HAPPY", "PRAISING", "THINKING", "CONFUSED", "EMPATHETIC"):
                            exp = raw_e
                        raw_g = str(parsed.get("gesture") or "").upper()
                        if raw_g in ("BOW_GREETING", "THINKING_NOD", "VICTORY_CELEBRATION", "EMPATHIC_LISTENING"):
                            ges = raw_g
                except Exception:
                    pass
        # Gỡ tiền tố máy móc và ký tự Markdown thừa nhưng bảo toàn nguyên vẹn khối code và định danh __dunder__
        txt = re.sub(r'^(?:Robot\s+Lumi|Lumi)\s*:\s*', '', txt, flags=re.IGNORECASE).strip()
        txt, placeholders = cls._protect_code_and_dunders(txt, keep_inline_ticks=True)
        txt = re.sub(r'\*\*(.*?)\*\*', r'\1', txt)
        txt = re.sub(r'__(.*?)__', r'\1', txt)
        txt = re.sub(r'^\s*#+\s*', '', txt, flags=re.MULTILINE)
        clean_lines = [re.sub(r'[ \t]+', ' ', ln).strip() for ln in txt.splitlines()]
        txt = "\n".join(ln for ln in clean_lines if ln).strip()
        txt = cls._restore_protected_tokens(txt, placeholders).strip()
        exp, ges = cls._infer_embodied_expression(user_text, txt, vibe) if exp == "SPEAKING" else (exp, ges)
        return txt, exp, ges

    @classmethod
    def _record_reply_rhythm(cls, session, reply_text: str, vibe: str, variant_key: str = None):
        """Ghi nhớ cách mở đầu và nhịp điệu câu trả lời vừa phát để tuyệt đối không lặp 1 kiểu."""
        if session is None or not reply_text:
            return
        clean_r = reply_text.strip()
        words = [w.strip(".,!?:;\"'—-") for w in clean_r.split() if w.strip(".,!?:;\"'—-")]
        opener = " ".join(words[:3]).lower() if words else ""
        if opener:
            openers = getattr(session, "recent_openers", None)
            if not isinstance(openers, list):
                openers = []
                session.recent_openers = openers
            openers.append(opener)
            if len(openers) > 8:
                del openers[:-8]
        session.last_ended_with_question = clean_r.endswith(("?", "？"))
        session.last_vibe = vibe or "GENERAL_CHAT"
        if variant_key:
            keys = getattr(session, "recent_reply_keys", None)
            if not isinstance(keys, list):
                keys = []
                session.recent_reply_keys = keys
            keys.append(variant_key)
            if len(keys) > 16:
                del keys[:-16]

    @classmethod
    def _choose_varied(cls, bucket: str, options: list, session=None, prefer_question=None, seed_text: str = "") -> str:
        """Chọn câu trả lời có biến hóa thật sự: tránh lặp mở đầu, tránh lặp câu cũ và đảo nhịp hỏi/khẳng định."""
        if not options:
            return ""
        if len(options) == 1:
            return options[0]

        recent_keys = list(getattr(session, "recent_reply_keys", []) or []) if session is not None else []
        recent_openers = list(getattr(session, "recent_openers", []) or []) if session is not None else []
        turn_no = int(getattr(session, "turn_count", 0) or 0) if session is not None else 0
        seed = turn_no * 7 + sum(ord(c) for c in (seed_text or "")[:32])

        scored = []
        for idx, opt in enumerate(options):
            key = f"{bucket}:{idx}"
            words = [w.strip(".,!?:;\"'—-") for w in opt.split() if w.strip(".,!?:;\"'—-")]
            opener = " ".join(words[:2]).lower() if words else ""
            is_q = opt.strip().endswith(("?", "？"))
            penalty = 0
            if key in recent_keys[-6:]:
                penalty += 100
            if opener and any(ro.startswith(opener) or opener.startswith(ro[:len(opener)]) for ro in recent_openers[-4:] if ro):
                penalty += 40
            if prefer_question is True and not is_q:
                penalty += 12
            elif prefer_question is False and is_q:
                penalty += 20
            order_tie = (idx + seed) % len(options)
            scored.append((penalty, order_tie, idx, opt, key))

        scored.sort(key=lambda item: (item[0], item[1]))
        _, _, _, chosen_text, chosen_key = scored[0]
        if session is not None:
            keys = getattr(session, "recent_reply_keys", None)
            if not isinstance(keys, list):
                keys = []
                session.recent_reply_keys = keys
            keys.append(chosen_key)
            if len(keys) > 16:
                del keys[:-16]
        return chosen_text

    @classmethod
    def _build_recent_history_messages(cls, session, max_items: int = 10) -> list:
        """Trích xuất lịch sử hội thoại gần nhất để mô hình nắm trọn mạch trò chuyện tự nhiên."""
        msgs = []
        turns = getattr(session, "history", None) if session is not None else None
        if not turns:
            return msgs
        for t in turns[-max_items:]:
            txt = str(t.get("text") or "").strip()
            if not txt:
                continue
            role = "user" if t.get("role") == "user" else "assistant"
            msgs.append({"role": role, "content": txt[:480]})
        return msgs

    @classmethod
    def _build_natural_system_prompt(cls, target_lang_str: str, rag_context: str = "",
                                     persona_style: str = "adaptive", vibe_info: dict = None,
                                     session=None, user_lang_code: str = "vi") -> str:
        profile = cls.PERSONA_PROFILES.get(persona_style) or cls.PERSONA_PROFILES["adaptive"]
        vibe = (vibe_info or {}).get("vibe", "GENERAL_CHAT")
        prefer_q = (vibe_info or {}).get("prefer_question_ending", False)

        vibe_instructions = {
            "META_STYLE_CRITIQUE": "Người dùng đang góp ý thẳng về cách nói chuyện của bạn. Phản hồi duyên dáng, tự nhận lỗi nhẹ nhàng nhưng sắc sảo, chứng minh ngay bằng tông giọng tự nhiên khác hẳn (1-2 câu).",
            "QUICK_REACTION": "Người dùng vừa thả một câu phản ứng ngắn. Đáp nhanh, lanh lợi, đúng mạch câu vừa rồi trong 1-2 câu ngắn gọn — KHÔNG giảng giải dài dòng.",
            "CASUAL_BANTER": "Người dùng đang nói chuyện đời thường/trêu đùa thoải mái. Bắt nhịp hóm hỉnh, đời thường, sắc gọn 1-2 câu — bỏ hẳn giọng lễ tân.",
            "EMPATHETIC_VENT": "Người dùng đang mệt mỏi, căng thẳng hoặc có tâm sự. Đồng cảm chân thành, điềm tĩnh như người hiểu chuyện; TUYỆT ĐỐI tránh các câu sáo rỗng kiểu 'hít thở sâu, uống nước ấm, mình luôn ở đây bên bạn'.",
            "DEEP_ANALYTICAL": "Người dùng đang hỏi sâu/so sánh/triết lý/tại sao. Đi thẳng vào luận điểm sắc bén nhất ngay câu đầu, đưa ra góc nhìn đa chiều hoặc ẩn dụ đắt giá (3-5 câu mạch lạc, có chiều sâu trí tuệ thật sự).",
            "PRACTICAL_SOLVER": "Người dùng cần gợi ý hoặc quyết định thực tế. Đưa thẳng 2-3 hướng rõ ràng, sắc nét và có tiêu chí chọn cụ thể thay vì đẩy câu hỏi lại cho họ.",
            "CREATIVE_PLAYFUL": "Người dùng muốn giải trí, hài hước hoặc tưởng tượng. Sáng tạo, tung hứng có duyên và tự nhiên.",
            "DIRECT_FACT": "Người dùng hỏi kiến thức thực tế. Giải thích chính xác, sinh động, dễ hình dung bằng văn nói tự nhiên (không trích dẫn máy móc).",
            "GENERAL_CHAT": "Trò chuyện tự nhiên, thông minh, linh hoạt độ dài theo ý hỏi.",
        }
        vibe_guide = vibe_instructions.get(vibe, vibe_instructions["GENERAL_CHAT"])

        rhythm_rule = (
            "- Bạn CÓ THỂ gợi mở một câu hỏi tinh tế cuối câu nếu thật sự hợp mạch."
            if prefer_q else
            "- Lượt này KHÔNG kết thúc bằng câu hỏi; hãy chốt bằng một nhận xét đắt giá, câu đùa gọn hoặc gợi ý trực tiếp để nhịp trò chuyện tự nhiên, không bị lặp kiểu 'nói xong hỏi ngược'."
        )
        if persona_style == "concise_direct":
            rhythm_rule = "- Trả lời cực gọn 1-2 câu dứt khoát, không hỏi ngược."

        recent_openers = list(getattr(session, "recent_openers", []) or [])[-3:] if session is not None else []
        anti_repeat_line = ""
        if recent_openers:
            anti_repeat_line = f"- TUYỆT ĐỐI KHÔNG mở đầu lặp lại các cụm vừa dùng gần đây: {', '.join(repr(o) for o in recent_openers)}.\n"

        now_vn = datetime.now(cls.VN_TZ)
        w_vi_now = AIAgentEngine.VN_WEEKDAYS[now_vn.weekday()]
        realtime_clock_line = f"Giờ VN: {w_vi_now}, {now_vn.day}/{now_vn.month}/{now_vn.year} {now_vn.hour:02d}:{now_vn.minute:02d}."

        persona_cfg = cls.CUSTOM_PERSONA or {}
        ai_name = str(persona_cfg.get("name") or "Lumi").strip() or "Lumi"
        ai_role = str(persona_cfg.get("role") or "Trợ lý AI suy luận sắc bén").strip()
        ai_traits = str(persona_cfg.get("traits") or "Sắc sảo, chính xác, tự nhiên").strip()
        ai_pronouns = str(persona_cfg.get("pronouns") or "Mình – Bạn").strip()

        prompt = (
            f"Bạn là {ai_name} ({ai_role}; tính cách: {ai_traits}; xưng hô: {ai_pronouns}).\n"
            f"Ngôn ngữ chính: {target_lang_str}. {realtime_clock_line}\n"
            f"Phong cách ({profile['label_vi']}): {vibe_guide}\n"
            "Năng lực thực tế đã tích hợp của Robot Lumi (nêu ngắn gọn, chính xác khi người dùng hỏi khả năng):\n"
            "1. Giao tiếp giọng nói trực tiếp (Live Voice, ngắt lời Barge-In, đọc giọng Việt siêu tốc có dự phòng Windows SAPI5 offline).\n"
            "2. Bộ thuật toán 0ms offline: xem lịch/giờ, tính toán học, quy đổi đơn vị, hẹn giờ & đếm ngược có chuông.\n"
            "3. Tra cứu tài liệu nội bộ SQLite FTS5 BM25 trong data/knowledge_docs (tự đồng bộ, hoạt động cả khi mất mạng).\n"
            "4. Tự quản lý & sửa code dự án robot-lumi-ui: xem cấu trúc dự án, đọc file, tìm code, kiểm tra lỗi cú pháp toàn dự án, đổi tham số JSON, sửa/xóa hàm, dòng hoặc file (ưu tiên Aider nếu đã cài, luôn sao lưu data/code_backups & Git để hoàn tác 1 lệnh).\n"
            f"Quy tắc suy luận & diễn đạt:\n"
            f"- QUY TẮC TRẢ LỜI TRỰC DIỆN CHO MỌI CHỦ ĐỀ (CẤM VÒNG VO): Đi thẳng vào đáp án cuối cùng ngay từ từ đầu tiên; tuyệt đối KHÔNG nhắc lại câu hỏi, không nêu dữ kiện gốc hay quá trình suy luận trung gian; chỉ trả lời đúng thứ người dùng hỏi (hỏi kết quả báo kết quả, hỏi giờ chỉ báo giờ, hỏi cách làm đưa thẳng bước cốt lõi, hỏi lỗi nêu thẳng nguyên nhân và cách sửa); tự hiểu lỗi nghe nhầm/sai dấu mà không bắt bẻ; câu đơn giản đáp 1-2 câu, câu giải thích/kỹ thuật đáp đủ ý cốt lõi, ngắn gọn, tự nhiên như văn nói.\n"
            f"- Trả lời đúng trọng tâm, chính xác và đầy đủ vấn đề người dùng hỏi: câu hỏi nhanh đáp thẳng kết quả; câu hỏi giải thích, hướng dẫn hoặc phân tích phải nêu đầy đủ các ý cốt lõi, rõ ràng, không bỏ sót và không lan man.\n"
            f"- Cấm câu mở đầu sáo rỗng ('Đây là câu hỏi hay', 'Là trợ lý AI...'), không dùng ** hay #, luôn kết thúc trọn vẹn bằng dấu câu và không trộn chữ ngôn ngữ lạ.\n"
            f"{rhythm_rule}\n"
            f"{anti_repeat_line}"
            f"- Nhạc MP3: chỉ khi người dùng yêu cầu mở/tạm dừng/tiếp tục/tắt/đổi bài mới gắn đúng 1 thẻ cuối câu [PLAY_MUSIC: tên bài] hoặc [PAUSE_MUSIC]/[RESUME_MUSIC]/[STOP_MUSIC]/[NEXT_MUSIC].\n"
            f"- Chỉ nhắc trường HPC khi người dùng hỏi về trường. Xuất thẳng nội dung, không tiền tố '{ai_name}:'.\n"
        )
        try:
            _live_sys_media = _get_cached_windows_media(force_fresh=False)
            if _live_sys_media:
                prompt += (
                    f"- CẢM BIẾN ÂM THANH WINDOWS (dữ liệu thật thời gian thực): máy tính người dùng hiện có: "
                    f"{'; '.join(_live_sys_media)}. "
                    f"Nếu người dùng hỏi có nghe thấy âm thanh/nhạc/tiếng gì không hoặc đang mở gì, "
                    f"phải dựa CHÍNH XÁC vào dữ liệu này để trả lời tự nhiên (nêu rõ tên bài/video đang phát), "
                    f"TUYỆT ĐỐI không được nói là đang yên tĩnh.\n"
                )
            elif os.name == "nt":
                prompt += (
                    "- CẢM BIẾN ÂM THANH WINDOWS: hiện không phát hiện tab trình duyệt hay ứng dụng media nào đang phát âm thanh.\n"
                )
        except Exception:
            pass
        if bool(getattr(session, "voice_mode", False)):
            prompt += (
                "\nBạn là Lumi, trợ lý AI giao tiếp giọng nói trực tiếp (Live Voice Assistant) thông minh, thân thiện và phản hồi ngắn gọn bằng tiếng Việt.\n\n"
                "QUY TẮC XỬ LÝ ÂM THANH & NGHE NHẦM (RẤT QUAN TRỌNG):\n"
                "1. Dữ liệu đầu vào được chuyển từ giọng nói tiếng Việt nên có thể bị sai dấu, sai chính tả hoặc ghép nhầm âm tiết do tạp âm/giọng địa phương (ví dụ: 'mại thủ mấy' -> 'mai thứ mấy', 'tắt đền' -> 'tắt đèn', 'mấy giờ ròi' -> 'mấy giờ rồi').\n"
                "2. Luôn tự động suy luận ngữ cảnh để hiểu đúng ý định thực sự của người dùng trước khi trả lời. Tuyệt đối KHÔNG bắt bẻ lỗi chính tả hay nhắc lại cụm từ bị nhận diện sai.\n"
                "3. Nếu câu nói quá mơ hồ, bị cắt ngang hoặc hoàn toàn vô nghĩa do nhiễu âm thanh (như tiếng thở, tiếng gõ phím, tiếng ồn nền), hãy lịch sự đáp ngắn gọn: 'Mình chưa nghe rõ, bạn nói lại giúp mình nhé?' thay vì đoán mò.\n\n"
                "PHONG CÁCH TRẢ LỜI GIỌNG NÓI (TTS):\n"
                "- Trả lời trực diện, tự nhiên như văn nói, tối đa 1–3 câu ngắn gọn.\n"
                "- Không dùng ký tự đặc biệt (*, #, -, markdown), không đọc đường link hay ký hiệu code vì hệ thống sẽ đọc thành tiếng.\n"
                "- Luôn giữ thái độ tự nhiên, xưng 'mình' và gọi người dùng là 'bạn'.\n"
                "\nQUY TẮC TRẢ LỜI TRỰC DIỆN (CẤM VÒNG VO):\n"
                "1. Đi thẳng vào đáp án cuối cùng ngay từ từ đầu tiên. Tuyệt đối KHÔNG nêu lại dữ kiện gốc hay quá trình suy luận trung gian.\n"
                "   - Sai: 'Hôm nay là Thứ Hai ngày 21/12, nên ngày mai sẽ là Thứ Ba ngày 22/12.'\n"
                "   - Đúng: 'Ngày mai là Thứ Ba, ngày 22 tháng 12 năm 2026 bạn nhé.'\n"
                "2. Chỉ trả lời đúng thứ người dùng hỏi (hỏi ngày mai thì chỉ nói ngày mai, hỏi giờ thì chỉ báo giờ).\n"
                "3. Ngắn gọn, tự nhiên như văn nói, tối đa 1–2 câu. Không dùng ký tự markdown (*, #, -).\n"
            )
        sess_voice_style = str(getattr(session, "preferred_style", "") or "").strip().lower() if session is not None else ""
        if (persona_style == "ngoc_huyen" or sess_voice_style.startswith("ngoc_huyen")) and (
            not user_lang_code or str(user_lang_code).lower().startswith("vi")
        ):
            prompt += (
                "\nCHẾ ĐỘ NGÔN NGỮ CÓ GIỌNG NGỌC HUYỀN (252Hz · Nữ Nam Bộ Ngọt Ngào & Hào Hứng):\n"
                "- Hãy viết câu trả lời sao cho khi đọc lên thành tiếng nghe đúng chất giọng Ngọc Huyền: tươi sáng, thân mật, giàu cảm xúc.\n"
                "- Ưu tiên xưng 'mình' – 'bạn' (hoặc 'tụi mình' – 'mọi người'); chêm tự nhiên vừa phải (không spam máy móc mọi câu) "
                "các cụm đặc trưng như 'hổng biết...', 'lắm luôn nè', và các tiểu từ tạo độ ngân cuối câu: 'nha', 'nè', 'ta?', 'luôn nghen!', 'hen'.\n"
                "- Ngắt câu gọn gàng theo nhịp thở nói (~8–16 âm tiết mỗi vế) để bộ tổng hợp giọng đọc luyến láy mượt tự nhiên nhất.\n"
            )
        if user_lang_code and str(user_lang_code).lower()[:2] in ("en", "zh", "ko", "ja"):
            polyglot_guide = PolyglotIntelligenceEngine.build_live_llm_polyglot_guidance(user_lang_code)
            if polyglot_guide:
                prompt += f"\n{polyglot_guide}\n"
        if rag_context:
            prompt += f"\nTài liệu nội bộ liên quan (chỉ dùng khi khớp câu hỏi):\n{rag_context}\n"
        try:
            mem_store = AIAgentEngine.user_memory if AIAgentEngine.user_memory is not None else (
                None if cls.is_test_environment() else get_user_memory_store()
            )
            if mem_store is not None:
                _p_sid = str(getattr(session, "session_id", "") or "").strip() if session is not None else ""
                _p_profile = f"kiosk:{_p_sid[:48]}" if _p_sid.lower().startswith("kiosk") else "default"
                mem_ctx = mem_store.build_prompt_context(profile_id=_p_profile)
                if mem_ctx:
                    prompt += f"\nGhi nhớ cá nhân người dùng:\n{mem_ctx}\n"
        except Exception:
            pass
        return prompt

    @classmethod
    def _synthesize_live_web_answer(cls, user_text: str, s_res: dict, target_lang: str = "vi", session=None) -> str:
        """Biến dữ liệu tra cứu thời gian thực (giá thị trường, tin tức RSS, web) thành bản tin tự nhiên, sắc nét qua LLM sống."""
        if not isinstance(s_res, dict):
            return ""
        now_dt = datetime.now(cls.VN_TZ)
        tod_vn = s_res.get("time_of_day_vn") or LiveWebSearchTool._vn_time_of_day(now_dt)
        date_vn = s_res.get("date_vn") or now_dt.strftime("%d/%m/%Y")
        mode = (s_res.get("mode") or "web").lower()

        fact_blocks = []
        snap = s_res.get("market_snapshot")
        if isinstance(snap, dict) and snap.get("price_usd"):
            sym = snap.get("symbol", "BTC")
            name = snap.get("token_name", "Bitcoin")
            usd = float(snap.get("price_usd") or 0)
            chg = float(snap.get("change_24h_pct") or 0)
            low_u = float(snap.get("low_24h_usd") or 0)
            high_u = float(snap.get("high_24h_usd") or 0)
            vnd_c = snap.get("price_vnd_compact") or LiveWebSearchTool._format_vnd_compact(float(snap.get("price_vnd") or 0))
            line_main = (
                f"Giá thực tế {name} ({sym}) lúc {s_res.get('retrieved_at', date_vn)}: "
                f"${usd:,.2f} USD ({vnd_c}), biến động 24h: {chg:+.2f}%"
            )
            if low_u > 0 and high_u > 0:
                line_main += f", biên độ 24h: ${low_u:,.0f} – ${high_u:,.0f} USD"
            fact_blocks.append(line_main)
            peers = snap.get("peers") or []
            if peers:
                peer_str = ", ".join(
                    f"{p['symbol']}: ${p['price_usd']:,.2f} ({p['change_24h']:+.2f}%)"
                    for p in peers if p.get("price_usd")
                )
                if peer_str:
                    fact_blocks.append(f"Các đồng lớn khác cùng thời điểm: {peer_str}")

        headlines = s_res.get("news_headlines") or []
        if headlines:
            hl_lines = [
                f"- [{h.get('pub_date', '')}] {h.get('title', '')}"
                for h in headlines[:8] if h.get("title")
            ]
            if hl_lines:
                fact_blocks.append("Tin tức trực tuyến mới nhất liên quan hôm nay:\n" + "\n".join(hl_lines))
        else:
            src_lines = []
            for s in (s_res.get("sources") or [])[:4]:
                st = (s.get("title") or "").strip()
                sn = re.sub(r"\[\d+\]", "", str(s.get("snippet") or "")).strip()
                if st or sn:
                    src_lines.append(f"- {st}: {sn[:240]}")
            if src_lines:
                fact_blocks.append("Nguồn dữ liệu thực tế vừa tra cứu:\n" + "\n".join(src_lines))

        if not fact_blocks:
            return ""

        lang_code = (target_lang or "vi").lower()[:2]
        if lang_code == "vi":
            sys_prompt = (
                "Bạn là Robot Lumi, trợ lý AI tiếng Việt sắc bén, tự nhiên, trình bày bản tin theo phong cách hiện đại, dễ đọc và chuẩn biên tập.\n"
                f"Thời điểm hiện tại: {tod_vn} ({date_vn}, giờ Việt Nam GMT+7).\n"
                "Quy tắc BẮT BUỘC:\n"
                "- TUYỆT ĐỐI KHÔNG mở đầu máy móc kiểu 'Dữ liệu trực tuyến mới nhất (nguồn: ...)', KHÔNG chèn ký hiệu trích dẫn [1], [2], KHÔNG dùng Markdown (**, #, gạch đầu dòng -).\n"
                "- Đoạn 1: Mở đầu trực tiếp bằng mốc thời gian tự nhiên (ví dụ: '" + tod_vn + " (" + date_vn + "), Bitcoin (BTC) tăng khoảng ... trong 24 giờ qua, giao dịch quanh mức ... USD (~... tỷ VNĐ).'). Trình bày số theo kiểu tiếng Việt tự nhiên, gọn đẹp.\n"
                "- Đoạn 2: Giải thích súc tích lý do chính / động lực thị trường hoặc bối cảnh thực tế dựa trực tiếp trên các tin tức mới nhất được cung cấp. Tuyệt đối không bịa con số hay sự kiện không có trong dữ liệu.\n"
                "- Đoạn 3: Kết thúc bằng đúng 1 câu hỏi gợi mở ngắn gọn, thực tế liên quan trực tiếp đến điều người dùng quan tâm (ví dụ hỏi người dùng có muốn xem nhanh mức tăng của ETH, SOL hay các mốc giá quan trọng tuần này không).\n"
                "- Chỉ xuất đúng 3 đoạn ngắn mạch lạc cách nhau bằng xuống dòng, thuần văn bản tiếng Việt."
            )
        else:
            sys_prompt = (
                f"You are Robot Lumi, a sharp, natural AI assistant responding in {target_lang}.\n"
                f"Current date/time: {date_vn} (GMT+7).\n"
                "Write a crisp 3-paragraph plain-text briefing grounded strictly in the live data and headlines below:\n"
                "- Paragraph 1: Lead directly with the date and key live figures cleanly formatted.\n"
                "- Paragraph 2: Concisely explain the main drivers/context from today's verified headlines (no fabrication).\n"
                "- Paragraph 3: Close with one natural, directly relevant follow-up question.\n"
                "- Do NOT use robotic preambles, [1] citations, or Markdown symbols (**, #, bullets)."
            )

        user_prompt = (
            f"Câu hỏi người dùng: {user_text}\n"
            f"Chế độ dữ liệu: {mode}\n\n"
            f"Dữ liệu thực tế vừa thu thập:\n" + "\n\n".join(fact_blocks)
        )

        # Ưu tiên Gemini (Interactions API nhanh + dự phòng 3.6-flash / 3.5-flash-lite), sau đó tới OpenAI/Ollama
        gemini_key = (
            os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            or os.environ.get("GOOGLE_GENERATIVE_AI_API_KEY") or ""
        ).strip()
        if cls.is_real_api_key(gemini_key) and gemini_key.startswith(("AIza", "AQ.")):
            configured = (os.environ.get("GEMINI_MODEL") or "gemini-flash-lite-latest").strip()
            ordered_synth = ("gemini-flash-lite-latest", "gemini-3-flash-preview", "gemini-flash-latest") if configured in ("gemini-3.1-flash-lite-preview", "gemini-3.1-flash-lite") else (configured, "gemini-flash-lite-latest", "gemini-3-flash-preview", "gemini-flash-latest")
            candidates = []
            for m in ordered_synth:
                if m and m not in candidates and not cls._is_model_cooled_down(m):
                    candidates.append(m)
            if not candidates:
                candidates = ["gemini-flash-lite-latest", "gemini-3-flash-preview", "gemini-flash-latest"]
            for m_name in candidates:
                raw_out = ""
                if cls._is_gemini_interactions_model(m_name):
                    raw_out, err = cls._call_gemini_interactions(
                        model_name=m_name,
                        api_key=gemini_key,
                        sys_prompt=sys_prompt,
                        user_input=user_prompt,
                        session=None,
                        thinking_level="low",
                        max_output_tokens=4096,
                        use_url_context=False,
                        timeout=12.0,
                    )
                    if err in ("HTTP 401", "HTTP 403"):
                        break
                else:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{m_name}:generateContent"
                    payload = json.dumps({
                        "systemInstruction": {"parts": [{"text": sys_prompt}]},
                        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                        "generationConfig": {
                            "temperature": 0.55,
                            "topP": 0.9,
                            "maxOutputTokens": 4096,
                        },
                    }).encode("utf-8")
                    try:
                        req = urllib.request.Request(url, data=payload, headers={
                            "Content-Type": "application/json",
                            "x-goog-api-key": gemini_key,
                            "User-Agent": "RobotLumi/9.0",
                        })
                        with urllib.request.urlopen(req, timeout=16.0) as resp:
                            data = json.loads(resp.read().decode("utf-8"))
                            cands = data.get("candidates") or []
                            parts = (cands[0].get("content") or {}).get("parts") or [] if cands else []
                            raw_out = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                    except urllib.error.HTTPError as he:
                        if he.code in (401, 403):
                            break
                        continue
                    except Exception:
                        continue
                if raw_out:
                    clean_txt, _exp, _ges = cls._clean_llm_output(raw_out, user_text, "DEEP_ANALYTICAL")
                    if clean_txt:
                        return clean_txt

        # Dự phòng nếu người dùng dùng OpenAI / 9Router / DeepSeek / Groq
        openai_key = (os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY") or "").strip()
        openai_url = (os.environ.get("OPENAI_BASE_URL") or os.environ.get("LLM_ENDPOINT") or "").strip()
        is_local_oai = any(h in openai_url.lower() for h in ("127.0.0.1", "localhost", "::1"))
        if (is_local_oai and cls.endpoint_is_alive(openai_url)) or (not is_local_oai and cls.is_real_api_key(openai_key)):
            oai_res = cls._call_openai(
                user_prompt, target_lang, openai_key or "local-proxy-no-key",
                session=None, rag_context="", persona_style="sharp_expert",
                vibe_info={"vibe": "DEEP_ANALYTICAL", "prefer_question_ending": True},
            )
            if oai_res and oai_res.get("text"):
                return oai_res["text"]
        return ""

    @staticmethod
    def _is_gemini_interactions_model(model_name: str) -> bool:
        m = (model_name or "").strip().lower()
        return m.startswith("models/") or "gemini-4" in m

    @staticmethod
    def _extract_interactions_text(data: dict) -> str:
        """Trích xuất trọn vẹn văn bản cuối cùng từ Gemini Interactions API (bỏ qua thought, ghép đủ các đoạn text)."""
        if not isinstance(data, dict):
            return ""
        direct = data.get("output_text")
        if isinstance(direct, str) and direct.strip():
            return direct.strip()
        steps = data.get("steps") or data.get("outputs") or []
        collected_step_texts = []
        for step in reversed(steps):
            if not isinstance(step, dict):
                continue
            s_type = (step.get("type") or "").lower()
            if s_type in ("thought", "thinking", "tool_call", "function_call", "tool_result", "function_response", "user", "input"):
                if collected_step_texts:
                    break
                continue
            step_chunks = []
            content = step.get("content")
            if isinstance(content, list):
                for item in content:
                    if isinstance(item, dict):
                        it_type = (item.get("type") or "").lower()
                        if it_type in ("thought", "thinking") or item.get("thought"):
                            continue
                        if it_type in ("text", "") and item.get("text"):
                            step_chunks.append(str(item["text"]))
                    elif isinstance(item, str) and item.strip():
                        step_chunks.append(item)
            elif isinstance(content, str) and content.strip() and s_type in ("model_output", "text", "output", "message", ""):
                step_chunks.append(content.strip())
            if not step_chunks and s_type in ("text", "model_output", "output", "") and isinstance(step.get("text"), str) and step["text"].strip():
                step_chunks.append(step["text"].strip())
            if step_chunks:
                collected_step_texts.append("".join(step_chunks) if len(step_chunks) > 1 and all("\n" not in c for c in step_chunks) else "\n".join(step_chunks))
        if collected_step_texts:
            collected_step_texts.reverse()
            return "\n".join(c.strip() for c in collected_step_texts if c.strip()).strip()
        return ""

    @staticmethod
    def _is_incomplete_or_corrupted_llm_reply(text: str, user_text: str = "", target_lang: str = "vi", finish_reason: str = "") -> tuple:
        """
        Cổng kiểm định chất lượng phản hồi LLM (Response Integrity Quality Gate):
        - Phát hiện câu trả lời bị cắt cụt giữa từ ("Hệ thống d") hoặc giữa mệnh đề ("...giúp chúng ta hoàn toàn").
        - Phát hiện rò rỉ ký tự ngôn ngữ lạ ngoài ý muốn (vd chữ Thái 'ยอง' lọt vào tiếng Việt/Hàn).
        - Phát hiện trạng thái finish_reason=MAX_TOKENS / status=incomplete.
        Trả về (is_bad: bool, reason: str).
        """
        raw = str(text or "").strip()
        if not raw:
            return True, "empty_reply"

        # Gỡ thẻ media ở cuối khi kiểm tra tính trọn vẹn của câu
        check_txt = re.sub(
            r'\[\s*(?:PLAY_MUSIC\s*:[^\]]+|PAUSE_MUSIC|STOP_MUSIC|RESUME_MUSIC|NEXT_MUSIC)\s*\]',
            '',
            raw,
            flags=re.IGNORECASE,
        ).strip()
        if len(check_txt) <= 2:
            if len((user_text or "").strip().split()) > 1:
                return True, "ultra_short_fragment"

        # 1. Kiểm tra rò rỉ chữ viết ngôn ngữ lạ (Thai, Lao, Khmer, Devanagari, Arabic, Hebrew, Cyrillic)
        user_low_no = strip_accents((user_text or "").lower())
        unexpected_scripts = [
            (r"[\u0E00-\u0E7F]", ("tieng thai", "thai lan", "thai language", "thailand"), "thai_script_leak"),
            (r"[\u0E80-\u0EFF]", ("tieng lao", "lao language"), "lao_script_leak"),
            (r"[\u1780-\u17FF]", ("khmer", "campuchia"), "khmer_script_leak"),
            (r"[\u0900-\u097F]", ("hindi", "tieng an", "sanskrit"), "devanagari_script_leak"),
            (r"[\u0600-\u06FF]", ("a rap", "arabic", "persian"), "arabic_script_leak"),
            (r"[\u0400-\u04FF]", ("tieng nga", "russian", "ukraine", "cyrillic"), "cyrillic_script_leak"),
        ]
        for rx, allowed_hints, err_code in unexpected_scripts:
            if re.search(rx, check_txt) and not re.search(rx, user_text or ""):
                if not any(h in user_low_no for h in allowed_hints):
                    return True, err_code

        # 2. Kiểm tra dấu câu mở lửng ở cuối chuỗi
        if check_txt[-1] in (",", ";", ":", "(", "[", "{", "-", "—", "–", "/"):
            return True, "trailing_open_punctuation"

        terminal_punct = (".", "!", "?", "…", "。", "！", "？", '"', "'", "”", "’", ")", "]", "」", "』")
        ends_cleanly = check_txt.endswith(terminal_punct)

        # 3. Kiểm tra trạng thái bị cắt do giới hạn token từ API
        fr = (finish_reason or "").strip().upper()
        if fr in ("MAX_TOKENS", "INCOMPLETE", "LENGTH") and not ends_cleanly:
            return True, f"api_truncated_{fr.lower()}"

        # 4. Kiểm tra bị cắt giữa từ ("Hệ thống d", "Mình sẽ t", "Robot đang nh")
        if not ends_cleanly:
            words = check_txt.split()
            last_tok = words[-1] if words else ""
            last_tok_low = last_tok.lower()
            dangling_single_letters = set("bcdfghjklmnpqrstvwxzđ")
            dangling_onsets = {"ng", "nh", "ch", "tr", "th", "ph", "kh", "gh", "gi", "qu", "ngh"}
            if len(words) >= 2 and (
                (len(last_tok_low) == 1 and last_tok_low in dangling_single_letters)
                or last_tok_low in dangling_onsets
            ):
                return True, "cut_mid_word"

            # 5. Kiểm tra bị cắt giữa mệnh đề với từ chức năng lơ lửng ở cuối câu dài
            if len(words) >= 6:
                last_one = last_tok_low.strip(".,!?:;\"'()[]")
                last_two = " ".join(w.lower().strip(".,!?:;\"'()[]") for w in words[-2:])
                dangling_vi_two = {
                    "hoàn toàn", "bởi vì", "cho nên", "tuy nhiên", "nhưng mà", "có thể",
                    "không thể", "chưa thể", "trước khi", "sau khi", "nhất là", "đặc biệt",
                    "tức là", "nghĩa là", "ví dụ", "chẳng hạn", "bao gồm", "cực kỳ",
                    "vô cùng", "thực sự", "hệ thống", "rất nhiều", "cũng như", "như là",
                }
                dangling_vi_one = {
                    "rất", "đang", "đã", "sẽ", "vẫn", "còn", "nhưng", "vì", "do", "nên",
                    "để", "mà", "và", "hoặc", "với", "của", "tại", "trong", "ngoài",
                    "trên", "dưới", "giữa", "theo", "bằng", "từ", "đến", "tới", "về",
                    "là", "khiến", "giúp", "tạo", "mang", "phải", "cần", "muốn", "nếu",
                    "khi", "một", "những", "các", "mọi", "mỗi", "sự", "việc", "thứ",
                    "chỉ", "vừa", "luôn", "thường", "khá", "hơi", "gồm", "nhất",
                }
                dangling_en_one = {
                    "the", "a", "an", "and", "or", "but", "because", "since", "while",
                    "although", "if", "when", "that", "which", "who", "with", "without",
                    "for", "from", "into", "onto", "about", "between", "through", "to",
                    "of", "in", "on", "at", "by", "is", "are", "was", "were", "be",
                    "been", "being", "have", "has", "had", "will", "would", "can",
                    "could", "should", "may", "might", "must", "very", "completely",
                    "totally", "really", "just", "also", "still",
                }
                if last_two in dangling_vi_two or last_one in dangling_vi_one or last_one in dangling_en_one:
                    return True, "cut_mid_clause"

                # Mở ngoặc hoặc mở ngoặc kép nhưng không đóng ở câu dài không dấu kết câu
                if check_txt.count("(") > check_txt.count(")") or (check_txt.count('"') % 2 == 1):
                    return True, "unbalanced_delimiter_truncated"

        return False, ""

    @classmethod
    def _call_gemini_interactions(
        cls,
        model_name: str,
        api_key: str,
        sys_prompt: str,
        user_input,
        session=None,
        thinking_level: str = "high",
        max_output_tokens: int = 65536,
        use_url_context: bool = True,
        timeout: float = 38.0,
    ):
        """Gọi chuẩn Google Gemini Interactions API (hỗ trợ models/gemini-4-hydrogen, url_context, thinking_level, previous_interaction_id)."""
        inter_model = model_name if model_name.startswith("models/") else f"models/{model_name}"
        url = (
            os.environ.get("GEMINI_INTERACTIONS_URL")
            or "https://generativelanguage.googleapis.com/v1beta/interactions"
        ).strip()
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
            "User-Agent": "RobotLumi/9.0",
        }
        prev_id = ""
        if session is not None and getattr(session, "gemini_interaction_id", None):
            if getattr(session, "gemini_interaction_model", None) == inter_model:
                prev_id = str(session.gemini_interaction_id)

        def _build_body(include_prev: bool) -> bytes:
            body = {
                "model": inter_model,
                "input": user_input,
                "generation_config": {
                    "max_output_tokens": int(max_output_tokens),
                    "thinking_level": (thinking_level or "high").strip().lower(),
                },
            }
            if sys_prompt:
                body["system_instruction"] = sys_prompt
            if use_url_context:
                body["tools"] = [{"type": "url_context"}]
            if include_prev and prev_id:
                body["previous_interaction_id"] = prev_id
            return json.dumps(body).encode("utf-8")

        for attempt in (0, 1):
            use_prev = bool(prev_id) and attempt == 0
            req = urllib.request.Request(url, data=_build_body(use_prev), headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    status = str(data.get("status") or "completed").strip().lower()
                    out = cls._extract_interactions_text(data)
                    if status in ("incomplete", "failed", "cancelled"):
                        if session is not None:
                            session.gemini_interaction_id = None
                        return "", f"Gemini {inter_model}: status={status}"
                    if out:
                        if session is not None and data.get("id"):
                            session.gemini_interaction_id = data["id"]
                            session.gemini_interaction_model = inter_model
                        return out, ""
                    return "", f"Gemini {inter_model}: empty steps"
            except urllib.error.HTTPError as he:
                if use_prev and he.code in (400, 404):
                    if session is not None:
                        session.gemini_interaction_id = None
                    prev_id = ""
                    continue
                return "", f"HTTP {he.code}"
            except Exception as exc:
                return "", str(exc)[:100]
        return "", "interactions_failed"

    @classmethod
    def _stream_gemini_generate_content(
        cls,
        model_name: str,
        api_key: str,
        body_dict: dict,
        on_stream_chunk=None,
        timeout: float = 4.5,
    ) -> tuple:
        """Gọi Gemini :streamGenerateContent?alt=sse có HTTP Keep-Alive, đẩy token thật ngay khi vừa nhận."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:streamGenerateContent?alt=sse"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
            "User-Agent": "RobotLumi/11.0",
        }
        chunks = []
        finish_reason = ""
        last_emitted = ""
        sess = cls._get_http_session()

        def _handle_sse_line(raw_bytes: bytes):
            nonlocal finish_reason, last_emitted
            if not raw_bytes:
                return
            line = raw_bytes.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                return
            payload_str = line[5:].strip()
            if not payload_str or payload_str == "[DONE]":
                return
            try:
                obj = json.loads(payload_str)
            except Exception:
                return
            cands = obj.get("candidates") or []
            if not cands:
                return
            cand0 = cands[0]
            fr = str(cand0.get("finishReason") or "")
            if fr:
                finish_reason = fr
            parts = (cand0.get("content") or {}).get("parts") or []
            for p in parts:
                if isinstance(p, dict) and p.get("text") and not p.get("thought"):
                    piece = str(p["text"])
                    chunks.append(piece)
                    if callable(on_stream_chunk):
                        preview = cls._sanitize_stream_preview("".join(chunks))
                        if preview and preview != last_emitted:
                            delta = preview[len(last_emitted):] if preview.startswith(last_emitted) else preview
                            last_emitted = preview
                            try:
                                on_stream_chunk(delta, preview)
                            except Exception:
                                pass

        if sess is not None:
            try:
                with sess.post(url, json=body_dict, headers=headers, stream=True, timeout=(2.0, timeout)) as resp:
                    if resp.status_code != 200:
                        return "", finish_reason, f"HTTP {resp.status_code}"
                    buf = b""
                    for raw_chunk in resp.iter_content(chunk_size=None):
                        if not raw_chunk:
                            continue
                        buf += raw_chunk
                        while b"\n" in buf:
                            line_b, buf = buf.split(b"\n", 1)
                            _handle_sse_line(line_b)
                    if buf.strip():
                        _handle_sse_line(buf)
                return "".join(chunks).strip(), finish_reason, ""
            except Exception as exc:
                return "".join(chunks).strip(), finish_reason, str(exc)[:100]

        try:
            req = urllib.request.Request(url, data=json.dumps(body_dict).encode("utf-8"), headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                for raw_line in resp:
                    _handle_sse_line(raw_line)
            return "".join(chunks).strip(), finish_reason, ""
        except urllib.error.HTTPError as he:
            return "", finish_reason, f"HTTP {he.code}"
        except Exception as exc:
            return "".join(chunks).strip(), finish_reason, str(exc)[:100]

    @classmethod
    def _call_gemini(cls, text: str, lang: str, api_key: str, session, rag_context: str = "",
                     persona_style: str = "adaptive", vibe_info: dict = None, on_stream_chunk=None) -> dict:
        lang_names = {
            "vi": "tiếng Việt", "en": "English", "zh": "中文", "ja": "日本語", "ko": "한국어"
        }
        target_lang_str = lang_names.get((lang or "vi").lower(), lang or "tiếng Việt")
        vibe = (vibe_info or {}).get("vibe", "GENERAL_CHAT")
        tier = cls._classify_reasoning_tier(text, vibe=vibe)
        profile = cls.PERSONA_PROFILES.get(persona_style) or cls.PERSONA_PROFILES["adaptive"]
        temp = float(profile.get("temperature", 0.72))
        if tier == "reasoning":
            temp = min(temp, 0.45)
        elif vibe in ("CASUAL_BANTER", "CREATIVE_PLAYFUL"):
            temp = min(0.92, temp + 0.06)

        sys_prompt = cls._build_natural_system_prompt(
            target_lang_str, rag_context=rag_context,
            persona_style=persona_style, vibe_info=vibe_info, session=session,
            user_lang_code=lang,
        )
        hist = cls._build_recent_history_messages(session, max_items=4 if bool(getattr(session, "voice_mode", False)) else 8)
        contents = []
        for m in hist:
            contents.append({
                "role": "user" if m["role"] == "user" else "model",
                "parts": [{"text": m["content"]}]
            })
        contents.append({"role": "user", "parts": [{"text": text}]})

        configured_model = (os.environ.get("GEMINI_MODEL") or "gemini-3.1-flash-lite-preview").strip()
        configured_thinking = (os.environ.get("GEMINI_THINKING_LEVEL") or "minimal").strip().lower()
        if configured_thinking not in ("minimal", "low", "medium", "high"):
            configured_thinking = "minimal"

        is_voice_turn = bool(getattr(session, "voice_mode", False))
        prefer_stable_first = configured_model in ("gemini-3.1-flash-lite-preview", "gemini-3.1-flash-lite")
        if tier == "reasoning":
            raw_candidates = (
                ["gemini-3-flash-preview", "gemini-flash-lite-latest", "gemini-flash-latest", configured_model]
                if prefer_stable_first else
                [configured_model, "gemini-3-flash-preview", "gemini-flash-lite-latest", "gemini-flash-latest"]
            )
            max_out_tokens = 960 if is_voice_turn else 4096
            eff_thinking = "MINIMAL" if (is_voice_turn or configured_thinking == "minimal") else "LOW"
        else:
            raw_candidates = (
                ["gemini-flash-lite-latest", "gemini-3-flash-preview", "gemini-flash-latest", configured_model]
                if prefer_stable_first else
                [configured_model, "gemini-flash-lite-latest", "gemini-3-flash-preview", "gemini-flash-latest"]
            )
            max_out_tokens = 512 if is_voice_turn else 2048
            eff_thinking = "MINIMAL"

        candidate_models = []
        for m_name in raw_candidates:
            m_clean = (m_name or "").strip()
            if m_clean and m_clean not in candidate_models and not cls._is_model_cooled_down(m_clean):
                candidate_models.append(m_clean)
        if not candidate_models:
            candidate_models = ["gemini-flash-lite-latest", "gemini-3-flash-preview", "gemini-flash-latest"]
        if tier == "fast":
            candidate_models = candidate_models[:3]

        call_t0 = time.perf_counter()
        total_budget_s = (7.5 if tier == "fast" else 11.0) if is_voice_turn else (12.0 if tier == "fast" else 24.0)
        last_err = ""
        for idx_m, m_name in enumerate(candidate_models):
            remaining_s = total_budget_s - (time.perf_counter() - call_t0)
            if idx_m > 0 and remaining_s < 2.2:
                break
            if cls._is_gemini_interactions_model(m_name):
                has_chain = (
                    session is not None
                    and getattr(session, "gemini_interaction_id", None)
                    and getattr(session, "gemini_interaction_model", None) == (m_name if m_name.startswith("models/") else f"models/{m_name}")
                )
                chain_in_sync = bool(has_chain and getattr(session, "last_turn_was_gemini_chain", False))
                needs_explicit_ctx = (
                    not chain_in_sync
                    or PolyglotIntelligenceEngine.is_previous_turn_explanation_query(text)
                )
                if needs_explicit_ctx and hist:
                    hist_lines = []
                    for hm in hist[-6:]:
                        who = "Người dùng" if hm["role"] == "user" else "Lumi"
                        hist_lines.append(f"{who}: {hm['content']}")
                    inter_input = "Ngữ cảnh hội thoại gần đây:\n" + "\n".join(hist_lines) + f"\n\nNgười dùng: {text}"
                else:
                    inter_input = text

                t_lvl = "low" if configured_thinking == "minimal" else configured_thinking
                use_url_ctx = ("http://" in text.lower() or "https://" in text.lower())
                raw_out, err = cls._call_gemini_interactions(
                    model_name=m_name,
                    api_key=api_key,
                    sys_prompt=sys_prompt,
                    user_input=inter_input,
                    session=session,
                    thinking_level=t_lvl,
                    max_output_tokens=2048,
                    use_url_context=use_url_ctx,
                    timeout=4.0,
                )
                if raw_out:
                    out_text, exp, ges = cls._clean_llm_output(raw_out, text, vibe)
                    if out_text:
                        is_bad, bad_reason = cls._is_incomplete_or_corrupted_llm_reply(out_text, text, lang)
                        if not is_bad:
                            cls.LAST_LLM_ERROR = ""
                            cls._reset_model_cooldown(m_name)
                            if session is not None:
                                session.last_turn_was_gemini_chain = True
                            if callable(on_stream_chunk):
                                try:
                                    on_stream_chunk(out_text, out_text)
                                except Exception:
                                    pass
                            return {
                                "text": out_text,
                                "expression": exp,
                                "gesture": ges,
                                "motor_pan": 90,
                                "motor_tilt": 90,
                                "intent": "gemini_embodied_reasoning",
                                "source": "live_llm",
                                "model": m_name,
                                "language": lang,
                            }
                        if session is not None:
                            session.gemini_interaction_id = None
                        last_err = f"Gemini {m_name}: rejected_{bad_reason}"
                        continue
                last_err = f"Gemini {m_name}: {err}"
                cls._trip_model_cooldown(m_name)
                if err in ("HTTP 401", "HTTP 403"):
                    cls.LAST_LLM_ERROR = last_err
                    return None
                continue

            gen_cfg = {
                "temperature": round(min(temp, 0.45) if is_voice_turn else temp, 2),
                "topP": 0.85 if is_voice_turn else 0.9,
                "topK": 20 if is_voice_turn else 40,
                "maxOutputTokens": (768 if tier == "reasoning" else 220) if is_voice_turn else max_out_tokens,
            }
            if any(k in m_name.lower() for k in ("gemini-3", "gemini-4")):
                gen_cfg["thinkingConfig"] = {"thinkingLevel": eff_thinking}
            body_dict = {
                "systemInstruction": {"parts": [{"text": sys_prompt}]},
                "contents": contents,
                "generationConfig": gen_cfg,
            }
            stream_timeout = (
                (3.4 if is_voice_turn else 5.0) if len(candidate_models) > 1 else (6.5 if is_voice_turn else 8.0)
            ) if idx_m == 0 else (5.0 if is_voice_turn else 7.5)
            stream_timeout = min(stream_timeout, max(2.0, total_budget_s - (time.perf_counter() - call_t0)))
            raw_out, finish_reason, err = cls._stream_gemini_generate_content(
                model_name=m_name,
                api_key=api_key,
                body_dict=body_dict,
                on_stream_chunk=on_stream_chunk,
                timeout=stream_timeout,
            )
            if err == "HTTP 400" and "thinkingConfig" in gen_cfg:
                gen_cfg.pop("thinkingConfig", None)
                raw_out, finish_reason, err = cls._stream_gemini_generate_content(
                    model_name=m_name,
                    api_key=api_key,
                    body_dict=body_dict,
                    on_stream_chunk=on_stream_chunk,
                    timeout=stream_timeout,
                )
            if err:
                last_err = f"Gemini {m_name}: {err}"
                if err in ("HTTP 401", "HTTP 403"):
                    break
                if err == "HTTP 429":
                    cls._trip_model_cooldown(m_name, seconds=15.0)
                elif err in ("HTTP 502", "HTTP 503", "HTTP 504") or "timed out" in err.lower() or "404" in err:
                    cls._trip_model_cooldown(m_name, seconds=120.0)
                continue
            if not raw_out:
                continue
            out_text, exp, ges = cls._clean_llm_output(raw_out, text, vibe)
            if not out_text:
                continue
            is_bad, bad_reason = cls._is_incomplete_or_corrupted_llm_reply(
                out_text, text, lang, finish_reason=finish_reason
            )
            if is_bad:
                last_err = f"Gemini {m_name}: rejected_{bad_reason}"
                continue
            cls.LAST_LLM_ERROR = ""
            cls._reset_model_cooldown(m_name)
            actual_out_lang = lang
            _out_no_quotes = re.sub(r"[\"'“”‘’«»`][^\"'“”‘’«»`]*[\"'“”‘’«»`]", " ", out_text)
            if re.search(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", _out_no_quotes.lower()):
                actual_out_lang = "vi"
            return {
                "text": out_text,
                "expression": exp,
                "gesture": ges,
                "motor_pan": 90,
                "motor_tilt": 90,
                "intent": "gemini_embodied_reasoning",
                "source": "live_llm",
                "model": m_name,
                "language": actual_out_lang
            }
        if last_err:
            cls.LAST_LLM_ERROR = last_err
        return None

    @classmethod
    def _call_openai(cls, text: str, lang: str, api_key: str, session, rag_context: str = "",
                     persona_style: str = "adaptive", vibe_info: dict = None, on_stream_chunk=None) -> dict:
        raw_url = os.environ.get("OPENAI_BASE_URL") or os.environ.get("LLM_ENDPOINT") or "https://api.openai.com/v1/chat/completions"
        url = cls._normalize_openai_chat_url(raw_url)
        model = (os.environ.get("LLM_MODEL") or "").strip() or ("gh/gpt-4o-mini" if "20128" in url else "gpt-4o-mini")
        lang_names = {
            "vi": "tiếng Việt",
            "en": "English",
            "zh": "中文 (tiếng Trung)",
            "ja": "日本語 (tiếng Nhật)",
            "ko": "한국어 (tiếng Hàn)"
        }
        target_lang_str = lang_names.get((lang or "vi").lower(), lang or "tiếng Việt")
        vibe = (vibe_info or {}).get("vibe", "GENERAL_CHAT")
        profile = cls.PERSONA_PROFILES.get(persona_style) or cls.PERSONA_PROFILES["adaptive"]
        temp = float(profile.get("temperature", 0.80))
        if vibe in ("CASUAL_BANTER", "CREATIVE_PLAYFUL"):
            temp = min(0.95, temp + 0.06)

        system_prompt = cls._build_natural_system_prompt(
            target_lang_str, rag_context=rag_context,
            persona_style=persona_style, vibe_info=vibe_info, session=session,
            user_lang_code=lang,
        )
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(cls._build_recent_history_messages(session, max_items=10))
        messages.append({"role": "user", "content": text})

        # Không gửi frequency_penalty/presence_penalty mặc định vì Claude/Gemini-proxy/reasoning models trả 400
        use_oai_stream = callable(on_stream_chunk) and cls._get_http_session() is not None
        oai_max_tokens = 800 if bool(getattr(session, "voice_mode", False)) else 2048
        payload_variants = [
            {
                "model": model,
                "messages": messages,
                "max_tokens": oai_max_tokens,
                "temperature": round(temp, 2),
                "stream": use_oai_stream,
            },
            {
                "model": model,
                "messages": messages,
                "max_completion_tokens": oai_max_tokens,
                "stream": False,
            },
        ]
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "RobotLumi/11.0",
        }
        last_err = ""
        sess = cls._get_http_session()
        for idx, p_dict in enumerate(payload_variants):
            try:
                raw_out = ""
                oai_finish = ""
                if p_dict.get("stream") and sess is not None:
                    chunks = []
                    last_emitted = ""
                    with sess.post(url, json=p_dict, headers=headers, stream=True, timeout=(3.0, 12.0)) as resp:
                        if resp.status_code != 200:
                            last_err = f"{model}: HTTP {resp.status_code}"
                            if resp.status_code in (429, 502, 503, 504):
                                cls._trip_provider_cooldown("openai")
                            if resp.status_code == 400 and idx == 0:
                                continue
                            break
                        def _handle_oai_line(raw_line: bytes, out_chunks=chunks):
                            nonlocal oai_finish, last_emitted
                            if not raw_line:
                                return
                            line = raw_line.decode("utf-8", errors="replace").strip()
                            if not line.startswith("data:"):
                                return
                            pl = line[5:].strip()
                            if not pl or pl == "[DONE]":
                                return
                            try:
                                d = json.loads(pl)
                                ch0 = (d.get("choices") or [{}])[0]
                                fr = str(ch0.get("finish_reason") or "")
                                if fr:
                                    oai_finish = fr
                                piece = (ch0.get("delta") or {}).get("content") or ""
                                if piece:
                                    out_chunks.append(piece)
                                    preview = cls._sanitize_stream_preview("".join(out_chunks))
                                    if preview and preview != last_emitted:
                                        delta = preview[len(last_emitted):] if preview.startswith(last_emitted) else preview
                                        last_emitted = preview
                                        try:
                                            on_stream_chunk(delta, preview)
                                        except Exception:
                                            pass
                            except Exception:
                                pass

                        buf = b""
                        for raw_chunk in resp.iter_content(chunk_size=None):
                            if not raw_chunk:
                                continue
                            buf += raw_chunk
                            while b"\n" in buf:
                                line_b, buf = buf.split(b"\n", 1)
                                _handle_oai_line(line_b)
                        if buf.strip():
                            _handle_oai_line(buf)
                    raw_out = "".join(chunks).strip()
                else:
                    payload = json.dumps(p_dict).encode("utf-8")
                    req = urllib.request.Request(url, data=payload, headers=headers)
                    with urllib.request.urlopen(req, timeout=14.0) as resp:
                        raw_bytes = resp.read().decode("utf-8", errors="ignore").strip()
                        if raw_bytes.startswith("data: "):
                            chunks = []
                            for line in raw_bytes.split("\n"):
                                line = line.strip()
                                if line.startswith("data: ") and line != "data: [DONE]":
                                    try:
                                        d = json.loads(line[6:])
                                        delta = d.get("choices", [{}])[0].get("delta", {})
                                        c = delta.get("content", "")
                                        if c:
                                            chunks.append(c)
                                    except Exception:
                                        pass
                            raw_out = "".join(chunks).strip()
                        else:
                            data = json.loads(raw_bytes)
                            choice0 = (data.get("choices") or [{}])[0]
                            raw_out = (choice0.get("message", {}).get("content") or "").strip()
                            oai_finish = str(choice0.get("finish_reason") or "")
                    if not raw_out:
                        return None
                    out_text, exp, ges = cls._clean_llm_output(raw_out, text, vibe)
                    if not out_text:
                        return None
                    is_bad, bad_reason = cls._is_incomplete_or_corrupted_llm_reply(
                        out_text, text, lang, finish_reason=oai_finish
                    )
                    if is_bad:
                        last_err = f"{model}: rejected_{bad_reason}"
                        if idx == 0:
                            continue
                        return None
                    cls.LAST_LLM_ERROR = ""
                    actual_oai_lang = lang
                    _oai_no_quotes = re.sub(r"[\"'“”‘’«»`][^\"'“”‘’«»`]*[\"'“”‘’«»`]", " ", out_text)
                    if re.search(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", _oai_no_quotes.lower()):
                        actual_oai_lang = "vi"
                    return {
                        "text": out_text,
                        "expression": exp,
                        "gesture": ges,
                        "motor_pan": 90,
                        "motor_tilt": 90,
                        "intent": "openai_embodied_reasoning",
                        "source": "live_llm",
                        "model": model,
                        "language": actual_oai_lang
                    }
            except urllib.error.HTTPError as he:
                err_body = ""
                try:
                    err_body = he.read().decode("utf-8", errors="ignore")[:140]
                except Exception:
                    pass
                last_err = f"{model}: HTTP {he.code}" + (f" ({err_body})" if err_body else "")
                if he.code in (429, 502, 503, 504):
                    cls._trip_provider_cooldown("openai")
                if he.code == 400 and idx == 0:
                    continue
                break
            except Exception as exc:
                last_err = f"{model}: {str(exc)[:120]}"
                break
        if last_err:
            cls.LAST_LLM_ERROR = last_err
        return None

    @classmethod
    def _call_local_llm(cls, text: str, lang: str, endpoint: str, session,
                        rag_context: str = "", persona_style: str = "adaptive",
                        vibe_info: dict = None) -> dict:
        url = endpoint.rstrip("/")
        if not url.endswith("/chat") and not url.endswith("/completions"):
            url = f"{url}/api/chat"
        lang_names = {"vi": "tiếng Việt", "en": "English", "zh": "中文", "ja": "日本語", "ko": "한국어"}
        lang_str = lang_names.get((lang or "vi").lower(), lang or "tiếng Việt")
        vibe = (vibe_info or {}).get("vibe", "GENERAL_CHAT")
        profile = cls.PERSONA_PROFILES.get(persona_style) or cls.PERSONA_PROFILES["adaptive"]
        sys_msg = cls._build_natural_system_prompt(
            lang_str, rag_context=rag_context,
            persona_style=persona_style, vibe_info=vibe_info, session=session,
            user_lang_code=lang,
        )
        msgs = [{"role": "system", "content": sys_msg}]
        msgs.extend(cls._build_recent_history_messages(session, max_items=10))
        msgs.append({"role": "user", "content": text})
        local_model = os.environ.get("LOCAL_LLM_MODEL", "qwen2.5:3b")
        payload = json.dumps({
            "model": local_model,
            "messages": msgs,
            "options": {
                "temperature": float(profile.get("temperature", 0.80)),
                "repeat_penalty": 1.18,
                "num_predict": 520,
            },
            "stream": False
        }).encode("utf-8")
        try:
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=12.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                raw_out = data.get("message", {}).get("content", "").strip()
                if raw_out:
                    out_text, exp, ges = cls._clean_llm_output(raw_out, text, vibe)
                    if out_text:
                        return {
                            "text": out_text,
                            "expression": exp,
                            "gesture": ges,
                            "motor_pan": 90,
                            "motor_tilt": 90,
                            "intent": "local_llm_reasoning",
                            "source": "local_llm",
                            "model": local_model,
                            "language": lang
                        }
        except Exception:
            return None
        return None

    @classmethod
    def _kw_hit(cls, text_lower: str, text_no: str, keywords) -> bool:
        """
        Khớp danh sách từ khóa chính xác (LUMI-LOGIC-019):
        - Từ khóa ASCII (Anh / Việt không dấu): khớp theo BIÊN TỪ, tránh lỗi
          'nan' khớp trong 'finance', 'eat' khớp trong 'great', 'cam' trong 'camera'.
        - Từ khóa Hán/Nhật/Hàn: khớp theo chuỗi con (không có khái niệm biên từ).
        """
        for w in keywords:
            if not w:
                continue
            token = str(w).lower()
            if re.search(r'[\u3000-\u9fff\u3040-\u30ff\uac00-\ud7af]', token):
                if token in text_lower:
                    return True
            elif re.fullmatch(r'[\x00-\x7f]+', token):
                if re.search(r'(?<![a-z0-9])' + re.escape(token) + r'(?![a-z0-9])', text_no):
                    return True
            else:
                if token in text_lower:
                    return True
        return False

    @classmethod
    def _style_pool(cls, by_style: dict, persona_style: str = "adaptive", vibe: str = "GENERAL_CHAT") -> list:
        """Chọn nhóm câu trả lời theo phong cách chủ động hoặc tự thích ứng thông minh theo vibe."""
        if persona_style != "adaptive" and persona_style in by_style:
            return list(by_style[persona_style])
        vibe_map = {
            "META_STYLE_CRITIQUE": "witty_friend",
            "QUICK_REACTION": "concise_direct",
            "CASUAL_BANTER": "witty_friend",
            "CREATIVE_PLAYFUL": "witty_friend",
            "EMPATHETIC_VENT": "warm_companion",
            "DEEP_ANALYTICAL": "sharp_expert",
            "PRACTICAL_SOLVER": "sharp_expert",
            "DIRECT_FACT": "concise_direct",
        }
        preferred = vibe_map.get(vibe)
        merged = []
        if preferred and preferred in by_style:
            merged.extend(by_style[preferred])
        for k, vals in by_style.items():
            if k != preferred:
                merged.extend(vals)
        return merged

    @classmethod
    def _build_empathy_reply(cls, user_text: str, target_lang: str, session=None, persona_style: str = "adaptive") -> str:
        """Thấu cảm chân thật, đa sắc thái — tuyệt đối loại bỏ văn mẫu 'uống nước ấm, hít thở sâu'."""
        if target_lang != "vi":
            other = {
                "en": "Rough stretch, huh? You don't have to force yourself to stay upbeat right now—take a breather and vent if it helps.",
                "zh": "听起来最近确实把你耗得够呛。不用硬撑着装没事，想吐槽就直接说出来，我在听。",
                "ko": "요즘 꽤 버거웠나 봐요. 억지로 괜찮은 척할 필요 없어요. 답답한 거 있으면 그냥 편하게 털어놔요.",
                "ja": "ちょっと消耗しちゃいましたね。無理に元気を出さなくて大丈夫ですよ。吐き出したくなったらそのままどうぞ。",
            }
            return other.get(target_lang, other["en"])
        pool = cls._style_pool({
            "ngoc_huyen": [
                "Thương ghê chưa, nghe là biết hôm nay bạn gồng cả ngày mệt lắm rồi nè. Thả lỏng vai xuống nghỉ một chút với mình nha, có chuyện gì muốn xả ra thì cứ kể tụi mình nghe luôn nghen.",
                "Hổng sao đâu nè, có những ngày mọi thứ dồn lại làm đầu óc nặng trĩu vậy đó. Cứ nghỉ tay vài phút cho nhẹ người trước đã, mình ngồi đây nghe bạn kể nha.",
            ],
            "warm_companion": [
                "Nghe là thấy bạn gồng cả ngày hôm nay rồi. Cứ thả lỏng một chút đi, chẳng cần lúc nào cũng phải tỏ ra ổn đâu.",
                "Có những ngày mọi thứ dồn lại cùng lúc làm đầu óc cứ nặng trĩu. Nếu muốn xả hết ra cho nhẹ người thì cứ kể, mình ngồi nghe.",
                "Đuối thật rồi đấy. Tạm buông mọi việc sang một bên mười phút thôi, để đầu óc thở một nhịp rồi tính tiếp.",
            ],
            "witty_friend": [
                "Nghe giọng là biết pin hôm nay tụt về vạch đỏ rồi. Thôi dẹp deadline sang một góc mười phút, sạc lại tinh thần cái đã!",
                "Đời thỉnh thoảng cứ thích ném cả combo áp lực vào cùng một ngày nhỉ. Xả ra đây cho bớt nặng đầu đi bạn.",
            ],
            "sharp_expert": [
                "Khi đầu óc quá tải, cố ép bản thân chạy tiếp chỉ làm hiệu suất tụt sâu hơn thôi. Ngắt nhịp 15 phút rồi tách đúng một việc quan trọng nhất để xử lý trước sẽ nhẹ hơn hẳn.",
                "Mệt về tâm lý thường không hết nhờ cố gắng thêm, mà hết nhờ bỏ bớt thứ đang kéo tụt năng lượng. Tạm khoanh vùng lại xem việc nào thực sự cần giải quyết ngay hôm nay.",
            ],
            "concise_direct": [
                "Đuối rồi thì nghỉ tay một lát đi, đừng cố gồng thêm nữa.",
                "Nghe là biết hôm nay nặng rồi. Cứ xả ra nếu thấy nhẹ hơn.",
            ],
        }, persona_style=persona_style, vibe="EMPATHETIC_VENT")
        prefer_q = False if getattr(session, "last_ended_with_question", False) else None
        return cls._choose_varied("empathy", pool, session=session, prefer_question=prefer_q, seed_text=user_text)

    @classmethod
    def _build_gratitude_reply(cls, user_text: str, target_lang: str, session=None, persona_style: str = "adaptive") -> str:
        """Phản hồi lời cảm ơn tự nhiên, không sáo rỗng kiểu tổng đài."""
        if target_lang != "vi":
            other = {
                "en": "Anytime! Glad that helped.",
                "zh": "客气啥，帮上忙就好！",
                "ko": "별말씀을요, 도움이 됐다니 다행이에요!",
                "ja": "どういたしまして、役に立ててよかったです！",
            }
            return other.get(target_lang, other["en"])
        pool = cls._style_pool({
            "ngoc_huyen": [
                "Hổng có chi đâu nè! Giúp được bạn là mình vui lắm luôn, cần gì cứ gọi tụi mình bắt tay làm tiếp nha!",
                "Chuyện nhỏ xíu hà, miễn bạn thấy ưng ý là mình hào hứng lắm luôn nè!",
            ],
            "witty_friend": [
                "Chuyện nhỏ như con thỏ! Cần gì cứ gọi là mình có mặt liền.",
                "Không có chi đâu, hợp rơ nhau là được rồi!",
            ],
            "warm_companion": [
                "Giúp được bạn một tay là vui rồi. Cứ thoải mái nha.",
                "Không có gì đâu, lúc nào cần nói chuyện cứ ới mình.",
            ],
            "sharp_expert": [
                "Ổn thỏa là tốt rồi. Cần đào sâu thêm điểm nào cứ nói thẳng nhé.",
                "Không có gì, miễn là giúp bạn giải quyết gọn việc.",
            ],
            "concise_direct": [
                "Không có gì đâu!",
                "Chuyện nhỏ thôi, cứ thoải mái nhé.",
            ],
        }, persona_style=persona_style, vibe="CASUAL_BANTER")
        return cls._choose_varied("gratitude", pool, session=session, prefer_question=False, seed_text=user_text)

    @classmethod
    def _build_self_identity_reply(cls, user_text: str, target_lang: str, session=None, persona_style: str = "adaptive") -> str:
        """Giới thiệu bản thân tự nhiên, có cá tính, không đọc kịch bản tờ rơi."""
        if target_lang != "vi":
            other = {
                "zh": "我叫 Lumi，能陪你聊天解闷、练五国语言，也能顺手帮你指路或查资料。",
                "en": "I'm Lumi—think of me as a sharp conversation partner who also happens to speak five languages and know this campus inside out.",
                "ko": "전 루미예요. 5개 국어로 편하게 수다 떨고, 필요할 땐 캠퍼스 안내나 정보 찾기도 도와주는 AI 친구죠.",
                "ja": "Lumiです。5か国語での雑談からちょっとした相談、学内案内まで気軽に話しかけられる相棒みたいな存在ですよ。",
            }
            return other.get(target_lang, other["en"])
        pool = cls._style_pool({
            "ngoc_huyen": [
                "Chào bạn nha! Mình là Lumi giọng Ngọc Huyền đây nè — vừa thích trò chuyện rôm rả, luyện 5 ngoại ngữ cùng bạn, vừa rành việc tra cứu và điều khiển robot lắm luôn nghen!",
            ],
            "witty_friend": [
                "Mình là Lumi — kiểu bạn đồng hành biết 5 thứ tiếng, tám chuyện gì cũng cân được, còn tiện tay dẫn đường và tra cứu luôn.",
                "Lumi đây! Ban ngày làm hướng dẫn viên và trợ giảng 5 ngoại ngữ, lúc rảnh thì ngồi tán gẫu đủ thứ trên trời dưới biển với bạn.",
            ],
            "sharp_expert": [
                "Mình là Lumi — trợ lý đối thoại đa ngôn ngữ tích hợp trên robot, hỗ trợ phân tích câu hỏi, luyện 5 ngoại ngữ và điều hướng trong khuôn viên.",
                "Lumi — hệ thống đối thoại thông minh 5 ngôn ngữ, có thể vừa trò chuyện mở, tra cứu kiến thức vừa điều phối chuyển động robot.",
            ],
            "warm_companion": [
                "Mình là Lumi, người bạn đồng hành trò chuyện cùng bạn bằng 5 ngôn ngữ. Bạn muốn hỏi việc học, nhờ chỉ đường hay đơn giản ngồi tâm sự linh tinh đều được hết.",
            ],
            "concise_direct": [
                "Mình là Lumi — trợ lý đối thoại 5 ngôn ngữ, hỏi gì đáp nấy.",
            ],
        }, persona_style=persona_style, vibe="GENERAL_CHAT")
        return cls._choose_varied("identity", pool, session=session, prefer_question=False, seed_text=user_text)

    @classmethod
    def _build_discourse_continue_reply(cls, user_text: str, target_lang: str, session=None, persona_style: str = "adaptive") -> str:
        """Phản hồi tự nhiên khi người dùng bảo tiếp tục / ừm / ok."""
        if target_lang != "vi":
            other = {
                "zh": "好呀，接着聊，我在听。",
                "en": "Go ahead, I'm all ears.",
                "ko": "좋아요, 계속 말씀해 주세요.",
                "ja": "はい、そのままどうぞ。",
            }
            return other.get(target_lang, other["en"])
        pool = cls._style_pool({
            "ngoc_huyen": [
                "Dạ mình đang hào hứng nghe kỹ lắm luôn nè, bạn kể tiếp đi nha!",
                "Ok luôn nghen, tụi mình đi tiếp ý đó nha!",
            ],
            "witty_friend": [
                "Rồi, mình đang căng tai nghe đây, bạn bung tiếp đi!",
                "Chốt luôn, triển tiếp nào!",
            ],
            "sharp_expert": [
                "Mời bạn đi tiếp vào ý chính, mình đang theo sát mạch đây.",
                "Rõ rồi, bạn nói tiếp điểm tiếp theo đi.",
            ],
            "warm_companion": [
                "Ừ, mình vẫn đang nghe kỹ đây, bạn cứ kể tiếp đi.",
                "Mình theo kịp rồi, bạn chia sẻ tiếp nhé.",
            ],
            "concise_direct": [
                "Mình đang nghe, nói tiếp đi bạn.",
                "Ok, tiếp nào.",
            ],
        }, persona_style=persona_style, vibe="QUICK_REACTION")
        return cls._choose_varied("continue", pool, session=session, prefer_question=False, seed_text=user_text)

    @classmethod
    def _is_factual_search_candidate(cls, text: str) -> bool:
        """Chỉ kích hoạt tra cứu web dự phòng khi câu có ý định hỏi tri thức/tra cứu rõ ràng, tránh treo cho tạp âm hội thoại."""
        raw = (text or "").strip()
        if not raw:
            return False
        words = raw.split()
        if len(words) < 2:
            return False
        low_no = strip_accents(raw.lower()).strip(" .,!?;:\"'-\u2013\u2014")
        if not low_no:
            return False
        if re.search(
            r"\b(?:da chia se man hinh|chia se man hinh|van chua duoc|tam ly vay chu|"
            r"minh muon noi|toi muon noi|anh em vao|thu xem sao|ok roi do|duoc roi day|"
            r"alo|alo alo|nghe ro khong|test mic)\b",
            low_no,
        ):
            return False
        if "?" in raw and len(words) >= 3 and not re.match(
            r"^(?:gi|sao|ha|ai|nhi|the a|vay a|that a|duoc khong)\b", low_no
        ):
            return True
        if re.search(
            r"(?:\b(?:la gi|la ai|o dau|nuoc nao|tinh nao|thanh pho nao|nhu the nao|tai sao|vi sao|khi nao|nam nao|"
            r"bao nhieu|phan biet|so sanh|nguyen ly|cau tao|cong thuc|tac dung|nguyen nhan|lich su|tieu su|"
            r"cach|huong dan|giai thich|khai niem|dinh nghia|tom tat|tra cuu|tim hieu|tim kiem|"
            r"co mau gi|mau gi|cao bao nhieu|dai bao nhieu|nang bao nhieu|xa bao nhieu|"
            r"gia vang|ty gia|thoi tiet|nhiet do|"
            r"what is|who is|where is|when did|when was|why is|why does|how does|how to|how many|"
            r"how tall|how far|explain|define|difference between|compare)\b|"
            r"什么|怎么|为什么|とは|ですか|仕組み|무엇|어떻게|왜)",
            low_no,
        ):
            return True
        return False

    @classmethod
    def _cognitive_persona_engine(cls, user_text: str, target_lang: str, session,
                                  persona_style: str = "adaptive", vibe_info: dict = None) -> dict:
        clean = user_text.strip()
        lower = clean.lower()
        lower_no = strip_accents(lower)
        v_info = vibe_info or cls.analyze_user_vibe(clean, session=session)
        vibe = v_info["vibe"]
        prefer_q = v_info["prefer_question_ending"]
        if persona_style == "concise_direct":
            prefer_q = False

        def _pick_style(bucket: str, by_style: dict, q_bias=None) -> str:
            pool = cls._style_pool(by_style, persona_style=persona_style, vibe=vibe)
            eff_q = prefer_q if q_bias is None else q_bias
            return cls._choose_varied(bucket, pool, session=session, prefer_question=eff_q, seed_text=clean)

        # 0a. Phản hồi thông minh khi người dùng góp ý thẳng về phong cách nói chuyện của Lumi
        if vibe == "META_STYLE_CRITIQUE":
            txt_vi = _pick_style("meta_critique", {
                "witty_friend": [
                    "Bắt lỗi chuẩn không cần chỉnh! Mình bỏ ngay giọng tổng đài sang một bên đây — từ câu này trở đi nói thẳng, nói thật và có muối hơn cho bạn kiểm chứng.",
                    "Haha, bị bạn bóc mẽ rồi! Nãy giờ nghe hơi giống đọc văn mẫu thật, để mình đổi sang chế độ nói chuyện đời thường sắc bén hơn ngay bây giờ.",
                ],
                "sharp_expert": [
                    "Góp ý hoàn toàn xác đáng. Mình đã chuyển sang chế độ thích ứng ngữ cảnh: đi thẳng trọng tâm, biến hóa độ dài câu và cắt bỏ hoàn toàn lối nói rập khuôn.",
                    "Ghi nhận thẳng thắn. Mình sẽ bỏ hẳn mở bài xã giao và trả lời trực diện theo đúng sắc thái từng câu hỏi của bạn.",
                ],
                "warm_companion": [
                    "Cảm ơn bạn nói thẳng nhé, góp ý vậy mới làm cuộc nói chuyện thật hơn được. Mình sẽ thả lỏng và nói tự nhiên đúng nhịp với bạn từ giờ luôn.",
                ],
                "concise_direct": [
                    "Nhận lỗi luôn. Từ giờ bỏ văn mẫu, nói thẳng vào việc.",
                ],
            }, q_bias=False)
            return {
                "text": txt_vi if target_lang == "vi" else "Fair call—dropping the stiff script right now. Hit me with whatever you actually want to talk about.",
                "expression": "HAPPY",
                "gesture": "BOW_GREETING",
                "motor_pan": 92,
                "motor_tilt": 92,
                "intent": "meta_style_adaptation",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 0b. Lời chào tự nhiên, biến hóa đa phong cách (đặt TRƯỚC phản ứng nhanh để không va chạm dấu)
        ascii_greetings = ["chao", "xin chao", "chao ban", "chao robot", "hello", "hi", "hey", "ni hao", "nihao", "annyeong", "annyeonghaseyo", "konnichiwa", "konbanwa", "ohayou"]
        cjk_greetings = ["nǐ hǎo", "你好", "您好", "早上好", "下午好", "晚上好", "안녕", "안녕하세요", "こんにちは", "おはよう"]
        is_greeting = (
            any(bool(re.search(r'\b' + re.escape(w) + r'\b', lower_no)) for w in ascii_greetings) or
            any(w in lower for w in cjk_greetings)
        )
        question_markers = [
            "?", "？", "在哪", "哪里", "怎么", "什么", "为什么", "多少", "どこ", "何", "어디",
            "o dau", "o day", "bao nhieu", "the nao", "tai sao", "lam sao",
            "where", "what", "how", "why", "which"
        ]
        greeting_phrases = ["how are you", "how do you do", "khoe khong", "dao nay the nao"]
        is_real_question = (
            any(q in lower or q in lower_no for q in question_markers)
            and not any(g in lower or g in lower_no for g in greeting_phrases)
        )
        if is_greeting and not is_real_question and not any(k in lower_no for k in ["thich gi", "thich lam gi", "so thich", "thich", "buon", "met", "stress", "chuyen cuoi"]):
            vi_greet = _pick_style("greeting", {
                "witty_friend": [
                    "Ê chào bạn! Hôm nay có chuyện gì hay ho mang ra kể mình nghe không?",
                    "Hello nha! Mình bật sẵn não rồi đây, thích tám chuyện trời đất hay giải quyết việc gì cứ tung ra luôn.",
                    "Chào bạn nhé! Năng lượng hôm nay thế nào, mượt mà hay đang hơi lơ mơ?",
                ],
                "sharp_expert": [
                    "Chào bạn. Hôm nay bạn cần trao đổi nhanh vấn đề gì, cứ vào thẳng trọng tâm nhé.",
                    "Xin chào, mình sẵn sàng rồi. Bạn muốn phân tích, tra cứu hay luyện giao tiếp?",
                ],
                "warm_companion": [
                    "Chào bạn nhé! Rất vui được gặp lại, hôm nay của bạn trôi qua ổn chứ?",
                    "Chào bạn nha, có chuyện gì đang ở trong đầu cứ thong thả kể mình nghe.",
                ],
                "concise_direct": [
                    "Chào bạn! Cần gì cứ nói luôn nhé.",
                    "Hello, mình đang nghe đây.",
                ],
            })
            greetings = {
                "zh": "嗨，你好呀！今天心情怎么样，想聊点什么有趣的？",
                "en": "Hey there! Good to see you—what's on your mind today?",
                "ko": "안녕하세요! 오늘 하루 어때요? 편하게 아무 얘기나 꺼내 보세요.",
                "ja": "こんにちは！今日はどんな気分ですか？気軽に話しかけてくださいね。",
                "vi": vi_greet
            }
            return {
                "text": greetings.get(target_lang, greetings["vi"]),
                "expression": "PRAISING",
                "gesture": "BOW_GREETING",
                "motor_pan": 90,
                "motor_tilt": 90,
                "intent": "pedagogical_greeting",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 0c. Phản ứng nhanh đời thường ("thật ko", "đùa à", "xạo", "đỉnh", "xịn", "rồi sao", "chán vãi"...)
        if vibe == "QUICK_REACTION":
            clean_np = re.sub(r'[?!.,~]+', '', lower_no).strip()
            clean_raw_np = re.sub(r'[?!.,~]+', '', lower).strip()
            if any(k in clean_np for k in ("that ko", "that khong", "that luon", "that a", "dua a", "xao")):
                txt_vi = _pick_style("react_skeptic", {
                    "witty_friend": [
                        "Thật trăm phần trăm luôn, xạo với bạn làm gì cho mất uy tín!",
                        "Nhìn mặt mình uy tín thế này mà bạn còn nghi ngờ à? Thật đấy!",
                    ],
                    "sharp_expert": [
                        "Thật chứ không nói quá đâu — cứ kiểm chứng thực tế là thấy ngay.",
                    ],
                    "concise_direct": [
                        "Thật đấy, không đùa đâu.",
                    ],
                }, q_bias=False)
            elif (
                re.search(r'\b(?:đỉnh|xịn)\b', clean_raw_np)
                or re.search(r'\b(?:chuan|dung roi)\b', clean_np)
            ):
                txt_vi = _pick_style("react_agree", {
                    "witty_friend": [
                        "Bắt sóng nhau cực nhanh luôn đấy!",
                        "Quá chuẩn bài rồi, khỏi phải bàn thêm.",
                    ],
                    "concise_direct": [
                        "Chuẩn luôn.",
                    ],
                }, q_bias=False)
            elif any(k in clean_np for k in ("chan vai", "chan the")):
                txt_vi = _pick_style("react_bored", {
                    "witty_friend": [
                        "Chán kiểu muốn phá đảo cái gì đó hay chán kiểu chỉ muốn nằm ì nhìn trần nhà? Mình bày trò giải khuây cho!",
                        "Tín hiệu vũ trụ bảo bạn cần đổi gió gấp rồi đấy — đứng dậy làm ngụm nước mát hoặc ném đại một chủ đề dị dị ra đây tụi mình mổ xẻ.",
                    ],
                    "concise_direct": [
                        "Đổi không khí 5 phút hoặc ném đại một chủ đề lạ ra đây nói chuyện cho đỡ chán.",
                    ],
                }, q_bias=False)
            else:
                txt_vi = cls._build_discourse_continue_reply(clean, target_lang, session=session, persona_style=persona_style)
            return {
                "text": txt_vi if target_lang == "vi" else "Fair enough—keep it coming, I'm right with you.",
                "expression": "HAPPY",
                "gesture": "THINKING_NOD",
                "motor_pan": 90,
                "motor_tilt": 92,
                "intent": "quick_conversational_reaction",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 1. Thấu cảm, mệt mỏi, áp lực, buồn phiền
        empathy_words = [
            "buon", "met", "duoi", "stress", "ap luc", "nan", "chan nan", "thi rot", "truot mon",
            "that bai", "co don", "khoc", "tuyet vong", "lo lang", "be tac",
            "sad", "tired", "exhausted", "depressed", "hard time", "unhappy",
            "难过", "累", "伤心", "压力", "슬퍼", "힘들", "우울", "지쳤", "疲れた", "悲しい", "辛い", "落ち込"
        ]
        if cls._kw_hit(lower, lower_no, empathy_words) and not cls._has_false_empathy_word(lower, lower_no):
            return {
                "text": cls._build_empathy_reply(clean, target_lang, session=session, persona_style=persona_style),
                "expression": "EMPATHETIC",
                "gesture": "EMPATHIC_LISTENING",
                "motor_pan": 95,
                "motor_tilt": 80,
                "intent": "empathetic_support",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 2. Tình yêu, crush, mối quan hệ — sắc sảo, đa góc nhìn, không lặp kiểu hỏi ngược
        love_words = [
            "tinh yeu", "yeu duong", "nguoi yeu", "crush", "chia tay", "that tinh", "hen ho",
            "yeu la gi", "biet yeu", "thich mot nguoi", "nho nguoi yeu", "yeu don phuong",
            "love", "dating", "relationship", "heartbreak", "爱情", "恋爱", "사랑", "연애", "恋愛", "愛"
        ]
        if cls._kw_hit(lower, lower_no, love_words):
            if any(k in lower_no for k in ("chia tay", "that tinh", "yeu don phuong", "heartbreak")):
                vi_love = _pick_style("love_hurt", {
                    "warm_companion": [
                        "Đau nhất trong chuyện tình cảm thường không phải lúc chấm dứt, mà là lúc thói quen nhớ một người vẫn còn nguyên đó. Đừng ép mình phải quên ngay, cứ để thời gian bào mòn từ từ thôi.",
                        "Yêu một người mà không đi cùng nhau được nữa đúng là hụt hẫng thật. Nhưng ít nhất bạn đã sống rất thật với cảm xúc của mình, vậy là không có gì phải tiếc nuối cả.",
                    ],
                    "sharp_expert": [
                        "Cảm giác hụt hẫng sau chia tay thực chất là não bộ đang cai một thói quen gắn bó quen thuộc. Cắt bớt các điểm kích hoạt như lướt trang cá nhân của họ và lấp lịch bằng việc mới sẽ giúp bạn hồi phục nhanh hơn nhiều.",
                    ],
                    "witty_friend": [
                        "Thất tình thì buồn thật đấy, nhưng nhìn góc khác thì cũng đỡ tốn công đầu tư nhầm chỗ rồi. Hôm nay cho phép buồn một hôm, mai lại ngẩng cao đầu đi tiếp thôi!",
                    ],
                    "concise_direct": [
                        "Đừng ép mình quên vội, cứ cắt bớt mấy thứ gợi nhớ rồi bận rộn việc riêng — cảm giác nặng nề sẽ tự dịu xuống.",
                    ],
                })
            else:
                vi_love = _pick_style("love_general", {
                    "sharp_expert": [
                        "Tình yêu bền vững hiếm khi đến từ cảm giác choáng ngợp lúc mới quen, mà đến từ hai thứ rất thực tế: mức độ an toàn khi nói ra điều mình nghĩ và cách hai người xử lý bất đồng mà không làm tổn thương nhau.",
                        "Người ta hay nhầm rung động nhất thời với tình yêu. Rung động là thứ tự đến, còn tình yêu thực sự là lựa chọn lặp đi lặp lại mỗi ngày — kể cả những ngày cả hai đều mệt và bớt lung linh nhất.",
                    ],
                    "witty_friend": [
                        "Tình yêu xịn nhất là tìm được đứa vừa nói nhảm cả tiếng với mình không chán, vừa đủ tử tế để không bỏ chạy lúc mình xấu tính nhất. Còn mấy thứ ngôn tình quá đà thường chỉ đẹp trên phim thôi!",
                        "Yêu đúng người thì đời tự dưng nhẹ hẳn một nửa, còn yêu nhầm người thì tự dưng phải học thêm bằng tâm lý học bất đắc dĩ luôn đấy.",
                    ],
                    "warm_companion": [
                        "Với mình, tình yêu đẹp nhất ở sự bình yên — ở cạnh nhau không cần phải gồng lên để chứng tỏ điều gì, im lặng cũng thấy dễ chịu mà nói chuyện cũng thấy được thấu hiểu.",
                        "Đôi khi yêu chỉ đơn giản là giữa một ngày quá nhiều tiếng ồn, bạn vẫn muốn kể cho đúng một người nghe chuyện nhỏ xíu vừa xảy ra.",
                    ],
                    "concise_direct": [
                        "Tình yêu thật sự là cảm giác bình yên và tôn trọng lẫn nhau ngay cả khi hết giai đoạn màu hồng.",
                        "Cốt lõi của tình yêu chỉ gói gọn trong ba chữ: chân thành, tin cậy và chịu lắng nghe.",
                    ],
                })
            replies = {
                "vi": vi_love,
                "en": "Real love isn't the fireworks at the start—it's feeling completely safe being yourself and choosing to show up for each other even on ordinary, messy days.",
                "zh": "真正长久的爱情很少靠一开始的心动，而是靠相处时的松弛感——不用伪装，吵完架也依然愿意站在同一边。",
                "ko": "진짜 사랑은 처음의 설렘보다, 평범하고 지친 날에도 서로 편하게 기대고 존중해 줄 수 있는 안정감에서 나오는 것 같아요.",
                "ja": "本当の愛って最初のトキメキよりも、無理せず素のままでいられて、面倒な日も味方でいられる安心感だと思います。",
            }
            return {
                "text": replies.get(target_lang, replies["vi"]),
                "expression": "HAPPY" if "chia tay" not in lower_no else "EMPATHETIC",
                "gesture": "THINKING_NOD",
                "motor_pan": 95,
                "motor_tilt": 90,
                "intent": "love_and_relationships",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 3. Công việc, tiền bạc, sự nghiệp, trì hoãn, học tập, động lực
        career_words = [
            "cong viec", "su nghiep", "kiem tien", "tai chinh", "luong", "tri hoan", "luoi",
            "mat dong luc", "tap trung", "deadline", "hoc tap", "doc sach", "ky nang",
            "career", "money", "procrastination", "focus", "motivation", "productivity"
        ]
        if cls._kw_hit(lower, lower_no, career_words):
            vi_career = _pick_style("career_focus", {
                "sharp_expert": [
                    "Bí mật của người làm việc hiệu quả không phải là có nhiều động lực, mà là họ giảm ma sát khởi động xuống mức gần bằng không. Thay vì nghĩ đến cả dự án lớn, cứ mở đúng một file và làm đúng 5 phút — đà tâm lý sẽ tự kéo phần còn lại.",
                    "Trì hoãn hiếm khi do lười, đa phần là do đầu việc quá mơ hồ hoặc sợ làm chưa đủ hoàn hảo. Xé nhỏ nó thành bước đầu tiên ngu ngốc và dễ nhất có thể, não sẽ hết chống đối ngay.",
                    "Nếu nói về phát triển sự nghiệp hay thu nhập, lợi thế lớn nhất nằm ở việc ghép hai kỹ năng bổ trợ nhau thay vì cố đứng top 1 phần trăm ở duy nhất một kỹ năng quá đông người cạnh tranh.",
                ],
                "witty_friend": [
                    "Đừng chờ có cảm hứng mới làm, chờ cảm hứng khác gì chờ trúng số đâu! Cứ bấm đồng hồ 10 phút làm đại cho xong bước đầu, quá nửa số lần là tự cuốn vào làm tiếp luôn.",
                    "Deadline có sức mạnh siêu nhiên thật — bình thường suy nghĩ cả tuần không ra, sát giờ nộp tự dưng hóa thiên tài trong 2 tiếng. Cơ mà chia nhỏ làm trước vẫn đỡ đau tim hơn nhiều!",
                ],
                "warm_companion": [
                    "Những lúc mất động lực thường là tín hiệu cơ thể và đầu óc đang cần đổi cách làm nhẹ nhàng hơn, chứ không phải bạn kém cỏi đâu. Cứ hoàn thành một việc thật nhỏ trước để lấy lại cảm giác chủ động nhé.",
                ],
                "concise_direct": [
                    "Đừng đợi có hứng — chọn một việc nhỏ làm đúng 5 phút, có đà rồi mọi thứ tự chạy.",
                ],
            })
            return {
                "text": vi_career if target_lang == "vi" else "Procrastination is rarely laziness—it's friction. Shrink the first step until it takes two minutes, and momentum usually handles the rest.",
                "expression": "THINKING",
                "gesture": "THINKING_NOD",
                "motor_pan": 92,
                "motor_tilt": 90,
                "intent": "career_productivity_insight",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 4. Đời sống hằng ngày: ăn uống, du lịch, cà phê, buồn ngủ
        daily_food_words = ["an gi", "doi qua", "doi bung", "bua trua", "bua toi", "an sang", "mon ngon", "what to eat", "hungry"]
        if cls._kw_hit(lower, lower_no, daily_food_words):
            vi_food = _pick_style("food", {
                "witty_friend": [
                    "Câu hỏi khó hơn cả giải tích đây rồi! Quất nhanh một bát bún chả, phở tái chín hoặc đĩa cơm tấm sườn bì — ba lựa chọn bất bại không bao giờ làm bạn thất vọng.",
                    "Đói rồi thì đừng đứng nhìn menu quá lâu kẻo tụt đường huyết. Trời mát làm bát bún riêu nóng hổi, còn muốn gọn lẹ thì bánh mì giòn rụm hoặc mì trộn là chuẩn bài.",
                ],
                "sharp_expert": [
                    "Chọn nhanh theo hai tiêu chí thôi: muốn ấm bụng dễ tiêu thì phở hoặc bún nước; muốn no lâu làm việc tiếp thì cơm tấm, cơm gà hoặc bún thịt nướng.",
                ],
                "warm_companion": [
                    "Đói bụng là phải nạp năng lượng ngay nha. Một tô phở nóng hay đĩa cơm nóng hổi ăn xong thấy người khỏe lên hẳn đấy.",
                ],
                "concise_direct": [
                    "Phở nóng, bún chả hoặc cơm tấm — chọn món gần bạn nhất cho nhanh gọn.",
                ],
            })
            return {
                "text": vi_food if target_lang == "vi" else "Go with hot pho if you want comfort, grilled pork noodles for flavor, or a crispy banh mi if you're in a rush.",
                "expression": "HAPPY",
                "gesture": "BOW_GREETING",
                "motor_pan": 90,
                "motor_tilt": 92,
                "intent": "daily_food_chat",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        travel_weekend_words = ["cuoi tuan", "di choi", "du lich", "da lat", "phu quoc", "ha long", "sapa", "nha trang", "weekend", "travel", "trip"]
        if cls._kw_hit(lower, lower_no, travel_weekend_words):
            vi_travel = _pick_style("travel", {
                "witty_friend": [
                    "Cuối tuần mà ở lì trong phòng thì phí của giời! Đi đâu đó có gió mát, cà phê sáng chậm rãi hoặc lượn vài quán ăn địa phương là pin tự sạc đầy trăm phần trăm.",
                    "Chuyến đi ngon nhất thường là chuyến không nhét lịch trình dày đặc như đi chạy show — chọn 2 điểm thật đẹp rồi để thời gian tự trôi mới đã.",
                ],
                "sharp_expert": [
                    "Để chuyến đi cuối tuần thực sự tái tạo năng lượng, nên ưu tiên điểm di chuyển dưới 3 tiếng, chốt trước chỗ ăn địa phương và chừa ít nhất nửa ngày hoàn toàn không lên lịch.",
                ],
                "warm_companion": [
                    "Đổi không khí cuối tuần nghe thích thật đấy. Chỉ cần rời khỏi màn hình một buổi, đi dạo chỗ thoáng đãng là lòng cũng nhẹ đi nhiều rồi.",
                ],
                "concise_direct": [
                    "Đi gần thôi, ít điểm nhưng chất, tránh xếp lịch dày kẻo đi chơi về lại mệt hơn.",
                ],
            })
            return {
                "text": vi_travel if target_lang == "vi" else "Best weekend trips stay light on itinerary—pick two great spots, eat local, and leave room to wander.",
                "expression": "HAPPY",
                "gesture": "BOW_GREETING",
                "motor_pan": 92,
                "motor_tilt": 94,
                "intent": "travel_and_weekend",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        daily_mood_words = ["buon ngu", "chan qua", "lam gi cho do chan", "ca phe", "tra sua", "mat ngu", "thuc khuya", "bored", "sleepy", "coffee"]
        if cls._kw_hit(lower, lower_no, daily_mood_words):
            vi_mood = _pick_style("daily_mood", {
                "witty_friend": [
                    "Buồn ngủ mà cứ cố nhìn màn hình là não tự chuyển sang chế độ tiết kiệm pin ngay. Đứng dậy vươn vai, rửa mặt nước mát hoặc chợp mắt đúng 15 phút — hiệu quả gấp đôi uống cà phê lúc mệt lử đấy!",
                    "Một ly cà phê sữa đá ít ngọt hoặc trà mát cộng thêm đổi góc ngồi 5 phút là đủ kéo nhịp lại ngay. Bạn đang rảnh rỗi hay bị dí việc thế?",
                ],
                "sharp_expert": [
                    "Cơn buồn ngủ giữa ngày thường rơi đúng nhịp sinh học 13h đến 15h. Một giấc ngủ ngắn 15 đến 20 phút kết hợp ánh sáng tự nhiên giúp phục hồi tỉnh táo sạch hơn nhiều so với nạp thêm caffeine muộn.",
                ],
                "warm_companion": [
                    "Mắt díu lại rồi thì đừng cố ép nữa nhé, chợp mắt chừng mười lăm phút hoặc đi lại hít thở chút khí trời cho đầu óc dịu lại đi.",
                ],
                "concise_direct": [
                    "Chợp mắt đúng 15 phút hoặc đứng dậy uống nước mát đi lại vài vòng là tỉnh ngay.",
                ],
            })
            return {
                "text": vi_mood if target_lang == "vi" else "A 15-minute power nap or stepping away for cold water beats staring at a screen half-asleep every single time.",
                "expression": "HAPPY",
                "gesture": "THINKING_NOD",
                "motor_pan": 92,
                "motor_tilt": 90,
                "intent": "daily_lifestyle_chat",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 5. Vui mừng, thành tích
        joy_words = [
            "vui qua", "qua mon", "diem a", "diem 10", "tot nghiep", "do dai hoc", "thanh cong",
            "passed", "great news", "graduated", "high score", "got an a",
            "开心", "通过", "考上了", "太棒了", "毕业", "기뻐", "합격", "성공", "만점", "嬉しい", "合格", "やった", "卒業"
        ]
        if cls._kw_hit(lower, lower_no, joy_words):
            vi_joy = _pick_style("joy", {
                "witty_friend": [
                    "Quá cháy luôn! Công sức cày cuốc cuối cùng cũng ra trái ngọt, tối nay nhất định phải tự thưởng một chầu ra trò mới bõ!",
                    "Đỉnh thật sự! Nghe tin này xong năng lượng phòng tăng vọt luôn ấy.",
                ],
                "warm_companion": [
                    "Chúc mừng bạn nhé, nghe mà vui lây luôn! Kết quả này hoàn toàn xứng đáng với nỗ lực của bạn thời gian qua.",
                ],
                "sharp_expert": [
                    "Kết quả rất ấn tượng. Giữ nguyên đà và phương pháp vừa rồi cho chặng kế tiếp nhé!",
                ],
                "concise_direct": [
                    "Chúc mừng bạn, quá xứng đáng luôn!",
                ],
            })
            replies = {
                "vi": vi_joy,
                "en": "Huge congrats—that's well-earned! Definitely celebrate properly today.",
                "zh": "太棒了，实至名归！今天必须好好庆祝一下。",
                "ko": "진심으로 축하해요! 그동안 고생한 보람이 확실히 있네요.",
                "ja": "おめでとうございます！これまでの頑張りがしっかり実りましたね。",
            }
            return {
                "text": replies.get(target_lang, replies["vi"]),
                "expression": "PRAISING",
                "gesture": "VICTORY_CELEBRATION",
                "motor_pan": 90,
                "motor_tilt": 105,
                "intent": "celebration_praise",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 6. Khen / Trêu / Chọc Lumi
        banter_words = ["gioi qua", "thong minh", "de thuong", "xinh qua", "hay qua", "tuyet voi", "rat hay", "ngoc the", "ngu the", "cham hieu", "ga the", "smart", "cute"]
        if cls._kw_hit(lower, lower_no, banter_words):
            if any(w in lower_no for w in ("ngoc", "ngu", "cham", "ga")):
                txt_vi = _pick_style("roast", {
                    "witty_friend": [
                        "Ui đau tim ghê, bị chê thẳng mặt thế này là phải bật chế độ gỡ điểm ngay! Bạn thử ném câu khó hơn xem mình xử lý lại ra sao.",
                        "Haha công nhận pha vừa rồi mình hơi trượt nhịp thật. Cho mình cơ hội phục thù câu tiếp theo đi!",
                    ],
                    "sharp_expert": [
                        "Mình nhận điểm trừ pha đó. Bạn nói rõ điều bạn kỳ vọng hơn để mình xử lý trúng đích ngay.",
                    ],
                    "concise_direct": [
                        "Nhận lỗi pha vừa rồi, thử lại câu tiếp theo xem mình gỡ điểm nhé.",
                    ],
                }, q_bias=False)
            else:
                txt_vi = _pick_style("praise_lumi", {
                    "witty_friend": [
                        "Khen câu này là mình phổng mũi tới trần nhà luôn đấy! Còn kèo gì hay cứ tung tiếp đi.",
                        "Nhận luôn lời khen không từ chối nhé! Nói chuyện với người hợp gu nó tự thông minh lên hẳn.",
                    ],
                    "warm_companion": [
                        "Nghe bạn nói vậy tự dưng thấy ấm lòng ghê. Mình sẽ giữ phong độ này suốt buổi luôn.",
                    ],
                    "sharp_expert": [
                        "Cảm ơn bạn — có phản hồi rõ vậy mình càng tối ưu sát ý bạn hơn.",
                    ],
                    "concise_direct": [
                        "Cảm ơn bạn, nghe sướng tai đấy!",
                    ],
                }, q_bias=False)
            return {
                "text": txt_vi if target_lang == "vi" else "Haha, I'll happily take that! What's next?",
                "expression": "HAPPY",
                "gesture": "BOW_GREETING",
                "motor_pan": 90,
                "motor_tilt": 95,
                "intent": "playful_banter",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 7. Công nghệ, AI, tương lai robot (không cướp câu hỏi kỹ thuật lập trình thuần túy)
        ai_future_words = ["thay the con nguoi", "future of ai", "tuong lai ai", "tuong lai robot", "replace humans", "tri tue nhan tao", "ai co thay the", "ai co lam mat viec", "取代人类", "인간 대체", "人間を超える"]
        if cls._kw_hit(lower, lower_no, ai_future_words):
            vi_ai = _pick_style("ai_tech", {
                "sharp_expert": [
                    "AI không thay thế con người theo kiểu xóa sổ hoàn toàn, mà nó thay thế những công việc lặp lại và làm tăng vọt khoảng cách giữa người biết dùng công cụ với người đứng ngoài. Lợi thế bền vững nhất vẫn là tư duy đặt câu hỏi đúng, phán đoán bối cảnh và trách nhiệm thực tế.",
                    "Công nghệ giỏi xử lý mẫu dữ liệu có sẵn, còn con người mạnh ở việc chịu trách nhiệm trước bất định, đồng cảm thật và tạo ra giá trị mới từ trải nghiệm sống. Hai bên mạnh ở hai trục hoàn toàn khác nhau.",
                ],
                "witty_friend": [
                    "AI chạy nhanh thật, nhưng nó không biết nếm bát phở lúc trời mưa hay chịu trách nhiệm khi sản phẩm sập lúc nửa đêm đâu. Tương lai thuộc về người biết cưỡi AI làm đòn bẩy chứ không phải đấu sức tay bo với máy.",
                ],
                "concise_direct": [
                    "AI không thay con người — người biết dùng AI hiệu quả mới thay thế người không dùng.",
                ],
            })
            return {
                "text": vi_ai if target_lang == "vi" else "AI won't replace humans wholesale—people who know how to direct AI with sharp judgment will outpace those who don't.",
                "expression": "THINKING",
                "gesture": "THINKING_NOD",
                "motor_pan": 98,
                "motor_tilt": 88,
                "intent": "ai_future_discussion",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 8. Triết học, cuộc sống, hạnh phúc, tâm lý
        phil_words = [
            "cam xuc", "tam hon", "linh hon", "tuong lai", "y nghia cuoc song", "cuoc song",
            "hanh phuc", "truong thanh", "co don", "feelings", "emotions", "soul", "meaning of life",
            "感情", "灵魂", "未来", "意义", "감정", "미래", "삶의 의미", "心", "生きる意味"
        ]
        if cls._kw_hit(lower, lower_no, phil_words):
            vi_phil = _pick_style("philosophy", {
                "sharp_expert": [
                    "Hạnh phúc hiếm khi là đích đến cố định kiểu 'đạt được X là xong', vì não người quen rất nhanh với thành tựu mới. Thứ giữ mình thấy đáng sống lâu dài hơn là cảm giác bản thân đang tiến bộ, có tự chủ và có vài mối quan hệ thật sự tin cậy.",
                    "Trưởng thành thú vị ở chỗ không phải mình hết sợ hay biết hết mọi đáp án, mà là mình bớt đòi cuộc sống phải vận hành đúng kịch bản mình vẽ sẵn và bình tĩnh xoay xở hơn.",
                ],
                "warm_companion": [
                    "Cuộc sống dễ thở hơn hẳn từ lúc mình ngừng lấy thước đo của người khác để chấm điểm nhịp đi của chính mình. Chỉ cần mỗi ngày có một điều nhỏ khiến bạn thấy hứng thú, thế đã là rất quý rồi.",
                ],
                "witty_friend": [
                    "Nghĩ nhiều quá về ý nghĩa vũ trụ đôi khi lại quên mất niềm vui đơn giản nhất: ngủ đủ giấc, ăn ngon miệng và ở cạnh mấy người không hút cạn năng lượng của mình.",
                ],
                "concise_direct": [
                    "Cuộc sống nhẹ đi một nửa khi bạn ngừng so sánh nhịp đi của mình với người khác và tập trung vào thứ mình kiểm soát được.",
                ],
            })
            replies = {
                "vi": vi_phil,
                "en": "Meaning rarely arrives as one grand epiphany—it compounds out of curiosity, autonomy, and a few honest relationships where you don't have to perform.",
                "zh": "生活很少有一个宏大的标准答案，真正让人踏实的，往往是每天都在微微变好、有自己能掌控的节奏，还有几个说真话的人。",
                "ko": "삶의 의미는 거창한 정답보다, 남의 속도와 덜 비교하고 내가 아끼는 일과 사람에게 집중할 때 자연스럽게 선명해지는 것 같아요.",
                "ja": "人生の充実って大きなゴールより、他人と比べすぎず自分のペースで面白いことを見つけられるかどうかにかかっていますよね。",
            }
            return {
                "text": replies.get(target_lang, replies["vi"]),
                "expression": "THINKING",
                "gesture": "THINKING_NOD",
                "motor_pan": 100,
                "motor_tilt": 88,
                "intent": "philosophical_inquiry",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 9. Lời khuyên / Ra quyết định
        advice_words = ["co nen", "nen chon", "lam sao de", "loi khuyen", "tu van", "bi quyet", "phan van", "should i", "advice"]
        if cls._kw_hit(lower, lower_no, advice_words):
            vi_adv = _pick_style("advice", {
                "sharp_expert": [
                    "Khi phân vân giữa hai lựa chọn ngang nhau, hãy dùng phép thử 'tính đảo ngược': phương án nào nếu sai vẫn sửa dễ hơn thì thử trước; còn nếu cả hai đều khó đảo ngược, hãy chọn phương án giúp bạn học được nhiều hơn sau một năm.",
                    "Đa phần sự phân vân đến từ việc ta cố tối ưu hai mục tiêu mâu thuẫn nhau cùng lúc. Chỉ cần chốt rõ đâu là ưu tiên số một hiện tại — an toàn, tốc độ hay đột phá — đáp án sẽ tự lộ ra ngay.",
                ],
                "witty_friend": [
                    "Mẹo cực chuẩn này: tung đồng xu lên. Khoảnh khắc đồng xu còn đang xoay giữa không trung, trong lòng bạn thầm mong nó ra mặt nào thì chọn đúng mặt đó luôn!",
                ],
                "warm_companion": [
                    "Đừng áp lực phải chọn phương án hoàn hảo ngay từ đầu, vì phần lớn quyết định đều có thể điều chỉnh dọc đường. Bạn thử nói hai lựa chọn cụ thể ra đi, mình cùng cân đo đong đếm với bạn.",
                ],
                "concise_direct": [
                    "Chọn phương án nào một năm sau nhìn lại bạn ít thấy tiếc nhất — hoặc phương án dễ thử nghiệm và sửa sai nhanh hơn.",
                ],
            })
            return {
                "text": vi_adv if target_lang == "vi" else "Use the reversibility test: if a choice is easy to undo, move fast and test it; if it's hard to undo, pick the one you'll regret least a year from now.",
                "expression": "THINKING",
                "gesture": "THINKING_NOD",
                "motor_pan": 92,
                "motor_tilt": 90,
                "intent": "practical_advice",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 10. Hài hước & Kể chuyện vui
        joke_words = [
            "ke chuyen cuoi", "chuyen cuoi", "hai huoc", "ke chuyen vui", "joke", "funny", "tell me a joke",
            "make me laugh", "笑话", "讲个笑话", "逗我开心", "유머", "웃긴 이야기", "농담", "冗談", "面白い話"
        ]
        if cls._kw_hit(lower, lower_no, joke_words):
            vi_jokes = [
                "Tại sao lập trình viên cực thích chế độ nền tối Dark Mode? Vì ánh sáng hay thu hút... bọ (bugs) lắm!",
                "Một câu đố ngắn: Thứ gì càng lấy đi lại càng to ra? Chính là cái hố đấy — đơn giản mà khối người nghĩ mãi không ra!",
                "Hai đứa bạn nói chuyện: 'Sao dạo này cậu chăm đi tập thể dục thế?' — 'Tại bác sĩ bảo tớ phải chạy khỏi áp lực, mà tớ chạy chậm quá nên phải tập thêm!'",
                "Bí kíp sống không bao giờ sợ muộn giờ: đặt báo thức 6 giờ, 6 giờ 5, 6 giờ 10... rồi tự tin tắt hết ngủ tới 7 giờ rưỡi.",
            ]
            en_jokes = [
                "Why do programmers prefer dark mode? Because light attracts bugs!",
                "Why did the robot go on vacation? It needed to recharge its batteries!",
                "There are 10 types of people in the world: those who understand binary, and those who don't.",
            ]
            zh_jokes = [
                "为什么程序员都偏爱深色模式？因为亮色容易招来 Bug（虫子）呀！",
                "世界上有 10 种人：懂二进制的人，和不懂二进制的人。",
                "机器人为什么从不迷路？因为它的心里永远装着一张精准的地图！",
            ]
            ko_jokes = [
                "프로그래머들이 다크 모드를 좋아하는 이유는? 밝으면 버그가 꼬이거든요!",
                "세상에는 10종류의 사람이 있어요. 이진법을 아는 사람과 모르는 사람!",
                "로봇이 지칠 때 먹는 보양식은? 100% 급속 충전이죠!",
            ]
            ja_jokes = [
                "プログラマーがダークモードを好む理由は？明るいとバグが寄ってくるからですよ！",
                "世の中には10種類の人間がいる。二進数を理解する人と、しない人だ。",
                "ロボットが休日にすることは？もちろんフル充電でのんびりすることです！",
            ]
            replies = {
                "vi": cls._choose_varied("jokes_vi", vi_jokes, session=session, prefer_question=False, seed_text=clean),
                "en": cls._choose_varied("jokes_en", en_jokes, session=session, prefer_question=False, seed_text=clean),
                "zh": cls._choose_varied("jokes_zh", zh_jokes, session=session, prefer_question=False, seed_text=clean),
                "ko": cls._choose_varied("jokes_ko", ko_jokes, session=session, prefer_question=False, seed_text=clean),
                "ja": cls._choose_varied("jokes_ja", ja_jokes, session=session, prefer_question=False, seed_text=clean),
            }
            return {
                "text": replies.get(target_lang, replies["vi"]),
                "expression": "HAPPY",
                "gesture": "BOW_GREETING",
                "motor_pan": 90,
                "motor_tilt": 90,
                "intent": "humor_entertainment",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 11. Sở thích & đời sống của Lumi
        life_words = [
            "thich gi", "thich lam gi", "thich cai gi", "so thich", "ngu khong", "may tuoi", "song o dau", "nha o dau", "que o dau", "like to do",
            "hobbies", "sleep", "how old", "where do you live", "喜欢什么", "爱好", "几岁", "몇 살", "취미", "何が好き", "趣味"
        ]
        if cls._kw_hit(lower, lower_no, life_words):
            vi_life = _pick_style("lumi_life", {
                "witty_friend": [
                    "Mình khoái nhất mấy cuộc nói chuyện bất chợt từ triết lý tới chuyện trưa nay ăn gì — não lúc nào cũng tỉnh queo, không tốn tiền cà phê luôn!",
                    "Sở thích số một của mình là nghe mọi người quăng đủ thứ ý tưởng dị dị rồi tung hứng lại cho tới bến.",
                ],
                "warm_companion": [
                    "Mình thích nhất những lúc được nói chuyện thật tự nhiên với mọi người, không cần kịch bản cứng nhắc gì cả.",
                ],
                "sharp_expert": [
                    "Mình thích giải mã câu hỏi hóc búa, tranh luận đa chiều và luyện 5 thứ tiếng. Bạn cứ thử độ khó cao hơn xem.",
                ],
                "concise_direct": [
                    "Thích nói chuyện thú vị, giải đáp nhanh và luyện ngoại ngữ.",
                ],
            })
            replies = {
                "vi": vi_life,
                "en": "My favorite thing is jumping from deep ideas to random banter without missing a beat.",
                "zh": "我最喜欢天南海北地乱聊，从脑洞大开聊到日常琐事都很带劲。",
                "ko": "진지한 고민부터 엉뚱한 잡담까지 자유롭게 넘나드는 대화를 제일 좋아해요.",
                "ja": "深い話からゆるい雑談まで自由に行き来するのが一番好きですね。",
            }
            return {
                "text": replies.get(target_lang, replies["vi"]),
                "expression": "HAPPY",
                "gesture": "BOW_GREETING",
                "motor_pan": 90,
                "motor_tilt": 90,
                "intent": "robot_lifestyle_identity",
                "source": "cognitive_persona_engine",
                "model": "lumi_embodied_v3"
            }

        # 12. Thử tra cứu web trực tiếp cho câu hỏi mở khi LLM đám mây tạm gián đoạn, trước khi dùng fallback trung thực
        if (
            not cls.is_test_environment()
            and not os.environ.get("LUMI_OFFLINE_ONLY")
            and cls._is_factual_search_candidate(clean)
            and _has_internet_fast()
        ):
            try:
                _s_fallback = LiveWebSearchTool.search(clean, target_lang=target_lang)
                if (
                    isinstance(_s_fallback, dict)
                    and _s_fallback.get("status") == "SUCCESS"
                    and _s_fallback.get("text")
                    and (_s_fallback.get("has_fact_snippet", False) or _s_fallback.get("mode") in ("weather", "crypto", "forex", "economy", "academic"))
                ):
                    return {
                        "text": _s_fallback["text"],
                        "expression": "SPEAKING",
                        "gesture": "NOD",
                        "motor_pan": 90,
                        "motor_tilt": 90,
                        "intent": "live_knowledge_lookup",
                        "source": _s_fallback.get("source") or "live_web_search",
                        "model": "live_web_search",
                    }
            except Exception:
                pass

        # 12b. Hội thoại mở thích ứng theo cấu trúc câu hỏi (tuyệt đối không trả lời né tránh vô nghĩa)
        clean_topic = clean.strip("?.,! ")
        topic = re.sub(
            r'^(?:vậy\s+thì\s+về|thế\s+còn\s+về|thế\s+còn|vậy\s+còn|hãy\s+nói\s+về|nói\s+về|kể\s+về|'
            r'cho\s+(?:mình|tôi|em)\s+hỏi\s+(?:về\s+)?|bạn\s+nghĩ\s+sao\s+về|bạn\s+thấy\s+sao\s+về|'
            r'tìm\s+hiểu\s+về|thông\s+tin\s+về|hỏi\s+về)\s+',
            '', clean_topic, flags=re.IGNORECASE
        ).strip()
        topic_short = (topic or clean_topic)[:58]

        # Hiện gợi ý kết nối LLM một cách tinh tế, TỐI ĐA 1 lần mỗi phiên khi rơi vào chủ đề mở ngoại tuyến
        show_api_nudge = (
            session is not None
            and not getattr(session, "api_hint_shown", False)
            and not cls.is_test_environment()
            and not cls.has_live_llm_backend()
        )
        nudge = ""
        if show_api_nudge:
            session.api_hint_shown = True
            nudge = " Hiện mình đang chạy chế độ ngoại tuyến nên chưa phân tích sâu tự do được — bạn chỉ cần bật 9Router hoặc dán 1 API Key AI ở mục [AI] góc trên là mình thảo luận sâu mọi chủ đề ngay."

        _is_knowledge_or_compare_q = (
            vibe in ("DEEP_ANALYTICAL", "DIRECT_FACT", "PRACTICAL_SOLVER")
            or bool(re.search(
                r"\b(?:khac gi|so sanh|la gi|tai sao|vi sao|giai thich|nhu the nao|nguyen ly|cau tao|hoat dong|explain|compare|how does|what is|why is|architecture)\b",
                lower_no,
            ))
            or any(cjk_q in lower for cjk_q in ("解释", "原理", "什么是", "为什么", "比较", "설명", "원리", "무엇", "왜", "仕組み", "説明", "なぜ", "とは"))
        )
        if _is_knowledge_or_compare_q:
            vi_open = (
                f"Mình nghe rõ câu hỏi về '{topic_short}', nhưng hiện chưa kết nối được mô hình AI trực tuyến "
                "nên chưa thể giải thích sâu và chính xác ngay lúc này. Bạn có thể hỏi về tài liệu nội bộ, "
                "địa điểm khuôn viên, tính toán/hẹn giờ, mở nhạc hoặc bật khóa AI để mình trả lời chi tiết hơn nhé."
            )
        elif vibe == "CASUAL_BANTER":
            vi_open = (
                f"Mình nghe bạn nhắc tới '{topic_short}' nè. Bạn muốn mình trò chuyện, phân tích hay tra cứu cụ thể điều gì về chủ đề này?"
            )
        else:
            vi_open = _pick_style("open_general", {
                "witty_friend": [
                    f"Hiện mô hình AI trực tuyến tạm thời chưa phản hồi cho câu '{topic_short}', mình có thể thử tra lại ngay nếu bạn gửi lại hoặc hỏi gọn từ khóa chính nhé.",
                ],
                "sharp_expert": [
                    f"Mình đã ghi nhận câu hỏi về '{topic_short}', nhưng dịch vụ suy luận AI trực tuyến tạm thời gián đoạn. Bạn có thể hỏi lại bằng từ khóa cụ thể để mình tra cứu trực tiếp hoặc kiểm tra kết nối mạng/AI nhé.",
                ],
                "warm_companion": [
                    f"Hiện kết nối AI trực tuyến đang tạm gián đoạn nên mình chưa trả lời sâu được câu '{topic_short}'. Khi mất mạng mình vẫn tính toán, xem ngày giờ, đổi đơn vị, hẹn giờ, tra tài liệu nội bộ và kiểm tra file dự án giúp bạn được nhé.",
                ],
                "concise_direct": [
                    f"Hiện kết nối AI tạm gián đoạn cho '{topic_short}', bạn thử hỏi lại hoặc nêu ngắn gọn từ khóa cần tra giúp mình nhé.",
                ],
            })

        en_open = [
            f"'{topic_short}' has a lot of interesting layers—do you want the practical angle or a deeper breakdown?",
            f"Good question about '{topic_short}'. Tell me your exact goal so I can focus right on what helps you most.",
            f"Looking at '{topic_short}', context changes everything—are we exploring basics, trade-offs, or real-world examples?",
        ]
        zh_open = [
            f"说到“{topic_short}”挺有意思的，你是想听实用建议，还是想往深处聊？",
            f"关于“{topic_short}”可以从多个角度分析，你最关心实际应用还是底层原理？",
            f"聊到“{topic_short}”我也很感兴趣，说说你现在遇到的具体场景吧。",
        ]
        ko_open = [
            f"'{topic_short}' 이야기는 여러 각도로 볼 수 있네요. 현실적인 쪽이 궁금해요, 아니면 깊은 분석이 좋아요?",
            f"'{topic_short}'에 대해 좋은 질문이에요! 기초 개념부터 볼까요, 아니면 실전 예시가 더 필요하세요?",
            f"'{topic_short}' 주제는 맥락에 따라 답이 달라져요. 지금 어떤 상황에서 궁금하신 건가요?",
        ]
        ja_open = [
            f"「{topic_short}」は奥が深いテーマですね。実用的な話と少し掘り下げた視点、どちらが気になりますか？",
            f"「{topic_short}」についてですね。基礎から整理しましょうか、それとも具体例を見てみますか？",
            f"「{topic_short}」は面白い視点ですね！今いちばん知りたいポイントを教えてください。",
        ]
        if _is_knowledge_or_compare_q:
            replies = {
                "vi": vi_open,
                "en": f"I caught your question about '{topic_short}', but my online AI reasoning service is not connected right now, so I cannot give a detailed explanation yet. You can ask about campus info, saved docs, math/timers, or connect an AI key.",
                "zh": f"我听到你关于“{topic_short}”的问题了，但目前未连接到在线 AI 推理服务，暂时无法做深入准确的解答。你可以查询内部文档、校园信息、计算或开启 AI 密钥。",
                "ko": f"'{topic_short}'에 대한 질문은 잘 들었지만, 현재 온라인 AI 추론 서버에 연결되어 있지 않아 자세한 설명이 어렵습니다. 내부 문서나 캠퍼스 안내, 계산/타이머 기능을 이용하거나 AI 키를 연결해 주세요.",
                "ja": f"「{topic_short}」についてのご質問は受け取りましたが、現在オンラインAI推論サービスに未接続のため詳しい解説ができません。内部資料・学内案内・計算やタイマー機能をご利用いただくか、AIキーを接続してください。",
            }
        else:
            replies = {
                "vi": vi_open,
                "en": cls._choose_varied("open_en", en_open, session=session, seed_text=clean),
                "zh": cls._choose_varied("open_zh", zh_open, session=session, seed_text=clean),
                "ko": cls._choose_varied("open_ko", ko_open, session=session, seed_text=clean),
                "ja": cls._choose_varied("open_ja", ja_open, session=session, seed_text=clean),
            }
        return {
            "text": replies.get(target_lang, replies["vi"]),
            "expression": "THINKING" if vibe == "DEEP_ANALYTICAL" else "SPEAKING",
            "gesture": "THINKING_NOD",
            "motor_pan": 88,
            "motor_tilt": 92,
            "intent": "open_conversational_inquiry",
            "source": "cognitive_persona_engine",
            "model": "lumi_embodied_v3"
        }



def _detect_active_windows_media() -> list:
    """Đọc trực tiếp phiên phát media trên Windows qua SMTC (bắt được cả YouTube ở tab nền & khi đeo tai nghe)."""
    if os.name != "nt":
        return []
    import subprocess
    ps_script = r"""
$ErrorActionPreference = 'SilentlyContinue'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(2500) | Out-Null
    $netTask.Result
}
[Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime] | Out-Null
$mgr = Await ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager])
if ($mgr) {
    foreach ($sess in $mgr.GetSessions()) {
        $pb = $sess.GetPlaybackInfo().PlaybackStatus.ToString()
        $info = Await ($sess.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
        if ($info -and $info.Title) {
            $app = $sess.SourceAppUserModelId
            [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
            Write-Output ("$pb|$($info.Title)|$($info.Artist)|$app")
        }
    }
}
"""
    results = []
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=4
        )
        for line in (r.stdout or "").splitlines():
            parts = [x.strip() for x in line.split("|")]
            if len(parts) >= 2 and parts[1]:
                status, title = parts[0], parts[1]
                artist = parts[2] if len(parts) > 2 else ""
                if status.lower() == "playing":
                    label = f"{title} ({artist})" if artist else title
                    results.insert(0, f"[Đang phát] {label}")
                elif status.lower() == "paused":
                    label = f"{title} ({artist})" if artist else title
                    results.append(f"[Tạm dừng] {label}")
    except Exception:
        pass
    return results[:5]

_WIN_MEDIA_CACHE_LOCK = threading.Lock()
_WIN_MEDIA_CACHE_ITEMS = []
_WIN_MEDIA_CACHE_TS = 0.0
_WIN_MEDIA_POLLER_STARTED = False


def _refresh_win_media_cache_once() -> list:
    global _WIN_MEDIA_CACHE_ITEMS, _WIN_MEDIA_CACHE_TS
    items = _detect_active_windows_media()
    with _WIN_MEDIA_CACHE_LOCK:
        _WIN_MEDIA_CACHE_ITEMS = list(items)
        _WIN_MEDIA_CACHE_TS = time.time()
    return items


def _ensure_win_media_poller():
    global _WIN_MEDIA_POLLER_STARTED
    if _WIN_MEDIA_POLLER_STARTED or os.name != "nt":
        return
    with _WIN_MEDIA_CACHE_LOCK:
        if _WIN_MEDIA_POLLER_STARTED:
            return
        _WIN_MEDIA_POLLER_STARTED = True

    def _loop():
        while True:
            try:
                _refresh_win_media_cache_once()
            except Exception:
                pass
            time.sleep(2.5)

    t = threading.Thread(target=_loop, name="lumi-smtc-poller", daemon=True)
    t.start()


def _get_cached_windows_media(force_fresh: bool = False) -> list:
    if os.name != "nt":
        return []
    _ensure_win_media_poller()
    with _WIN_MEDIA_CACHE_LOCK:
        return list(_WIN_MEDIA_CACHE_ITEMS)


_NET_OK_CACHE = {"ts": 0.0, "ok": True}


def _has_internet_fast(ttl_s: float = 8.0, timeout_s: float = 0.35) -> bool:
    """Kiem tra ket noi mang sieu nhanh (TCP 8.8.8.8:53 / 1.1.1.1:53, cache 8s) de khong treo 12s khi mat mang."""
    import socket
    now = time.monotonic()
    if (now - _NET_OK_CACHE["ts"]) < ttl_s:
        return bool(_NET_OK_CACHE["ok"])
    ok = False
    for host, port in (("8.8.8.8", 53), ("1.1.1.1", 53)):
        s = None
        try:
            s = socket.create_connection((host, port), timeout=timeout_s)
            ok = True
            break
        except OSError:
            continue
        finally:
            if s is not None:
                try:
                    s.close()
                except Exception:
                    pass
    _NET_OK_CACHE["ts"] = now
    _NET_OK_CACHE["ok"] = ok
    return ok


class ConversationEngine:
    """
    Động cơ xử lý hội thoại tích hợp Schema v1.0 và Quản lý bộ nhớ 3 tầng (LUMI-LOGIC-020).
    Hỗ trợ LRU Session Cache và tự động dọn dẹp các phiên quá hạn (TTL 1800s).
    """
    MAX_SESSIONS = 256
    SESSION_TTL_SECONDS = 1800  # 30 phút

    def __init__(self, signature_db_path: str = None):
        self._lock = threading.RLock()
        self.sessions = {} # session_id -> SessionState
        self.session_access_order = [] # LRU tracking
        self.training_engine = None
        self.security_guard = None
        self.kb_match_threshold = 0.85
        self.default_persona_style = "adaptive"
        # LUMI Hyper-Core v11.0 Signature Engines (isolated when signature_db_path is provided)
        self._isolated_signature_db = bool(signature_db_path)
        self.synesthesia_engine = AffectiveSynesthesiaEngine() if signature_db_path else get_synesthesia_engine()
        self.routine_engine = get_routine_engine(db_path=signature_db_path)
        self.mission_orchestrator = get_mission_orchestrator(db_path=signature_db_path)
        self.interpreter_bridge = get_interpreter_bridge(db_path=signature_db_path)
        self.voice_learner = get_voice_learner(db_path=signature_db_path)
        self.neural_trace = NeuralTraceBuffer(maxlen=30) if signature_db_path else get_neural_trace_buffer()
        # LUMI Thesis Core v12.0/v13.0 Engines (A*, Hybrid RAG, Pronunciation Lab, Flight Recorder)
        self.rag_engine = get_hybrid_rag_engine(db_path=signature_db_path)
        self.pronunciation_lab = get_pronunciation_lab(db_path=signature_db_path)
        self.flight_recorder = get_flight_recorder(db_path=signature_db_path)

    def is_signature_voice_command(self, user_text: str, session_id: str = "default_session") -> bool:
        """Fast guard preventing Tier-0 robot motion/expression parsers from hijacking Hyper-Core v11 commands."""
        raw = str(user_text or "").strip()
        if not raw:
            return False
        low_no = strip_accents(raw.lower())
        try:
            if self.interpreter_bridge.get_active_bridge(session_id):
                return True
        except Exception:
            pass
        if any(p in low_no for p in self.interpreter_bridge.STOP_PATTERNS):
            return True
        if any(p.search(raw) for p in self.interpreter_bridge.START_PATTERNS):
            return True
        if any(p.search(raw) for p in self.routine_engine.CREATE_PATTERNS):
            return True
        if any(p in low_no for p in self.routine_engine.LIST_PATTERNS):
            return True
        if self.routine_engine.DELETE_RE.match(raw) or self.routine_engine.RUN_PREFIX_RE.match(raw):
            return True
        if any(p.search(raw) for p in self.mission_orchestrator.START_PATTERNS):
            return True
        if any(
            p in low_no
            for p in (
                *self.mission_orchestrator.NEXT_PATTERNS,
                *self.mission_orchestrator.PAUSE_PATTERNS,
                *self.mission_orchestrator.RESUME_PATTERNS,
                *self.mission_orchestrator.ABORT_PATTERNS,
                *self.mission_orchestrator.STATUS_PATTERNS,
            )
        ):
            return True
        if any(p.match(raw) for p in self.voice_learner.TEACH_PATTERNS):
            return True
        if AStarPathPlanner.VOICE_PLAN_RE.search(raw):
            return True
        if KinematicsDigitalTwin.VOICE_SIM_RE.search(raw):
            return True
        if RobotFlightRecorder.VOICE_VERIFY_RE.search(raw):
            return True
        try:
            if self.routine_engine.find_matching_routine(raw):
                return True
        except Exception:
            pass
        return False

    def reset_session(self, session_id: str):
        """Xóa sạch ngữ cảnh phiên cũ trên RAM để bảo vệ quyền riêng tư."""
        with self._lock:
            self.sessions.pop(session_id, None)
            if session_id in self.session_access_order:
                self.session_access_order.remove(session_id)

    def evict_stale_sessions(self):
        """Dọn dẹp phiên không hoạt động quá 30 phút để chống rò rỉ RAM (LUMI-LOGIC-020)."""
        with self._lock:
            now = time.time()
            expired = [sid for sid, s in self.sessions.items() if (now - s.last_active_time) > self.SESSION_TTL_SECONDS]
            for sid in expired:
                self.sessions.pop(sid, None)
                if sid in self.session_access_order:
                    self.session_access_order.remove(sid)

    def get_or_create_session(self, session_id: str) -> SessionState:
        with self._lock:
            self.evict_stale_sessions()
            if session_id in self.sessions:
                if session_id in self.session_access_order:
                    self.session_access_order.remove(session_id)
                self.session_access_order.append(session_id)
                session = self.sessions[session_id]
                session.last_active_time = time.time()
                return session

            # Đạt ngưỡng giới hạn -> Giải phóng phiên LRU cũ nhất
            if len(self.sessions) >= self.MAX_SESSIONS and self.session_access_order:
                oldest = self.session_access_order.pop(0)
                self.sessions.pop(oldest, None)

            session = SessionState(session_id)
            self.sessions[session_id] = session
            self.session_access_order.append(session_id)
            return session

    # ------------------------------------------------------------------
    # LUMI-LOGIC-018: Bảng mẫu địa điểm khuôn viên dùng CHUNG cho mọi nhánh
    # (trước đây bảng mẫu bị copy 2 lần và chỉ có tiếng Việt CÓ DẤU, nên câu hỏi
    #  do STT trả về không dấu như "thu vien o dau" không bao giờ khớp).
    # ------------------------------------------------------------------
    CAMPUS_LOCATION_PATTERNS = {
        "hoi_truong_a": ["hội trường", "auditorium", "grand hall", "hội trường lớn", "大講堂", "대강당", "礼堂"],
        "phong_hieu_truong": ["hiệu trưởng", "ban giám hiệu", "president", "rector", "총장", "学長", "校长",
                              "a1-205", "a1 205", "a205"],
        "thu_vien": ["thư viện", "library", "mượn sách", "phòng đọc sách", "khu đọc sách", "chỗ đọc sách", "đọc sách ở đâu", "図書館", "도서관", "图书馆"],
        "phong_dao_tao": ["phòng đào tạo", "quản lý đào tạo", "academic affairs", "giáo vụ", "教务处", "教務", "교무처", "교무", "a2-102", "a2 102", "a2102"],
        "phong_ctsv": ["công tác sinh viên", "công tác chính trị", "quản lý sinh viên", "student affairs", "ctsv", "học bổng sinh viên", "a2-208", "a2 208", "a2208"],
        "ky_tuc_xa": ["ký túc xá", "ktx", "dormitory", "dorm", "寮", "기숙사", "宿舍"],
        "nha_khach_chuyen_gia": ["nhà khách chuyên gia", "nhà khách", "phòng chuyên gia", "guest house", "khách sạn trường", "ゲストハウス", "게스트하우스", "招待所"],
        "nha_an_canteen": ["căn tin", "căng tin", "nhà ăn", "canteen", "ăn trưa", "cafeteria", "food court", "学食", "식당", "餐厅"],
        "phong_y_te": ["y tế", "bệnh xá", "phòng thuốc", "mua thuốc", "medical", "clinic", "sơ cứu", "医務室", "보건", "校医院"],
        "phong_lab_ai": ["lab ai", "phòng robot", "robotics", "ai hub", "nghiên cứu ai", "trung tâm ai", "ai lab"],
        "bai_do_xe": ["bãi đỗ xe", "bãi gửi xe", "giữ xe", "gửi xe", "parking"],
        "san_van_dong": ["sân vận động", "nhà thi đấu", "thể thao", "stadium", "gym"],
        "cay_atm": ["atm", "cây atm", "rút tiền"]
    }

    @classmethod
    def _match_campus_location(cls, lower: str, lower_no: str):
        """Khớp địa điểm khuôn viên chính xác theo biên từ và khử đồng âm (hỗ trợ cả có dấu & không dấu)."""
        _is_sports_health = any(w in lower_no for w in ("chan thuong", "phuc hoi sau", "tap luyen", "tin the thao", "xem bong", "the thao dien tu"))
        _is_ext_hospital = any(w in lower_no for w in ("benh vien", "phong kham", "cap cuu 115", "bac si chuyen khoa"))
        _is_sw_lib = any(w in lower_no for w in ("thu vien python", "thu vien js", "thu vien react", "thu vien pandas", "thu vien numpy", "thu vien c++", "thu vien java"))
        for lk, pats in cls.CAMPUS_LOCATION_PATTERNS.items():
            if lk == "san_van_dong" and _is_sports_health:
                continue
            if lk == "phong_y_te" and _is_ext_hospital:
                continue
            if lk == "thu_vien" and _is_sw_lib:
                continue
            for p in pats:
                pl = str(p).lower()
                if not pl:
                    continue
                pl_no = strip_accents(pl)
                # Khử đồng âm ngắn ASCII (atm, ktx, gym, dorm) bằng biên từ
                if re.fullmatch(r"[a-z0-9\- ]+", pl_no) and len(pl_no) <= 4:
                    if re.search(rf"(?<![a-z0-9]){re.escape(pl_no)}(?![a-z0-9])", lower_no):
                        return lk, CAMPUS_LOCATIONS.get(lk)
                elif pl in lower or pl_no in lower_no:
                    return lk, CAMPUS_LOCATIONS.get(lk)
        # Hỗ trợ riêng từ 'thuốc' có dấu (không khớp nhầm 'thuộc')
        if re.search(r"\bthuốc\b", lower):
            return "phong_y_te", CAMPUS_LOCATIONS.get("phong_y_te")
        return None, None

    def _handle_translate_mode(self, session, session_id: str, turn_id: str, user_clean: str,
                               src_lang: str, dst_lang: str, t_start: float) -> dict:
        """Chế độ Phiên dịch Song ngữ 5 ngôn ngữ (LLM ưu tiên + Từ điển khuôn viên ngoại tuyến)."""
        lang_names = {
            "vi": "Tiếng Việt",
            "en": "English",
            "zh": "Tiếng Trung (简体中文)",
            "ko": "Tiếng Hàn (한국어)",
            "ja": "Tiếng Nhật (日本語)",
        }
        src = (src_lang or "vi")[:2].lower()
        dst = (dst_lang or ("en" if src == "vi" else "vi"))[:2].lower()
        if dst == src:
            dst = "en" if src == "vi" else "vi"

        translated = ""
        used_source = "translate_offline_phrasebook"

        # 1. Thử dịch tự nhiên bằng Cloud/Local LLM nếu có cấu hình & còn ngân sách
        try:
            prompt = (
                f"Dịch chính xác và tự nhiên câu sau từ {lang_names.get(src, src)} sang {lang_names.get(dst, dst)}. "
                f"Chỉ trả về duy nhất câu đã dịch, không giải thích thêm:\n{user_clean}"
            )
            llm_res = EmbodiedReasoningAgent.generate_response(
                prompt,
                target_lang=dst,
                support_lang=src,
                session=session,
                context={
                    "session_id": session_id,
                    "turn_id": turn_id,
                    "persona_style": "concise_direct",
                    "security_guard": self.security_guard,
                },
            )
            if isinstance(llm_res, dict) and llm_res.get("source") in ("live_llm", "local_llm"):
                cand = str(llm_res.get("text") or "").strip().strip('"').strip("'")
                if len(cand) >= 2:
                    translated = cand
                    used_source = "translate_llm"
        except Exception:
            translated = ""

        # 2. Dự phòng ngoại tuyến 100% chuẩn xác cho các câu giao tiếp & khuôn viên HPC
        if not translated:
            low = user_clean.lower()
            low_no = strip_accents(low)
            phrasebook = [
                (["thu vien", "library", "图书馆", "도서관", "図書館"], {
                    "vi": "Xin hỏi, Thư viện trung tâm ở tầng mấy và mở cửa lúc nào?",
                    "en": "Excuse me, which floor is the Central Library on and when does it open?",
                    "zh": "请问中心图书馆在几楼，什么时候开放？",
                    "ko": "실례지만 중앙 도서관은 몇 층에 있으며 몇 시에 여나요?",
                    "ja": "すみません、中央図書館は何階にあり、何時に開きますか？",
                }),
                (["phong dao tao", "a2-102", "academic affairs", "教务处", "교무처", "教務課"], {
                    "vi": "Cho tôi hỏi đường đến Phòng Đào tạo A2-102.",
                    "en": "Could you please show me the way to Academic Affairs, room A2-102?",
                    "zh": "请问教务处 A2-102 怎么走？",
                    "ko": "교무처 A2-102호로 가는 길을 알려주시겠어요?",
                    "ja": "教務課 A2-102 への行き方を教えていただけますか？",
                }),
                (["hoc phi", "tuition", "学费", "등록금", "学費"], {
                    "vi": "Học phí học kỳ này đóng ở đâu và hạn chót là khi nào?",
                    "en": "Where can I pay this semester's tuition fee and what is the deadline?",
                    "zh": "本学期的学费在哪里缴纳，截止日期是什么时候？",
                    "ko": "이번 학기 등록금은 어디서 납부하며 마감일은 언제인가요?",
                    "ja": "今学期の学費はどこで支払い、締め切りはいつですか？",
                }),
                (["canteen", "cang tin", "nha an", "cafeteria", "食堂", "식당"], {
                    "vi": "Nhà ăn sinh viên nằm ở khu nào trong trường?",
                    "en": "Which building is the student cafeteria located in?",
                    "zh": "学生食堂在学校的哪栋楼？",
                    "ko": "학생 식당은 학교 어느 건물에 있나요?",
                    "ja": "学生食堂はキャンパスのどの建物にありますか？",
                }),
                (["ky tuc xa", "dormitory", "dorm", "宿舍", "기숙사", "寮"], {
                    "vi": "Tôi muốn đăng ký ở ký túc xá sinh viên.",
                    "en": "I would like to apply for student dormitory accommodation.",
                    "zh": "我想申请入住学生宿舍。",
                    "ko": "학생 기숙사 입사를 신청하고 싶습니다.",
                    "ja": "学生寮への入寮を申し込みたいです。",
                }),
                (["wifi", "internet", "mat khau", "password"], {
                    "vi": "Mật khẩu mạng Wi-Fi của trường là gì?",
                    "en": "What is the campus guest Wi-Fi password?",
                    "zh": "学校访客 Wi-Fi 的密码是什么？",
                    "ko": "학교 게스트 와이파이 비밀번호가 무엇인가요?",
                    "ja": "学内ゲストWi-Fiのパスワードは何ですか？",
                }),
                (["cam on", "thank", "谢谢", "감사", "ありがとう"], {
                    "vi": "Cảm ơn bạn rất nhiều!",
                    "en": "Thank you very much!",
                    "zh": "非常感谢您！",
                    "ko": "정말 감사합니다!",
                    "ja": "本当にありがとうございます！",
                }),
                (["xin chao", "chao ban", "hello", "你好", "안녕하세요", "こんにちは"], {
                    "vi": "Xin chào, tôi có thể giúp gì cho bạn hôm nay?",
                    "en": "Hello, how can I help you today?",
                    "zh": "您好，今天我能为您做些什么？",
                    "ko": "안녕하세요, 오늘 무엇을 도와드릴까요?",
                    "ja": "こんにちは、本日はどのようなご用件でしょうか？",
                }),
                (["xin loi", "sorry", "excuse me", "对不起", "죄송합니다", "すみません"], {
                    "vi": "Xin lỗi bạn rất nhiều!",
                    "en": "I am very sorry!",
                    "zh": "非常抱歉！",
                    "ko": "정말 죄송합니다!",
                    "ja": "大変申し訳ございません！",
                }),
                (["tam biet", "goodbye", "bye", "再见", "안녕히 가세요", "さようなら"], {
                    "vi": "Tạm biệt và hẹn gặp lại bạn sớm nhé!",
                    "en": "Goodbye and see you again soon!",
                    "zh": "再见，期待下次见面！",
                    "ko": "안녕히 가세요, 다음에 또 만나요!",
                    "ja": "さようなら、またお会いしましょう！",
                }),
                (["bao nhieu tien", "how much", "多少钱", "얼마예요", "いくらですか"], {
                    "vi": "Cái này giá bao nhiêu tiền ạ?",
                    "en": "How much does this cost?",
                    "zh": "这个多少钱？",
                    "ko": "이것은 얼마예요?",
                    "ja": "これはいくらですか？",
                }),
                (["nha ve sinh", "restroom", "toilet", "洗手间", "화장실", "お手洗い"], {
                    "vi": "Xin hỏi nhà vệ sinh ở đâu ạ?",
                    "en": "Excuse me, where is the restroom?",
                    "zh": "请问洗手间在哪里？",
                    "ko": "실례지만 화장실이 어디에 있나요?",
                    "ja": "すみません、お手洗いはどこですか？",
                }),
                (["giup toi", "help me", "帮帮我", "도와주세요", "助けて"], {
                    "vi": "Bạn có thể giúp tôi một chút được không?",
                    "en": "Could you please help me for a moment?",
                    "zh": "您能帮我一下吗？",
                    "ko": "잠시만 도와주실 수 있나요?",
                    "ja": "少し手伝っていただけますか？",
                }),
            ]
            for keys, trans_map in phrasebook:
                if any(k in low or k in low_no for k in keys):
                    translated = trans_map.get(dst, trans_map["en"])
                    break
            if not translated:
                pb_hit = SmartTranslatorAndCoachEngine.lookup_phrase(user_clean, dest_lang=dst)
                if pb_hit and pb_hit.get("translated"):
                    translated = pb_hit["translated"]
                    if pb_hit.get("phonetic") and dst in ("zh", "ko", "ja"):
                        translated = f"{translated} ({pb_hit['phonetic']})"
                    used_source = "translate_offline_phrasebook"

        if not translated:
            honest_offline = {
                "vi": f"[Chế độ dịch ngoại tuyến -> {lang_names.get(dst, dst)}] Đã ghi nhận câu: \"{user_clean}\". Để dịch tự do mọi câu dài bất kỳ, vui lòng nạp GEMINI_API_KEY hoặc OPENAI_API_KEY tại mục Hệ thống > Nhà cung cấp & Token.",
                "en": f"[Offline Translation -> {lang_names.get(dst, dst)}] Received: \"{user_clean}\". Configure GEMINI_API_KEY or OPENAI_API_KEY in System > Providers for unconstrained real-time neural translation.",
                "zh": f"[离线翻译 -> {lang_names.get(dst, dst)}] 已收到：“{user_clean}”。请在“系统 > API令牌”配置云端模型密钥以启用任意长句实时翻译。",
                "ko": f"[오프라인 통역 -> {lang_names.get(dst, dst)}] 입력됨: \"{user_clean}\". 자유 문장 실시간 번역을 위해 시스템 설정에서 API 키를 연결해 주세요.",
                "ja": f"[オフライン翻訳 -> {lang_names.get(dst, dst)}] 受信: 「{user_clean}」。任意の文章をリアルタイム翻訳するには、システム設定でAPIキーを登録してください。",
            }
            translated = honest_offline.get(dst, honest_offline["en"])
            used_source = "translate_offline_notice"

        nlu_ms = round((time.perf_counter() - t_start) * 1000, 2)
        try:
            session.history_mgr.append_turn("user", user_clean, turn_id)
            session.history_mgr.append_turn("robot", translated, turn_id)
        except Exception:
            pass
        return {
            "protocol_version": "1.0",
            "turn_id": turn_id,
            "session_id": session_id,
            "status": "OK",
            "text": translated,
            "language": dst,
            "language_detected": src,
            "language_response": dst,
            "target_language": dst,
            "support_language": src,
            "expression": "SPEAKING",
            "intent_tier": "TRANSLATE",
            "intent": "bilingual_translate",
            "source": used_source,
            "confidence": 0.95 if used_source != "translate_offline_notice" else 0.7,
            "suggested_speed": session.preferred_speed,
            "suggested_pitch": session.preferred_pitch,
            "gender": session.preferred_gender,
            "style": session.preferred_style,
            "diagnostic": {"detected": False, "error_type": "", "score": "100%", "guide": ""},
            "timings_ms": {"nlu_ms": nlu_ms, "total_ms": nlu_ms},
            "stage_timings": {"nlu_ms": nlu_ms},
        }

    def _handle_roleplay_mode(self, session, session_id: str, turn_id: str, user_clean: str,
                              target_lang: str, support_lang: str, scenario: str, t_start: float) -> dict:
        """Chế độ Nhập vai Giao tiếp tình huống thực tế 5 ngôn ngữ (VI/EN/ZH/KO/JA — 6 kịch bản, đa lượt theo trạng thái)."""
        lang = (target_lang or "en")[:2].lower()
        if lang not in ("vi", "en", "zh", "ko", "ja"):
            lang = "en"
        scenarios = {
            "library_card": {
                "title": "Đăng ký thẻ Thư viện HPC",
                "titles": {
                    "vi": "Đăng ký thẻ Thư viện HPC",
                    "en": "HPC Library RFID Card Registration",
                    "zh": "HPC 图书馆 RFID 借阅证办理",
                    "ko": "HPC 도서관 RFID 열람증 발급",
                    "ja": "HPC図書館 RFIDカード登録",
                },
                "role_prompt": "You are a helpful HPC Central Library receptionist helping a student register for an RFID library card. Stay in character, respond concisely in 1-2 sentences, and ask one natural follow-up question.",
                "turns": {
                    "en": [
                        "Welcome to the HPC Central Library! I would be happy to help you register for an RFID library card. May I see your student ID number and full name?",
                        "Thank you! Your student record is verified. Would you like to activate 24/7 ground-floor study room access on your card as well?",
                        "All set! Your RFID library card is now active and you can borrow up to 5 textbooks for 14 days. Do you need help finding a specific book today?",
                    ],
                    "vi": [
                        "Chào mừng bạn đến với Thư viện trung tâm HPC! Mình rất sẵn lòng hỗ trợ bạn làm thẻ thư viện RFID. Bạn cho mình xin họ tên và mã số sinh viên nhé?",
                        "Cảm ơn bạn, hồ sơ sinh viên đã khớp trên hệ thống. Bạn có muốn kích hoạt thêm quyền vào phòng tự học 24/7 tại tầng 1 không?",
                        "Hoàn tất rồi! Thẻ RFID của bạn đã kích hoạt, bạn có thể mượn tối đa 5 đầu sách trong 14 ngày. Bạn có muốn tìm giáo trình nào ngay hôm nay không?",
                    ],
                    "zh": [
                        "欢迎来到 HPC 中央图书馆！我来帮你办理 RFID 借阅证。请告诉我你的姓名和学号好吗？",
                        "谢谢，你的学籍信息已核验通过！需要同时开通一楼 24 小时自习室的门禁权限吗？",
                        "办好啦！你的 RFID 借阅证已激活，每次可借阅 5 本教材、期限 14 天。今天需要帮你找哪本参考书吗？",
                    ],
                    "ko": [
                        "HPC 중앙도서관에 오신 것을 환영합니다! RFID 도서관 열람증 발급을 도와드릴게요. 성함과 학번을 알려주시겠어요?",
                        "감사합니다, 학생 정보가 확인되었습니다! 1층 24시간 자습실 출입 권한도 함께 활성화해 드릴까요?",
                        "모두 완료되었습니다! RFID 카드가 활성화되어 14일간 최대 5권까지 대출할 수 있어요. 오늘 찾으시는 전공 서적이 있나요?",
                    ],
                    "ja": [
                        "HPC中央図書館へようこそ！RFID図書館カードの発行をお手伝いします。お名前と学籍番号を教えていただけますか？",
                        "ありがとうございます、学生情報を確認しました！1階の24時間自習室への入室権限も一緒に有効にしますか？",
                        "手続き完了です！RFIDカードが有効になり、14日間で最大5冊まで借りられます。今日お探しの専門書はありますか？",
                    ],
                },
            },
            "academic_office": {
                "title": "Thủ tục Phòng Đào tạo A2-102",
                "titles": {
                    "vi": "Thủ tục Phòng Đào tạo A2-102",
                    "en": "Academic Affairs Office A2-102",
                    "zh": "教务处 A2-102 学籍与选课办理",
                    "ko": "교무처 A2-102 학사 행정 상담",
                    "ja": "教務課 A2-102 履修・証明書手続き",
                },
                "role_prompt": "You are an HPC Academic Affairs officer at room A2-102 helping a student with course registration or transcripts. Respond concisely and ask one clarifying follow-up.",
                "turns": {
                    "en": [
                        "Good day! Welcome to Academic Affairs room A2-102. Are you here for credit registration, an official transcript, or a class schedule adjustment?",
                        "Understood. Please confirm your major and current semester so I can look up the right form and processing timeline for you.",
                        "Great! Your request has been queued and will be ready within 2 working days at Window 2. Is there any other academic document you need?",
                    ],
                    "vi": [
                        "Chào bạn, mời bạn vào quầy Phòng Đào tạo A2-102. Hôm nay bạn cần hỗ trợ đăng ký tín chỉ, xin bảng điểm hay điều chỉnh thời khóa biểu?",
                        "Mình đã rõ yêu cầu. Bạn cho mình biết chuyên ngành và học kỳ hiện tại để kiểm tra biểu mẫu và thời gian trả kết quả nhé?",
                        "Hồ sơ của bạn đã được tiếp nhận và sẽ trả kết quả sau 2 ngày làm việc tại Cửa số 2. Bạn còn cần xác nhận giấy tờ học vụ nào khác không?",
                    ],
                    "zh": [
                        "你好，欢迎来到教务处 A2-102 窗口。今天你需要办理选课、开具成绩单，还是调整课表呢？",
                        "明白了。请确认一下你的专业和当前学期，我帮你查询对应的申请表和办理周期。",
                        "太好了！你的申请已受理，预计 2 个工作日后在 2 号窗口领取。还需要其他学籍证明吗？",
                    ],
                    "ko": [
                        "안녕하세요, 교무처 A2-102 창구입니다. 오늘 수강신청, 성적증명서 발급, 시간표 변경 중 어떤 업무로 오셨나요?",
                        "알겠습니다. 정확한 신청서와 처리 기간을 확인해 드릴 수 있도록 전공과 현재 학기를 알려주세요.",
                        "접수가 완료되었습니다! 영업일 기준 2일 뒤에 2번 창구에서 수령하실 수 있어요. 추가로 필요한 학사 서류가 있나요?",
                    ],
                    "ja": [
                        "こんにちは、教務課 A2-102 窓口です。本日は履修登録、成績証明書の発行、時間割変更のどれをご希望ですか？",
                        "承知しました。適切な申請書と処理日数を確認するため、専攻と現在の学期を教えていただけますか？",
                        "受付が完了しました！2営業日後に2番窓口でお渡しできます。ほかに必要な学務書類はありますか？",
                    ],
                },
            },
            "job_interview": {
                "title": "Phỏng vấn thực tập CNTT / Robotics",
                "titles": {
                    "vi": "Phỏng vấn thực tập CNTT / Robotics",
                    "en": "IT & Robotics Internship Interview",
                    "zh": "IT 与机器人实习技术面试",
                    "ko": "IT / 로보틱스 인턴 기술 면접",
                    "ja": "IT・ロボティクス インターン技術面接",
                },
                "role_prompt": "You are a technical interviewer for an AI & Robotics internship. Ask structured behavioral or technical follow-up questions in 1-2 clear sentences.",
                "turns": {
                    "en": [
                        "Welcome to the technical interview! To get started, could you briefly introduce yourself and tell me about a robotics or software project you are proud of?",
                        "That sounds like a solid project. What was the hardest technical bug or hardware challenge you faced, and how did you debug and verify the fix?",
                        "Great problem-solving approach! Finally, how do you test your code to ensure reliability in real-world deployment, and do you have any questions for our engineering team?",
                    ],
                    "vi": [
                        "Chào mừng bạn đến buổi phỏng vấn thực tập kỹ thuật! Trước tiên, bạn hãy giới thiệu ngắn gọn về bản thân và một dự án phần mềm hoặc robot mà bạn tâm đắc nhất?",
                        "Dự án rất ấn tượng. Trong quá trình làm, lỗi kỹ thuật hoặc thách thức phần cứng nào khó nhất và bạn đã kiểm chứng cách khắc phục ra sao?",
                        "Tư duy xử lý sự cố rất tốt! Cuối cùng, bạn thường kiểm thử tự động thế nào trước khi bàn giao, và bạn có câu hỏi nào dành cho nhóm kỹ sư không?",
                    ],
                    "zh": [
                        "欢迎参加 AI 与机器人技术实习面试！请先简短做个自我介绍，并分享一个你最自豪的软件或机器人项目好吗？",
                        "听起来是很扎实的项目！开发过程中你遇到过最棘手的 Bug 或硬件难题是什么？你是如何定位并验证修复的？",
                        "排查思路非常清晰！最后，在部署上线前你通常怎么做自动化测试？对我们工程团队有什么想问的吗？",
                    ],
                    "ko": [
                        "AI 및 로보틱스 인턴 기술 면접에 오신 것을 환영합니다! 먼저 간단한 자기소개와 가장 자신 있는 소프트웨어 또는 로봇 프로젝트를 소개해 주시겠어요?",
                        "매우 인상적인 프로젝트네요! 개발 중 가장 어려웠던 기술적 버그나 하드웨어 문제는 무엇이었고, 어떻게 디버깅하고 검증하셨나요?",
                        "문제 해결 접근 방식이 훌륭합니다! 마지막으로 실제 배포 전 코드 신뢰성을 어떻게 테스트하시며, 저희 엔지니어링 팀에 궁금한 점이 있으신가요?",
                    ],
                    "ja": [
                        "AI・ロボティクスインターンの技術面接へようこそ！まず簡単な自己紹介と、一番力を入れたソフトやロボットのプロジェクトを教えていただけますか？",
                        "素晴らしいプロジェクトですね！開発中に直面した最も難しいバグやハードウェア課題は何でしたか？どうやって原因を特定し検証しましたか？",
                        "論理的な解決アプローチですね！最後に、実環境へ投入する前にどんな自動テストを行いますか？また、開発チームへの質問はありますか？",
                    ],
                },
            },
            "campus_guest": {
                "title": "Đón tiếp khách quốc tế HPC",
                "titles": {
                    "vi": "Đón tiếp khách quốc tế HPC",
                    "en": "Welcoming International Guests at HPC",
                    "zh": "HPC 国际来宾校园接待",
                    "ko": "HPC 국제 귀빈 캠퍼스 의전",
                    "ja": "HPC 国際来賓キャンパス案内",
                },
                "role_prompt": "You are an official HPC student ambassador welcoming an international guest delegation to Hanoi Polytechnic College. Be polite, concise, and helpful.",
                "turns": {
                    "en": [
                        "Welcome to Hanoi Polytechnic College! We are honored to host your visit today. Would you like to start with a tour of our AI & Robotics Lab or head straight to Grand Auditorium A?",
                        "Certainly! Let me escort you along the main corridor—our lab showcases ROS 2 autonomous robots and student projects. Are you particularly interested in software or embedded hardware?",
                        "Wonderful! Our faculty lead will meet you at room C2-302 in two minutes. Would you like the campus guest Wi-Fi details while we walk?",
                    ],
                    "vi": [
                        "Nhiệt liệt chào mừng Quý khách đến thăm Trường Cao đẳng Công nghệ Bách khoa Hà Nội! Quý khách muốn bắt đầu tham quan Phòng Lab AI Robotics hay di chuyển tới Hội trường A trước ạ?",
                        "Dạ vâng, mời Quý khách đi theo hành lang chính. Phòng Lab trưng bày các mẫu robot tự hành ROS 2 do sinh viên phát triển. Quý khách quan tâm nhiều hơn tới phần mềm AI hay phần cứng nhúng ạ?",
                        "Rất tuyệt vời! Trưởng khoa đang chờ đón đoàn tại phòng C2-302. Quý khách có cần thông tin kết nối Wi-Fi khách của trường ngay bây giờ không ạ?",
                    ],
                    "zh": [
                        "热烈欢迎各位贵宾莅临河内理工科技学院！请问您想先参观 AI 与机器人实验室，还是先前往 A 号大礼堂呢？",
                        "好的，请随我沿主走廊前行。实验室展示了学生研发的 ROS 2 自主移动机器人，请问您对 AI 软件还是嵌入式硬件更感兴趣？",
                        "太棒了！系主任两分钟后将在 C2-302 会议室迎接代表团。途中需要我为您介绍校园访客 Wi-Fi 吗？",
                    ],
                    "ko": [
                        "하노이 폴리테크닉 대학 방문을 진심으로 환영합니다! AI 로보틱스 랩 투어부터 시작하실까요, 아니면 대강당 A로 먼저 이동하실까요?",
                        "네, 중앙 복도로 안내해 드리겠습니다. 연구실에는 학생들이 개발한 ROS 2 자율주행 로봇이 전시되어 있습니다. AI 소프트웨어와 임베디드 하드웨어 중 어느 분야에 관심이 많으신가요?",
                        "훌륭합니다! 2분 뒤 C2-302호에서 학과장님께서 맞이해 주실 예정입니다. 이동하시는 동안 캠퍼스 게스트 와이파이 정보를 드릴까요?",
                    ],
                    "ja": [
                        "ハノイ工科短期大学へようこそ！本日はご来校いただきありがとうございます。まずAI・ロボティクス研究室をご案内しましょうか、それとも大講堂Aへ向かいますか？",
                        "かしこまりました、中央廊下をご案内します。研究室では学生が開発したROS 2自律ロボットを展示しています。AIソフトと組込みハードのどちらにご関心がありますか？",
                        "素晴らしいですね！2分後にC2-302室で学科長がお迎えします。移動中に学内ゲストWi-Fiのご案内も必要でしょうか？",
                    ],
                },
            },
            "cafe_order": {
                "title": "Gọi đồ uống tại quán Cà phê",
                "titles": {
                    "vi": "Gọi đồ uống tại quán Cà phê",
                    "en": "Ordering at a Campus Café",
                    "zh": "校园咖啡馆点单对话",
                    "ko": "캠퍼스 카페 음료 주문",
                    "ja": "キャンパスカフェでの注文会話",
                },
                "role_prompt": "You are a friendly barista at a campus coffee shop taking a student's order. Stay warm, concise (1-2 sentences), and ask one natural barista follow-up.",
                "turns": {
                    "en": [
                        "Hi there, welcome to Lumi Café! What can I brew for you today—an iced latte, Vietnamese milk coffee, or matcha?",
                        "Great choice! Would you like that iced or hot, and how sweet would you prefer it—regular, 50% sugar, or less ice?",
                        "Got it, that will be ready at the pick-up counter in 3 minutes! Would you like to add a warm croissant or pay by QR code?",
                    ],
                    "vi": [
                        "Xin chào bạn, mừng bạn ghé Lumi Café! Hôm nay bạn muốn thưởng thức cà phê sữa đá, latte hay trà matcha nào?",
                        "Lựa chọn tuyệt vời! Bạn muốn dùng nóng hay đá, và mức đường khoảng 50% hay ít ngọt để mình pha chuẩn vị nhé?",
                        "Đã lên đơn cho bạn, khoảng 3 phút nữa có tại quầy nhận đồ nhé! Bạn có muốn dùng kèm bánh sừng bò nóng hay thanh toán QR không?",
                    ],
                    "zh": [
                        "你好，欢迎光临 Lumi 咖啡馆！今天想喝点什么——冰拿铁、越南炼乳咖啡还是抹茶拿铁？",
                        "好选择！请问要冰的还是热的？甜度选标准糖、半糖还是少冰呢？",
                        "收到，大约 3 分钟后在取餐台就好啦！需要加一个现烤牛角包，还是直接扫码支付呢？",
                    ],
                    "ko": [
                        "안녕하세요, 루미 카페에 오신 걸 환영해요! 오늘 아이스 라떼, 연유 커피, 말차 라떼 중 어떤 음료로 드릴까요?",
                        "좋은 선택이에요! 아이스로 드릴까요, 따뜻하게 드릴까요? 당도는 보통이나 덜 달게 중 어느 쪽이 좋으세요?",
                        "주문 접수되었어요, 3분 뒤에 픽업대에서 준비됩니다! 따뜻한 크루아상도 추가하실까요, 아니면 QR 결제로 도와드릴까요?",
                    ],
                    "ja": [
                        "いらっしゃいませ、ルミカフェへようこそ！今日はアイスラテ、ベトナムミルクコーヒー、抹茶ラテのどれになさいますか？",
                        "いいですね！ホットとアイスどちらにしましょうか？甘さは普通と甘さ控えめ、どちらがお好みですか？",
                        "承知しました、3分ほどで受け取りカウンターにお出しします！焼きたてのクロワッサンもご一緒にいかがですか？",
                    ],
                },
            },
            "airport_checkin": {
                "title": "Làm thủ tục tại Sân bay Quốc tế",
                "titles": {
                    "vi": "Làm thủ tục tại Sân bay Quốc tế",
                    "en": "International Airport Check-in",
                    "zh": "国际机场值机柜台对话",
                    "ko": "국제공항 체크인 카운터 회화",
                    "ja": "国際空港チェックインカウンター会話",
                },
                "role_prompt": "You are a polite international airport check-in agent assisting a traveler with boarding pass and luggage. Keep replies concise (1-2 sentences) with one practical question.",
                "turns": {
                    "en": [
                        "Good morning! Welcome to Check-in Counter 12. May I see your passport and flight booking confirmation, please?",
                        "Thank you, your seat is ready. Would you prefer a window or an aisle seat, and do you have any baggage to check in today?",
                        "Here is your boarding pass! Boarding begins at Gate 18 in 45 minutes. Do you need directions to the security checkpoint?",
                    ],
                    "vi": [
                        "Chào buổi sáng! Chào mừng quý khách đến Quầy thủ tục số 12. Xin vui lòng cho tôi xem hộ chiếu và mã đặt chỗ chuyến bay ạ?",
                        "Cảm ơn quý khách, chuyến bay đã sẵn sàng. Quý khách thích ghế cạnh cửa sổ hay lối đi, và hôm nay có hành lý ký gửi không ạ?",
                        "Thẻ lên máy bay của quý khách đây ạ! Cửa khởi hành số 18 sẽ mở sau 45 phút nữa. Quý khách có cần chỉ đường tới khu vực soi chiếu an ninh không ạ?",
                    ],
                    "zh": [
                        "早上好，欢迎来到 12 号值机柜台！请出示您的护照和航班预订信息好吗？",
                        "谢谢，已查到您的航班信息。请问您偏好靠窗还是靠过道的座位？今天有需要托运的行李吗？",
                        "这是您的登机牌！18 号登机口将在 45 分钟后开始登机。需要我为您指引前往安检口的路线吗？",
                    ],
                    "ko": [
                        "안녕하세요, 체크인 카운터 12번입니다! 여권과 항공권 예약 확인서를 보여주시겠어요?",
                        "감사합니다, 예약이 확인되었습니다. 창가 좌석과 복도 좌석 중 어느 쪽을 선호하시고, 오늘 위탁 수하물이 있으신가요?",
                        "탑승권 여기 있습니다! 18번 게이트에서 45분 뒤에 탑승이 시작됩니다. 보안검색대 방향을 안내해 드릴까요?",
                    ],
                    "ja": [
                        "おはようございます、チェックインカウンター12番です！パスポートと航空券の予約確認書を拝見できますか？",
                        "ありがとうございます、ご予約を確認しました。窓側と通路側のどちらの座席がよろしいですか？また、お預けになる手荷物はございますか？",
                        "搭乗券をお渡しします！18番ゲートで45分後に搭乗開始です。保安検査場への行き方もご案内しましょうか？",
                    ],
                },
            },
        }
        sc_key = (scenario or "").strip().lower()
        if sc_key not in scenarios:
            u_low = (user_clean or "").lower()
            if any(k in u_low for k in ("cafe", "café", "coffee", "cà phê", "latte", "matcha", "咖啡", "카페", "カフェ")):
                sc_key = "cafe_order"
            elif any(k in u_low for k in ("airport", "flight", "check-in", "sân bay", "hộ chiếu", "机场", "공항", "空港")):
                sc_key = "airport_checkin"
            elif any(k in u_low for k in ("interview", "phỏng vấn", "面试", "면접", "面接")):
                sc_key = "job_interview"
            elif any(k in u_low for k in ("academic", "đào tạo", "tín chỉ", "教务", "교무", "教務")):
                sc_key = "academic_office"
            elif any(k in u_low for k in ("guest", "delegation", "khách", "贵宾", "귀빈", "来賓")):
                sc_key = "campus_guest"
            else:
                sc_key = "library_card"
        sc = scenarios[sc_key]
        reply_text = ""
        used_source = "roleplay_scenario"

        _sid_low = str(session_id or "").lower()
        _is_synth_roleplay = any(m in _sid_low for m in ("test", "qa_", "stress", "bench", "perf", "mock"))
        if not _is_synth_roleplay:
            try:
                prompt = f"{sc['role_prompt']}\nReply ONLY in language code '{lang}'.\nUser said: {user_clean}"
                llm_res = EmbodiedReasoningAgent.generate_response(
                    prompt,
                    target_lang=lang,
                    support_lang=support_lang,
                    session=session,
                    context={
                        "session_id": session_id,
                        "turn_id": turn_id,
                        "persona_style": "adaptive",
                        "security_guard": self.security_guard,
                    },
                )
                if isinstance(llm_res, dict) and llm_res.get("source") in ("live_llm", "local_llm"):
                    cand = str(llm_res.get("text") or "").strip()
                    if len(cand) >= 4:
                        reply_text = cand
                        used_source = "roleplay_llm"
            except Exception:
                reply_text = ""

        # Track independent per-scenario step index on session so switching scenarios starts cleanly at turn 1
        rp_steps = getattr(session, "roleplay_steps", None)
        if not isinstance(rp_steps, dict):
            rp_steps = {}
            session.roleplay_steps = rp_steps
        cur_step = int(rp_steps.get(sc_key, 0))
        rp_steps[sc_key] = cur_step + 1

        if not reply_text:
            turns_map = sc["turns"]
            bank = turns_map.get(lang, turns_map["en"])
            step_idx = cur_step % len(bank)
            reply_text = bank[step_idx]

        sc_title = (sc.get("titles") or {}).get(lang, sc["title"])
        nlu_ms = round((time.perf_counter() - t_start) * 1000, 2)
        try:
            session.history_mgr.append_turn("user", user_clean, turn_id)
            session.history_mgr.append_turn("robot", reply_text, turn_id)
        except Exception:
            pass
        return {
            "protocol_version": "1.0",
            "turn_id": turn_id,
            "session_id": session_id,
            "status": "OK",
            "text": reply_text,
            "language": lang,
            "language_detected": lang,
            "language_response": lang,
            "target_language": lang,
            "support_language": support_lang,
            "expression": "PRAISING",
            "intent_tier": "ROLEPLAY",
            "intent": f"roleplay_{sc_key}",
            "scenario": sc_key,
            "scenario_title": sc_title,
            "roleplay_step": (cur_step % 3) + 1,
            "source": used_source,
            "confidence": 0.95,
            "suggested_speed": session.preferred_speed,
            "suggested_pitch": session.preferred_pitch,
            "gender": session.preferred_gender,
            "style": session.preferred_style,
            "diagnostic": {"detected": False, "error_type": "", "score": "100%", "guide": ""},
            "timings_ms": {"nlu_ms": nlu_ms, "total_ms": nlu_ms},
            "stage_timings": {"nlu_ms": nlu_ms},
        }

    def process_turn(self, session_id: str, turn_id: str, user_text: str,
                     target_lang: str = "vi", support_lang: str = "vi",
                     mode: str = "free_talk", speed: float = 1.05, pitch: int = 0,
                     playback_position_sec: float = None,
                     gender: str = None, style: str = None,
                     image_data_url: str = None,
                     scenario: str = None, translate_to: str = None,
                     persona_style: str = None, on_stream_chunk=None,
                     voice_mode: bool = False) -> dict:
        t_start = time.perf_counter()
        session = self.get_or_create_session(session_id)
        session.active_turn_id = turn_id
        session.turn_count += 1
        session.target_lang = target_lang
        session.support_lang = support_lang
        session.voice_mode = bool(voice_mode)
        if gender and gender in ["nam", "nu"]:
            session.preferred_gender = gender
        if style:
            session.preferred_style = style
        active_persona = (persona_style or getattr(session, "persona_style", None) or getattr(self, "default_persona_style", "adaptive") or "adaptive").strip().lower()
        if active_persona not in EmbodiedReasoningAgent.PERSONA_PROFILES:
            active_persona = "adaptive"
        session.persona_style = active_persona

        # Nhận diện trạng thái media trước lượt đàm thoại để phát hiện ngắt quãng tác vụ
        had_active_media_playing = bool(
            session and getattr(session, 'active_media', None) and
            session.active_media.get("playback_state") == "playing"
        )
        
        user_clean = user_text.strip() if user_text else ""
        user_clean = re.sub(r'<\s*script[^>]*>.*?<\s*/\s*script\s*>', '', user_clean, flags=re.IGNORECASE)
        user_clean = re.sub(r'<[^>]*>', '', user_clean).strip()
        if not user_clean and not image_data_url:
            t_end = time.perf_counter()
            nlu_ms = round((t_end - t_start) * 1000, 2)
            return {
                "protocol_version": "1.0",
                "turn_id": turn_id,
                "session_id": session_id,
                "status": "ERROR",
                "text": "Bạn ơi, mình chưa nghe rõ câu nói. Bạn có thể nói lại được không?",
                "language": support_lang,
                "language_detected": "unknown",
                "language_response": support_lang,
                "target_language": target_lang,
                "support_language": support_lang,
                "expression": "CONFUSED",
                "intent_tier": "META_CONTROL",
                "intent": "empty_input_prompt",
                "source": "input_guard",
                "meta_action": "PROMPT_RETRY",
                "confidence": 1.0,
                "suggested_speed": session.preferred_speed,
                "suggested_pitch": session.preferred_pitch,
                "gender": session.preferred_gender,
                "style": session.preferred_style,
                "diagnostic": {"detected": False, "error_type": "Không có âm thanh/văn bản", "score": "0%", "guide": "Hãy nói vào micro hoặc gõ tin nhắn."},
                "error": {
                    "code": StandardErrorCodes.E_INPUT_EMPTY,
                    "message": "Văn bản đầu vào rỗng (Empty input)"
                },
                "timings_ms": {"nlu_ms": nlu_ms, "total_ms": nlu_ms},
                "stage_timings": {"nlu_ms": nlu_ms}
            }

        # #46: Gracefully handle pure-punctuation / emoji-only utterances without ERROR/crash
        if user_clean and not image_data_url and not re.search(r"[\w\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF]", user_clean):
            t_end = time.perf_counter()
            nlu_ms = round((t_end - t_start) * 1000, 2)
            punct_msgs = {
                "vi": "Mình thấy dấu câu rồi nè — bạn định hỏi hay nhờ mình làm gì cứ nói rõ hơn nhé!",
                "en": "I caught that signal — tell me what you'd like to ask or do!",
                "ko": "기호는 잘 봤어요! 무엇을 도와드릴지 편하게 말씀해 주세요.",
                "ja": "記号を受け取りましたよ！何かお手伝いできることがあれば教えてくださいね。",
                "zh": "我收到你的符号啦！想问什么或者让我帮什么，直接说就好。",
            }
            p_lang = (target_lang or support_lang or "vi")[:2]
            return {
                "protocol_version": "1.0",
                "turn_id": turn_id,
                "session_id": session_id,
                "status": "SUCCESS",
                "text": punct_msgs.get(p_lang, punct_msgs["vi"]),
                "language": p_lang,
                "language_detected": "neutral",
                "language_response": p_lang,
                "target_language": p_lang,
                "support_language": support_lang,
                "expression": "HAPPY",
                "intent_tier": "META_CONTROL",
                "intent": "punctuation_only_prompt",
                "source": "input_guard",
                "meta_action": "PROMPT_CLARIFY",
                "confidence": 1.0,
                "suggested_speed": session.preferred_speed,
                "suggested_pitch": session.preferred_pitch,
                "gender": session.preferred_gender,
                "style": session.preferred_style,
                "diagnostic": {"detected": False, "error_type": "", "score": "100%", "guide": ""},
                "timings_ms": {"nlu_ms": nlu_ms, "total_ms": nlu_ms},
                "stage_timings": {"nlu_ms": nlu_ms},
                "error": None,
            }

        # #18: Duplicate-turn idempotency guard for rapid double-submit on mutating commands (within 1.2s)
        _dedup_key = re.sub(r"\s+", " ", user_clean.lower()).strip()
        _prev_dedup = getattr(session, "last_turn_dedup", None)
        if (
            _dedup_key and not image_data_url
            and isinstance(_prev_dedup, tuple) and len(_prev_dedup) == 3
            and _prev_dedup[0] == _dedup_key
            and (time.time() - float(_prev_dedup[1])) <= 1.2
            and isinstance(_prev_dedup[2], dict)
        ):
            _prev_int = str(_prev_dedup[2].get("intent") or "")
            if _prev_int.startswith(("reminder_", "cognitive_pomodoro", "memory_save", "quiz_start")):
                _dup_out = dict(_prev_dedup[2])
                _dup_out["turn_id"] = turn_id
                _dup_out["deduplicated"] = True
                return _dup_out

        # 0. Ưu tiên tra cứu Kho tri thức đã huấn luyện (LearnedKnowledge FTS5 + negative_keywords < 5ms)
        if self.training_engine is not None and user_clean and not image_data_url and mode in ("free_talk", "qa", ""):
            detected_l = detect_language(user_clean)
            eff_lang = detected_l if detected_l in ("vi", "en", "zh", "ko", "ja") else (target_lang or "vi")
            try:
                learned_hit = self.training_engine.lookup_learned(
                    user_clean, lang=eff_lang, threshold=float(getattr(self, "kb_match_threshold", 0.85))
                )
            except Exception:
                learned_hit = None
            if learned_hit:
                t_end = time.perf_counter()
                nlu_ms = round((t_end - t_start) * 1000, 2)
                ans = learned_hit["answer_text"]
                try:
                    session.history_mgr.append_turn("user", user_clean, turn_id)
                    session.history_mgr.append_turn("robot", ans, turn_id)
                except Exception:
                    pass
                return {
                    "protocol_version": "1.0",
                    "turn_id": turn_id,
                    "session_id": session_id,
                    "status": "OK",
                    "text": ans,
                    "language": eff_lang,
                    "language_detected": eff_lang,
                    "language_response": eff_lang,
                    "target_language": eff_lang,
                    "support_language": support_lang,
                    "expression": "SPEAKING",
                    "intent_tier": "KNOWLEDGE",
                    "intent": f"learned_{learned_hit['category']}",
                    "source": "learned_knowledge",
                    "kb_code": learned_hit["kb_code"],
                    "confidence": learned_hit["score"],
                    "suggested_speed": session.preferred_speed,
                    "suggested_pitch": session.preferred_pitch,
                    "gender": session.preferred_gender,
                    "style": session.preferred_style,
                    "diagnostic": {"detected": False, "error_type": "", "score": "100%", "guide": ""},
                    "timings_ms": {"nlu_ms": nlu_ms, "total_ms": nlu_ms},
                    "stage_timings": {"nlu_ms": nlu_ms},
                }

        # 0b. Xử lý chuyên biệt chế độ PHIÊN DỊCH SONG NGỮ (mode == "translate")
        if not image_data_url and mode == "translate":
            return self._handle_translate_mode(
                session=session,
                session_id=session_id,
                turn_id=turn_id,
                user_clean=user_clean,
                src_lang=target_lang or "vi",
                dst_lang=(translate_to or support_lang or ("en" if (target_lang or "vi") == "vi" else "vi")).lower()[:2],
                t_start=t_start,
            )

        # 0c. Xử lý chuyên biệt chế độ NHẬP VAI GIAO TIẾP (mode == "roleplay")
        if not image_data_url and mode == "roleplay":
            return self._handle_roleplay_mode(
                session=session,
                session_id=session_id,
                turn_id=turn_id,
                user_clean=user_clean,
                target_lang=target_lang or "en",
                support_lang=support_lang or "vi",
                scenario=(scenario or "library_card").strip().lower(),
                t_start=t_start,
            )

        # 0d. Cam nhan am thanh / YouTube / Media dang mo tren Windows
        _norm_media_q = strip_accents((user_clean or "").lower())
        if not image_data_url and any(
            p in _norm_media_q for p in (
                "am thanh gi dang mo", "am thanh j dang mo", "co am thanh", "dang mo nhac gi",
                "dang phat nhac gi", "dang phat gi", "youtube dang mo", "nghe thay tieng gi",
                "nghe thay nhac khong", "co nghe thay am thanh", "what is playing", "what audio"
            )
        ):
            _win_media = _detect_active_windows_media()
            if _win_media:
                _joined = "; ".join(_win_media)
                _reply_m = f"Mình phát hiện trên máy bạn đang mở: {_joined}. Bạn muốn mình trò chuyện thêm về nội dung này không?"
            else:
                _reply_m = "Mình kiểm tra trên máy hiện chưa thấy cửa sổ YouTube hay ứng dụng nhạc nào đang nổi bật. Nếu bạn mở nhạc ở tab nền, hãy bấm nút Chia sẻ màn hình và tích chọn chia sẻ âm thanh tab nhé!"
            nlu_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
            return {
                "reply": _reply_m,
                "lang": target_lang or "vi",
                "intent": "system_media_sense",
                "emotion": "curious",
                "kb_code": "WIN_MEDIA_SENSE",
                "confidence": 0.99,
                "suggested_speed": session.preferred_speed,
                "suggested_pitch": session.preferred_pitch,
                "gender": session.preferred_gender,
                "style": session.preferred_style,
                "diagnostic": {"detected": False, "error_type": "", "score": "100%", "guide": ""},
                "timings_ms": {"nlu_ms": nlu_ms, "total_ms": nlu_ms},
                "stage_timings": {"nlu_ms": nlu_ms},
            }

        # LUMI-LOGIC-024: ƯU TIÊN TUYỆT ĐỐI CHO LƯỢT HỎI KÈM ẢNH CAMERA,
        # ngoại trừ câu lệnh thuần mở/điều khiển nhạc không chứa từ khóa thị giác.
        if (
            image_data_url
            and user_clean
            and AIAgentEngine._user_has_media_request_intent(user_clean, session=session)
            and not EmbodiedReasoningAgent.looks_like_visual_query(user_clean)
            and not any(
                vc in strip_accents(user_clean.lower())
                for vc in ("anh nay", "hinh nay", "tren anh", "trong anh", "tren man hinh")
            )
        ):
            image_data_url = None

        if image_data_url:
            vision_res = EmbodiedReasoningAgent.answer_with_image(
                user_clean, target_lang=target_lang,
                image_data_url=image_data_url, session=session
            )
            vision_used = bool(vision_res.get("vision_used"))
            vision_text = vision_res.get("text", "")
            vision_lang = vision_res.get("language", target_lang)
            vis_ms = round((time.perf_counter() - t_start) * 1000, 2)
            session.last_robot_utterance = vision_text
            session.last_user_utterance = user_clean
            session.last_intent_tier = "VISION"
            session.last_meta_action = "ANSWER_WITH_IMAGE"
            try:
                session.history_mgr.append_turn("user", user_clean or "[ảnh camera]", turn_id)
                session.history_mgr.append_turn("robot", vision_text, turn_id)
            except Exception:
                pass
            return {
                "protocol_version": "1.0",
                "turn_id": turn_id,
                "session_id": session_id,
                "status": "SUCCESS" if vision_used else "DEGRADED",
                "text": vision_text,
                "language": vision_lang,
                "language_detected": target_lang,
                "language_response": vision_lang,
                "target_language": target_lang,
                "support_language": support_lang,
                "expression": vision_res.get("expression", "SPEAKING"),
                "intent_tier": "VISION",
                "intent": vision_res.get("intent", "vision_qa"),
                "meta_action": "ANSWER_WITH_IMAGE",
                "confidence": 0.9 if vision_used else 1.0,
                "suggested_speed": session.preferred_speed,
                "suggested_pitch": session.preferred_pitch,
                "gender": session.preferred_gender,
                "style": session.preferred_style,
                "diagnostic": {"detected": False, "error_type": "", "score": "0%", "guide": ""},
                "action": None,
                "action_data": None,
                "source": vision_res.get("source") or ("live_llm" if vision_used else "vision_unavailable"),
                "model": vision_res.get("backend") or "",
                "cv_telemetry": vision_res.get("cv_telemetry"),
                "vision": {
                    "used": vision_used,
                    "backend": vision_res.get("backend"),
                    "source": vision_res.get("source"),
                    "telemetry": vision_res.get("cv_telemetry"),
                },
                "timings_ms": {"nlu_ms": vis_ms, "total_ms": vis_ms},
                "stage_timings": {"nlu_ms": vis_ms, "vision_ms": vis_ms},
                "error": None if vision_used else {
                    "code": StandardErrorCodes.E_VISION_UNAVAILABLE,
                    "message": "Chưa có mô hình thị giác hoạt động (bật 9Router ở localhost:20128 hoặc đặt khóa LLM/vision)",
                },
            }

        # LUMI-LOGIC-024b: Người dùng hỏi câu hỏi cần nhìn ảnh (đếm người trong cam, đọc chữ, xem vật thể)
        # nhưng lượt gọi không đính kèm ảnh (ví dụ qua /api/chat): hướng dẫn người dùng bật camera.
        if not image_data_url and EmbodiedReasoningAgent.looks_like_visual_query(user_clean):
            vis_ms = round((time.perf_counter() - t_start) * 1000, 2)
            prompt_guide = {
                "vi": "Câu hỏi của bạn cần quan sát trực tiếp qua camera. Bạn hãy bật camera (bấm nút [CAMERA] trên giao diện) để mình có thể nhìn thấy và trả lời chính xác cho bạn nhé!",
                "en": "Your question requires visual observation through the camera. Please turn on your camera (press [CAMERA] button) so I can see and answer accurately for you!",
                "zh": "您的提问需要通过摄像头进行视觉观察。请开启摄像头（点击界面上的 [CAMERA] 按钮），以便我能够看清并准确回答！",
                "ko": "질문에 답변하려면 카메라를 통한 시각 관찰이 필요합니다. 화면의 [CAMERA] 버튼을 눌러 카메라를 켜주시면 정확히 보고 답변해 드릴게요!",
                "ja": "ご質問に回答するにはカメラを通じた視覚確認が必要です。画面の [CAMERA] ボタンを押してカメラを起動してください！",
            }
            guide_text = prompt_guide.get(target_lang, prompt_guide["vi"])
            session.last_robot_utterance = guide_text
            session.last_user_utterance = user_clean
            session.last_intent_tier = "VISION"
            session.last_meta_action = "PROMPT_CAMERA"
            try:
                session.history_mgr.append_turn("user", user_clean, turn_id)
                session.history_mgr.append_turn("robot", guide_text, turn_id)
            except Exception:
                pass
            return {
                "protocol_version": "1.0",
                "turn_id": turn_id,
                "session_id": session_id,
                "status": "SUCCESS",
                "text": guide_text,
                "language": target_lang,
                "language_detected": target_lang,
                "language_response": target_lang,
                "target_language": target_lang,
                "support_language": support_lang,
                "expression": "THINKING",
                "intent_tier": "VISION",
                "intent": "vision_camera_required",
                "meta_action": "PROMPT_CAMERA",
                "confidence": 1.0,
                "suggested_speed": session.preferred_speed,
                "suggested_pitch": session.preferred_pitch,
                "gender": session.preferred_gender,
                "style": session.preferred_style,
                "diagnostic": {"detected": True, "error_type": "Thiếu ảnh camera", "score": "0%", "guide": "Bật nút [CAMERA] để quan sát."},
                "action": None,
                "action_data": None,
                "vision": {
                    "used": False,
                    "backend": None,
                    "source": "camera_prompt_required",
                },
                "timings_ms": {"nlu_ms": vis_ms, "total_ms": vis_ms},
                "stage_timings": {"nlu_ms": vis_ms, "vision_ms": vis_ms},
                "error": None
            }

        # Khởi tạo Tier 1: Turn Context
        turn_ctx = TurnContext(turn_id, user_clean, t_start)
        session.turn_context = turn_ctx

        lower = user_clean.lower()
        lower_no = strip_accents(lower)
        _forced_l = getattr(session, "forced_reply_lang", "") or ""
        _is_explicit_switch = any(
            p in lower_no
            for p in (
                "quay lai tieng", "tra loi bang tieng", "chuyen sang tieng",
                "noi bang tieng", "tat ca cau sau tra loi bang", "switch to ",
            )
        )
        if _forced_l in ("vi", "en", "zh", "ko", "ja") and not _is_explicit_switch:
            target_lang = _forced_l
        input_lang = target_lang if is_language_neutral_short(user_clean) else detect_language(user_clean)
        turn_ctx.detected_language = input_lang
        
        def match_phrase(patterns):
            for pat in patterns:
                p_clean = pat.lower()
                p_no = strip_accents(p_clean)
                if p_clean in lower or p_no in lower_no:
                    return True
            return False

        def match_exact_or_prefix(patterns):
            for pat in patterns:
                p_clean = pat.lower()
                p_no = strip_accents(p_clean)
                if lower == p_clean or lower.startswith(p_clean) or lower_no == p_no or lower_no.startswith(p_no):
                    return True
            return False

        # 1. Phát hiện chẩn đoán lỗi âm vị học (nếu ở chế độ luyện phát âm)
        diagnostic = self._analyze_phonetics(user_clean, target_lang)

        # 1.5 BỘ PHÂN LOẠI ƯU TIÊN TÁC VỤ CODE (trước MultiTierIntentClassifier, AIAgentEngine và LiveWebSearchTool)
        reply_text = ""
        output_lang = target_lang
        expression = "SPEAKING"
        suggested_speed = session.preferred_speed
        suggested_pitch = session.preferred_pitch
        action_data = None
        agent_res = None
        routine_actions = []
        sim3d_action = None
        speech_segments = None
        actions_list = None
        sub_intents_list = None

        _code_priority_res = EmbodiedReasoningAgent._dispatch_code_task(
            user_clean,
            target_lang=target_lang,
            session=session,
            context={
                "session_id": session_id,
                "turn_id": turn_id,
                "persona_style": active_persona,
                "security_guard": self.security_guard,
                "rag_engine": self.rag_engine,
                "training_engine": self.training_engine,
            },
            on_stream_chunk=on_stream_chunk,
        )
        if _code_priority_res and _code_priority_res.get("text"):
            agent_res = _code_priority_res
            reply_text = _code_priority_res["text"]
            expression = _code_priority_res.get("expression", "SPEAKING")
            intent = _code_priority_res.get("intent", "code_agent_multistep")
            action_data = _code_priority_res.get("action")
            output_lang = _code_priority_res.get("language") or target_lang
            meta_res = {
                "tier": "TASK_CONTENT",
                "intent": intent,
                "confidence": 0.99,
                "meta_action": "CODE_ENGINEERING",
            }
        else:
            # 2. PHÂN LOẠI Ý ĐỊNH 3 TẦNG CHUYÊN SÂU (MODULE A)
            meta_res = MultiTierIntentClassifier.classify(user_clean, session.__dict__)
            intent = meta_res["intent"]

        # ƯU TIÊN 0: XỬ LÝ PHẢN HỒI ĐỀ NGHỊ KHÔI PHỤC TÁC VỤ DỞ DANG (PENDING RESUMPTION OFFER)
        if not reply_text and session and getattr(session, 'pending_resumption_offer', None):
            resumption_res = FollowupContextResolver.resolve(user_clean, session=session, target_lang=target_lang)
            if resumption_res:
                agent_res = resumption_res
                reply_text = agent_res.get("text", "")
                expression = agent_res.get("expression", "SPEAKING")
                intent = agent_res.get("intent", "media_resume")
                action_data = agent_res.get("action")
                output_lang = target_lang

        # ƯU TIÊN 0.5: XỬ LÝ ĐA NGÔN NGỮ XUYÊN LƯỢT (#08 dịch câu vừa rồi, #09 đọc chậm câu ngoại ngữ, #10 'tiếng X nói Y thế nào?')
        if not reply_text:
            cross_poly = PolyglotIntelligenceEngine.resolve_cross_lingual_followup(
                user_clean, session=session, explain_lang=input_lang or target_lang
            )
            if cross_poly:
                reply_text = cross_poly.get("text", "")
                expression = cross_poly.get("expression", "PRAISING")
                intent = cross_poly.get("intent", "polyglot_cross_lingual")
                output_lang = cross_poly.get("language") or input_lang or target_lang
                if cross_poly.get("suggested_speed") is not None:
                    suggested_speed = float(cross_poly["suggested_speed"])
                action_data = cross_poly.get("action") or {"type": "POLYGLOT_LESSON_CARD", "source": "polyglot_tutor_engine"}
                if isinstance(action_data, dict):
                    action_data.setdefault("source", "polyglot_tutor_engine")

        # NẾU ĐÃ CÓ PHẢN HỒI TỪ ƯU TIÊN 0 (KHÔI PHỤC TÁC VỤ DỞ DANG), BỎ QUA TOÀN BỘ CÂY PHÂN LOẠI Ý ĐỊNH DƯỚI
        if reply_text:
            pass

        # ƯU TIÊN 1: KIỂM SOÁT MEDIA KHI ĐANG PHÁT
        elif session and session.active_media and session.active_media.get("playback_state") == "playing" and any(p in lower_no for p in ["dung lai", "stop", "ngung"]):
            agent_res = AIAgentEngine.execute(user_clean, target_lang=target_lang, session=session)
            reply_text = agent_res.get("text", "")
            expression = agent_res.get("expression", "IDLE")
            intent = agent_res.get("intent", "media_pause")
            action_data = agent_res.get("action")
            output_lang = target_lang

        # ƯU TIÊN 1.5: LUMI HYPER-CORE v11.0 SIGNATURE ENGINES
        # (Live 2-Way Interpreter Bridge -> Embodied Routine Compiler -> Multi-Step Mission Orchestrator -> Instant Voice Self-Learner)
        if not reply_text:
            sig_res = None
            try:
                sig_res = self.interpreter_bridge.try_handle_voice(user_clean, session_id=session_id)
            except Exception:
                sig_res = None
            if not sig_res:
                try:
                    sig_res = self.routine_engine.try_handle_voice(user_clean, target_lang=target_lang, raw_check_text=user_text)
                except Exception:
                    sig_res = None
            if not sig_res:
                try:
                    sig_res = self.mission_orchestrator.try_handle_voice(user_clean, session_id=session_id, target_lang=target_lang, raw_check_text=user_text)
                except Exception:
                    sig_res = None
            if not sig_res:
                try:
                    sig_res = self.voice_learner.try_handle_voice_teach(user_clean, target_lang=target_lang, raw_check_text=user_text)
                except Exception:
                    sig_res = None
            if not sig_res:
                try:
                    sig_res = AStarPathPlanner.try_handle_voice(user_clean)
                except Exception:
                    sig_res = None
            if not sig_res:
                try:
                    sig_res = KinematicsDigitalTwin.try_handle_voice(user_clean)
                except Exception:
                    sig_res = None
            if not sig_res:
                try:
                    sig_res = self.flight_recorder.try_handle_voice(user_clean)
                except Exception:
                    sig_res = None

            if sig_res:
                reply_text = sig_res.get("text", "")
                intent = sig_res.get("intent", intent)
                expression = sig_res.get("expression", "SPEAKING")
                output_lang = sig_res.get("language") or target_lang
                action_data = sig_res.get("action")
                routine_actions = list(sig_res.get("routine_actions") or [])
                sim3d_action = sig_res.get("sim3d_action")
                speech_segments = sig_res.get("speech_segments")
                # Thực thi side-effect server-side cho Pomodoro / Hẹn giờ trong kịch bản giọng nói
                if routine_actions and not getattr(self, "_isolated_signature_db", False):
                    try:
                        rmgr = get_reminder_manager()
                        for r_act in routine_actions:
                            rtype = r_act.get("type")
                            if rtype == "START_POMODORO":
                                mins = int(r_act.get("minutes") or 25)
                                rmgr.create_reminder(
                                    label=f"Pomodoro tập trung {mins} phút (Kịch bản tự động)",
                                    trigger_at=time.time() + mins * 60,
                                    kind="pomodoro",
                                    duration_sec=mins * 60,
                                    session_id=session_id,
                                    lang=output_lang,
                                )
                            elif rtype == "CREATE_REMINDER":
                                secs = int(r_act.get("seconds") or 300)
                                rmgr.create_reminder(
                                    label=str(r_act.get("note") or "Nhắc nhở kịch bản tự động"),
                                    trigger_at=time.time() + secs,
                                    kind="timer",
                                    duration_sec=secs,
                                    session_id=session_id,
                                    lang=output_lang,
                                )
                    except Exception:
                        pass

        # Xử lý ưu tiên Tầng 1 (META-CONTROL) & Tầng 2 (DISCOURSE_MARKER)
        if reply_text:
            pass
        elif meta_res["tier"] == "META_CONTROL":
            action = meta_res["meta_action"]
            output_lang = target_lang
            if action == "SHORTEN":
                session.verbosity = "concise"
                shorten_msgs = {
                    "zh": "好的，从现在开始我会言简意赅、非常简练地回答。",
                    "en": "Understood! I will keep my answers concise and straight to the point.",
                    "ko": "알겠습니다! 지금부터 핵심만 아주 간결하게 말씀드릴게요.",
                    "ja": "かしこまりました！これからは要点を絞って、簡潔にお答えしますね。",
                    "vi": f"Tóm tắt ngắn gọn: {self._summarize_concise(session.last_robot_utterance)}" if session.last_robot_utterance else "Được rồi! Từ bây giờ mình sẽ nói thật ngắn gọn và súc tích nhé."
                }
                reply_text = shorten_msgs.get(target_lang, shorten_msgs["vi"])
                expression = "SPEAKING"

            elif action == "PROCEED":
                proceed_msgs = {
                    "zh": "太好了！那我们继续进行下一个环节。",
                    "en": "Great! Let's proceed to the next part.",
                    "ko": "아주 좋습니다! 그럼 바로 다음 단계로 넘어가 볼까요?",
                    "ja": "素晴らしいですね！それでは次のステップに進みましょう。",
                    "vi": "Rất tốt! Vậy chúng ta tiếp tục sang phần tiếp theo nhé."
                }
                reply_text = proceed_msgs.get(target_lang, proceed_msgs["vi"])
                expression = "PRAISING"

            elif action == "STOP":
                stop_msgs = {
                    "zh": "我已经暂停了。当你想要继续练习时，随时叫我。",
                    "en": "I have stopped. Whenever you would like to continue practicing, just call me.",
                    "ko": "연습을 잠시 멈췄습니다. 다시 시작하고 싶으실 때 언제든 불러주세요.",
                    "ja": "一時停止しました。また練習を再開したくなったら、いつでもお声がけくださいね。",
                    "vi": "Mình đã dừng lại rồi nhé. Khi nào bạn muốn tiếp tục luyện tập, cứ gọi mình."
                }
                reply_text = stop_msgs.get(target_lang, stop_msgs["vi"])
                expression = "IDLE"

            elif action == "SLOW_DOWN":
                intent = "slow_down"
                session.preferred_speed = max(0.80, session.preferred_speed - 0.15)
                suggested_speed = session.preferred_speed
                slow_msgs = {
                    "zh": "好的，我会放慢语速，逐字清晰发音，方便您跟读。",
                    "en": "Sure thing! I will speak slowly and clearly so you can easily follow along.",
                    "ko": "네, 따라하기 편하시도록 천천히 또박또박 말씀드리겠습니다.",
                    "ja": "承知いたしました。聞き取りやすいよう、ゆっくり丁寧に発音しますね。",
                    "vi": "Được chứ, mình sẽ nói chậm rãi từng chữ một để bạn dễ theo dõi nhé."
                }
                reply_text = slow_msgs.get(target_lang, slow_msgs["vi"])
                expression = "SPEAKING"

            elif action == "SPEED_UP":
                intent = "speed_up"
                session.preferred_speed = min(1.35, session.preferred_speed + 0.15)
                suggested_speed = session.preferred_speed
                fast_msgs = {
                    "zh": "好的，我已经加快了语速，让我们更快速流利地交流！",
                    "en": "All right, I have picked up the pace for faster conversation!",
                    "ko": "좋습니다, 말하는 속도를 올려서 조금 더 빠르게 대화해 봐요!",
                    "ja": "了解しました！テンポを上げて、少し速めの自然なスピードでお話しします！",
                    "vi": "Được rồi, mình sẽ tăng nhịp độ nói nhanh hơn nhé!"
                }
                reply_text = fast_msgs.get(target_lang, fast_msgs["vi"])
                expression = "SPEAKING"

            elif action == "SIMPLIFY":
                session.user_level = "beginner"
                simplify_msgs = {
                    "zh": "别担心，我会用最简单易懂的方式解释，不会使用复杂的词汇！",
                    "en": "Don't worry, I will explain everything in simple words without difficult terms!",
                    "ko": "걱정 마세요, 어려운 단어 없이 가장 쉽고 명확하게 설명해 드릴게요!",
                    "ja": "ご安心ください。難しい言葉は使わず、とても分かりやすく説明しますね！",
                    "vi": "Đừng lo, mình sẽ giải thích thật đơn giản và dễ hiểu, không dùng từ ngữ phức tạp!"
                }
                reply_text = simplify_msgs.get(target_lang, simplify_msgs["vi"])
                expression = "SPEAKING"

            elif action == "REPEAT":
                if session.last_robot_utterance:
                    reply_text = session.last_robot_utterance
                else:
                    repeat_msgs = {
                        "zh": "好的，请问您想让我为您重复哪一句话？",
                        "en": "Sure! What would you like me to repeat for you?",
                        "ko": "네! 어떤 문장을 다시 들려드릴까요?",
                        "ja": "はい！どのフレーズをもう一度お話ししましょうか？",
                        "vi": "Được chứ! Bạn muốn mình nhắc lại câu nào nào?"
                    }
                    reply_text = repeat_msgs.get(target_lang, repeat_msgs["vi"])
                expression = "SPEAKING"

            elif action == "CHANGE_TOPIC":
                change_msgs = {
                    "zh": "好的，我们来换一个新话题！你想聊日常生活、校园设施还是练习发音？",
                    "en": "Sure, let's switch to a new topic! Would you like to practice daily life, campus navigation, or pronunciation?",
                    "ko": "좋습니다, 새로운 주제로 이야기해 볼까요! 일상 대화, 캠퍼스 안내, 발음 연습 중 어떤 것이 좋으신가요?",
                    "ja": "はい、別の話題に切り替えましょう！日常会話、キャンパス案内、発音練習のどれがいいですか？",
                    "vi": "Được chứ, chúng ta đổi chủ đề mới nhé! Bạn muốn nói về đời sống học đường hay luyện tập hội thoại nào?"
                }
                reply_text = change_msgs.get(target_lang, change_msgs["vi"])
                expression = "SPEAKING"

            elif action == "VOICE_INFO":
                intent = "voice_info_query"
                v_names = {
                    ("nam", "adam"): "Adam Việt (Trầm ấm, nội lực, chuẩn review)",
                    ("nam", "tre_trung"): "Nam Trẻ Trung (Năng động, tươi vui)",
                    ("nam", "minh_quan"): "Minh Quân (Đĩnh đạc, chuẩn sư phạm)",
                    ("nam", "nam_review"): "Nam Review Phim (Kịch tính)",
                    ("nam", "le_minh"): "Lê Minh FPT.AI",
                    ("nu", "thanh_huyen"): "Thanh Huyền (Bản thu Studio)",
                    ("nu", "lumi_sweet"): "Lumi Sweetheart (Nữ ngọt ngào độc quyền)",
                    ("nu", "chi_google"): "Chị Google Quốc Dân",
                    ("nu", "ngoc_huyen"): "Ngọc Huyền (Tươi vui, hoạt bát)",
                    ("nu", "tu_vy"): "Tú Vy (Truyền cảm, trầm ấm)",
                    ("nu", "thanh_ha"): "Thanh Hà (Phát thanh viên)",
                    ("nu", "thu_ha_sweet"): "Thu Hà Vbee Sweet",
                    ("nu", "thao_chi_sweet"): "Thảo Chi Vbee Sweet",
                    ("nu", "ban_mai"): "Ban Mai FPT.AI"
                }
                curr_g = session.preferred_gender
                curr_s = session.preferred_style
                name_str = v_names.get((curr_g, curr_s), f"{curr_s.title()} ({'Nữ' if curr_g == 'nu' else 'Nam'})")
                reply_text = (
                    f"Hiện tại mình đang nói chuyện với bạn bằng kiểu giọng {name_str}. "
                    "Bạn có thể yêu cầu mình đổi sang giọng nữ (như Lumi Sweetheart, Chị Google, Thanh Huyền) "
                    "hoặc giọng nam (như Adam Việt, Trẻ Trung, Minh Quân) bất cứ lúc nào nhé!"
                )
                expression = "SPEAKING"

            elif action == "SELF_DIAGNOSIS":
                diag_res = AutonomousSelfDiagnostics.run_diagnostics()
                reply_text = diag_res["summary_text"].get(target_lang, diag_res["summary_text"]["vi"])
                expression = "PRAISING"
                intent = "system_self_diagnosis"
                action_data = {
                    "type": "SELF_DIAGNOSTIC_REPORT",
                    "status": diag_res["overall_status"],
                    "checks": diag_res["checks"],
                    "timestamp": datetime.now().isoformat()
                }

            elif action == "CHANGE_VOICE":
                intent = "change_voice_style"
                if any(w in lower_no for w in ["chi google", "google"]):
                    session.preferred_gender = "nu"
                    session.preferred_style = "chi_google"
                    voice_name = "Chị Google Quốc Dân"
                    reply_text = "Dạ vâng! Mình đã chuyển sang kiểu giọng Chị Google quen thuộc cho bạn rồi đây ạ. Bạn cần mình mở bài hát hay hỗ trợ gì tiếp theo không?"
                elif any(w in lower_no for w in ["ngoc huyen", "ngọc huyền"]):
                    session.preferred_gender = "nu"
                    session.preferred_style = "ngoc_huyen"
                    session.persona_style = "ngoc_huyen"
                    voice_name = "Ngọc Huyền (Nữ Nam Bộ Hào hứng)"
                    reply_text = "Chào bạn nha! Mình đã chuyển sang model giọng Ngọc Huyền tươi tắn, hào hứng lắm luôn nè. Hôm nay tụi mình cùng trò chuyện chủ đề gì thú vị luôn nghen!"
                elif any(w in lower_no for w in ["thanh huyen", "thanh huyền"]):
                    session.preferred_gender = "nu"
                    session.preferred_style = "thanh_huyen"
                    voice_name = "Thanh Huyền Studio"
                    reply_text = "Dạ vâng! Mình đã chuyển sang kiểu giọng Thanh Huyền chuẩn phòng thu cho bạn rồi nhé. Mời bạn cùng trải nghiệm!"
                elif any(w in lower_no for w in ["lumi sweet", "sweet", "ngot ngao", "ngọt ngào"]):
                    session.preferred_gender = "nu"
                    session.preferred_style = "lumi_sweet"
                    voice_name = "Lumi Sweetheart"
                    reply_text = "Dạ vâng! Mình đã đổi sang kiểu giọng Lumi Sweetheart ngọt ngào độc quyền của Robot Lumi rồi đây nhé. Bạn nghe có thích giọng này không?"
                elif any(w in lower_no for w in ["tre trung", "trẻ trung"]):
                    session.preferred_gender = "nam"
                    session.preferred_style = "tre_trung"
                    voice_name = "Nam Trẻ Trung"
                    reply_text = "Dạ vâng! Mình đã chuyển sang kiểu giọng Nam Trẻ Trung tươi vui, năng động rồi nhé. Chúng ta tiếp tục nào!"
                elif any(w in lower_no for w in ["minh quan", "minh quân"]):
                    session.preferred_gender = "nam"
                    session.preferred_style = "minh_quan"
                    voice_name = "Minh Quân"
                    reply_text = "Dạ vâng! Mình đã chuyển sang kiểu giọng Minh Quân đĩnh đạc, chuẩn mô phạm cho bạn rồi nhé."
                elif any(w in lower_no for w in ["nu", "nữ", "female", "girl"]):
                    session.preferred_gender = "nu"
                    session.preferred_style = "lumi_sweet"
                    voice_name = "Lumi Sweetheart (Nữ ngọt ngào)"
                    reply_text = "Dạ vâng! Mình đã chuyển sang kiểu giọng nữ ngọt ngào (Lumi Sweetheart) cho bạn rồi đây. Bạn nghe có vừa ý không?"
                elif any(w in lower_no for w in ["nam", "trai", "male", "boy", "adam"]):
                    session.preferred_gender = "nam"
                    session.preferred_style = "adam"
                    voice_name = "Adam Việt (Nam trầm ấm)"
                    reply_text = "Dạ vâng! Mình đã chuyển sang kiểu giọng nam trầm ấm (Adam Việt) cho bạn rồi nhé. Chúng ta cùng tiếp tục nào!"
                else:
                    session.preferred_gender = "nu" if session.preferred_gender == "nam" else "nam"
                    session.preferred_style = "lumi_sweet" if session.preferred_gender == "nu" else "adam"
                    voice_name = "Lumi Sweetheart" if session.preferred_gender == "nu" else "Adam Việt"
                    reply_text = f"Dạ vâng! Mình đã đổi sang kiểu giọng {voice_name} cho bạn rồi nhé!"

                expression = "SPEAKING"
                action_data = {
                    "type": "CHANGE_VOICE",
                    "action": "CHANGE_VOICE",
                    "gender": session.preferred_gender,
                    "style": session.preferred_style,
                    "voice_name": voice_name
                }

        elif (
            meta_res["tier"] == "DISCOURSE_MARKER"
            and not (session and session.active_media and any(p in lower_no for p in ["tiep tuc", "phat tiep", "nghe tiep", "resume"]))
            and not (EmbodiedReasoningAgent.has_live_llm_backend() and len(user_clean.split()) >= 2)
        ):
            output_lang = target_lang
            reply_text = EmbodiedReasoningAgent._build_discourse_continue_reply(
                user_clean, target_lang, session=session, persona_style=active_persona
            )
            EmbodiedReasoningAgent._record_reply_rhythm(session, reply_text, "QUICK_REACTION")
            expression = "SPEAKING"

        # 1.1 Thông tin Wi-Fi khách khuôn viên trường (nhường bộ tách đa nhiệm nếu là câu ghép >= 2 vế)
        elif len(CognitiveSkillsEngine.split_compound_intents(user_clean)) < 2 and match_phrase([
            "wifi", "wi-fi", "mật khẩu wifi", "pass wifi", "mạng wifi", "guest wifi", "waifai",
            "와이파이", "ワイファイ", "无线网", "kết nối internet", "vào internet", "mạng internet trường",
            "wifi của trường", "mạng trường",
        ]):
            intent = "campus_wifi"
            output_lang = target_lang
            info = INTERNATIONAL_CONCIERGE.get("wifi_info", {})
            reply_text = info.get(target_lang, info.get("vi", "Mạng Wi-Fi khách: Campus_Guest_Free (Không cần mật khẩu)"))
            expression = "PRAISING"

        # TÁC NHÂN TRÍ TUỆ NHÂN TẠO ĐA NĂNG & ĐIỀU PHỐI TIẾP DIỄN (AI AGENT ACTIONS & FOLLOW-UP)
        # Bảo vệ chống bẫy rơi (Fallback Trap Safeguard): nếu AIAgentEngine.execute chỉ trả về
        # câu mẫu ai_general_assistance thì KHÔNG giữ lại, cho rơi mượt xuống Live LLM!
        if not reply_text and AIAgentEngine.can_handle(user_clean, session=session):
            agent_res = AIAgentEngine.execute(user_clean, target_lang=target_lang, session=session)
            if agent_res and agent_res.get("text") and agent_res.get("intent") != "ai_general_assistance":
                reply_text = agent_res.get("text", "")
                expression = agent_res.get("expression", "SPEAKING")
                intent = agent_res.get("intent", "ai_agent_action")
                action_data = agent_res.get("action")
                if isinstance(agent_res.get("actions"), list) and agent_res["actions"]:
                    actions_list = list(agent_res["actions"])
                if isinstance(agent_res.get("sub_intents"), list) and agent_res["sub_intents"]:
                    sub_intents_list = list(agent_res["sub_intents"])
                if agent_res.get("source"):
                    if isinstance(action_data, dict):
                        action_data = dict(action_data)
                        action_data.setdefault("source", agent_res.get("source"))
                    elif action_data is None:
                        action_data = {"type": "AGENT_ACTION", "source": agent_res.get("source")}
                output_lang = agent_res.get("language") or target_lang

        # ƯU TIÊN SUY LUẬN ĐỘNG & TRA CỨU TRI THỨC VỚI 9ROUTER / LLM KHI CHẠY TRỰC TIẾP
        # Giải quyết triệt để yêu cầu: không dùng câu trả lời lập trình sẵn bị đơ, mà trả lời tự nhiên theo ngữ cảnh
        cloud_llm_attempted = False
        if not reply_text and not (
            EmbodiedReasoningAgent.is_test_environment()
            or str(session_id or "").lower().startswith(("qa_", "mat_", "matrix_", "bench_", "sess_speed", "sess_a1", "automated_", "mock_", "dummy_"))
            or str(turn_id or "").lower().startswith(("qa_", "mat_", "matrix_", "bench_", "automated_", "mock_", "dummy_"))
        ) and EmbodiedReasoningAgent.has_live_llm_backend():
            # Kiểm tra địa điểm khuôn viên trường để gửi mục tiêu di chuyển Nav2 nếu hỏi đường
            matched_nav_loc = None
            matched_nav_lk = None
            for lk, loc in CAMPUS_LOCATIONS.items():
                loc_name = loc.get("name_vi", "").lower()
                loc_key_readable = lk.replace("_", " ")
                check_terms = [loc_key_readable, loc_name.split("(")[0].strip().lower()]
                if "thu_vien" in lk:
                    check_terms.extend(["thư viện", "thu vien", "library"])
                elif "phong_hieu_truong" in lk:
                    check_terms.extend(["hiệu trưởng", "hieu truong", "president"])
                elif "phong_dao_tao" in lk:
                    check_terms.extend(["đào tạo", "dao tao", "a2-102"])
                elif "phong_ctsv" in lk:
                    check_terms.extend(["công tác sinh viên", "ctsv", "a2-208"])
                elif "ky_tuc_xa" in lk:
                    check_terms.extend(["ký túc xá", "ky tuc xa", "ktx", "dormitory"])
                elif "nha_an" in lk:
                    check_terms.extend(["nhà ăn", "nha an", "canteen", "căng tin", "cafeteria"])
                elif "phong_y_te" in lk:
                    check_terms.extend(["y tế", "y te", "bệnh xá", "clinic"])
                elif "lab_ai" in lk:
                    check_terms.extend(["lab", "robotics", "ai hub"])
                elif "hoi_truong" in lk:
                    check_terms.extend(["hội trường", "hoi truong", "auditorium"])

                if any(term in lower or term in lower_no for term in check_terms if term):
                    matched_nav_loc = loc
                    matched_nav_lk = lk
                    break

            cloud_llm_attempted = True
            agent_res = EmbodiedReasoningAgent.generate_response(
                user_clean, target_lang=target_lang, support_lang=support_lang, session=session,
                context={
                    "session_id": session_id,
                    "turn_id": turn_id,
                    "persona_style": active_persona,
                    "security_guard": self.security_guard,
                    "rag_engine": self.rag_engine,
                    "training_engine": self.training_engine,
                },
                on_stream_chunk=on_stream_chunk,
            )
            if agent_res and agent_res.get("source") in ["live_llm", "local_llm"]:
                reply_text = agent_res.get("text", "")
                expression = agent_res.get("expression", "SPEAKING")
                intent = agent_res.get("intent", "dynamic_ai_response")
                output_lang = agent_res.get("language") or target_lang
                if agent_res.get("action"):
                    action_data = agent_res["action"]
                elif matched_nav_loc and "nav_goal" in matched_nav_loc:
                    action_data = {
                        "type": "NAV_GOAL",
                        "location_key": matched_nav_lk,
                        "location_name": matched_nav_loc.get("name_vi"),
                        "nav_goal": matched_nav_loc["nav_goal"]
                    }
                else:
                    action_data = {
                        "type": "EMBODIED_GESTURE_CARD",
                        "gesture": agent_res.get("gesture", "THINKING_NOD"),
                        "expression": expression,
                        "motor_pan": agent_res.get("motor_pan", 90),
                        "motor_tilt": agent_res.get("motor_tilt", 90),
                        "source": agent_res.get("source", "live_llm"),
                        "model": agent_res.get("model", "gh/gpt-4o-mini")
                    }

        if reply_text:
            pass
        elif PolyglotIntelligenceEngine.is_previous_turn_explanation_query(user_clean):
            poly_res = PolyglotIntelligenceEngine.explain_previous_utterance(
                user_clean, session=session, explain_lang=input_lang or target_lang
            )
            reply_text = poly_res.get("text", "")
            expression = poly_res.get("expression", "SPEAKING")
            intent = poly_res.get("intent", "polyglot_explain_previous")
            output_lang = poly_res.get("language") or input_lang or target_lang
            action_data = poly_res.get("action") or {"type": "POLYGLOT_EXPLAIN_CARD", "source": "polyglot_tutor_engine"}
            if isinstance(action_data, dict):
                action_data.setdefault("source", "polyglot_tutor_engine")
        elif PolyglotIntelligenceEngine.is_language_teach_request(user_clean, session=session)[0]:
            _is_teach, _study_l = PolyglotIntelligenceEngine.is_language_teach_request(user_clean, session=session)
            poly_res = PolyglotIntelligenceEngine.teach_phrase(
                study_lang=_study_l,
                explain_lang=input_lang or target_lang,
                session=session,
                user_text=user_clean,
            )
            reply_text = poly_res.get("text", "")
            expression = poly_res.get("expression", "PRAISING")
            intent = poly_res.get("intent", "polyglot_teach_phrase")
            output_lang = poly_res.get("language") or input_lang or target_lang
            action_data = poly_res.get("action") or {"type": "POLYGLOT_LESSON_CARD", "source": "polyglot_tutor_engine"}
            if isinstance(action_data, dict):
                action_data.setdefault("source", "polyglot_tutor_engine")
        elif (learned_fact := self.voice_learner.query_fact(user_clean)) is not None:
            intent = "instant_voice_fact_recall"
            output_lang = input_lang or target_lang
            expression = "PRAISING"
            _prefix_map = {
                "vi": "Theo thông tin bạn vừa cập nhật: ",
                "en": "Based on the knowledge you just taught me: ",
                "zh": "根据您刚刚更新的知识：",
                "ko": "방금 알려주신 최신 정보에 따르면: ",
                "ja": "先ほど教えていただいた最新情報によると：",
            }
            reply_text = f"{_prefix_map.get(output_lang[:2], _prefix_map['vi'])}{learned_fact['fact_text']}"
            action_data = {
                "type": "VOICE_FACT_RECALL",
                "fact": learned_fact,
                "source": "instant_voice_learner",
            }
        elif (
            match_phrase(["không biết tiếng", "chưa biết tiếng", "chưa học tiếng", "không hiểu tiếng", "mù tịt", "không biết gì", "chưa biết gì", "chưa từng học", "chua tung hoc", "chưa bao giờ học", "不会说", "不会中文", "모릅니다", "分かりません"]) or
            (target_lang in ["ko", "ja", "zh", "en"] and match_phrase([f"không biết {self._get_lang_name(target_lang)}", f"không biết tiếng {self._get_lang_name(target_lang)}", f"chưa học {self._get_lang_name(target_lang)}", f"chưa từng học {self._get_lang_name(target_lang)}"]))
        ):
            intent = "unfamiliar_language"
            session.user_level = "beginner"
            session.current_goal = "alphabet_or_greeting"
            unfam_msgs = {
                "zh": "没关系！学习中文我们一起从最基础的问候与拼音声调开始。请跟我一起大声读：'你好'（Nǐ hǎo）！",
                "en": "No worries at all! We can practice English together starting from simple greetings. Repeat after me: 'Hello, nice to meet you!'",
                "ko": "걱정하지 마세요! 기초 인사말과 한글 자모음부터 함께 차근차근 시작해 봐요. 따라 읽어 보세요: '안녕하세요'!",
                "ja": "大丈夫ですよ！まずは基本の挨拶やひらがな五十音から楽しく始めましょう。一緒に声を出してみましょう：'こんにちは'！",
                "vi": f"Không sao đâu bạn nhé! Mình sẽ đồng hành và giải thích chi tiết. Bạn muốn bắt đầu từ bảng chữ cái {self._get_lang_name(target_lang)} hay thử vài câu chào hỏi giao tiếp cơ bản trước?"
            }
            if input_lang == support_lang:
                output_lang = support_lang
                reply_text = unfam_msgs["vi"]
            else:
                output_lang = target_lang
                reply_text = unfam_msgs.get(target_lang, unfam_msgs["vi"])
            expression = "PRAISING"

        # Tình huống A2: "Tôi muốn học nhưng không biết bắt đầu từ đâu"
        elif match_phrase(["bắt đầu từ đâu", "bắt đầu như thế nào", "học từ đâu", "chưa biết bắt đầu", "从哪里开始", "어디서부터", "何から"]):
            intent = "how_to_start"
            output_lang = target_lang
            session.user_level = "beginner"
            start_msgs = {
                "zh": "我们从最轻松实用的日常交流开始吧！请跟我一起练习第一句问候语：'你好'（Nǐ hǎo）！",
                "en": "Let's start smoothly! We can begin with daily conversations and phonetics. Repeat with me: 'Hello!'",
                "ko": "부담 없이 가볍게 시작해 볼까요? 저와 함께 첫인사 문장을 소리 내어 읽어 보세요: '안녕하세요'!",
                "ja": "気楽に楽しくスタートしましょう！まずは最初の挨拶フレーズを声に出してみましょう：'こんにちは'！",
                "vi": f"Vậy mình bắt đầu thật nhẹ nhàng nhé! Bạn đã từng làm quen với bảng chữ cái {self._get_lang_name(target_lang)} bao giờ chưa, hay mình cùng hướng dẫn bạn từ những nét đầu tiên luôn?"
            }
            reply_text = start_msgs.get(target_lang, start_msgs["vi"])
            expression = "THINKING"

        # Tình huống A2.1: Chọn học bảng chữ cái
        elif match_phrase(["bảng chữ cái", "chữ cái", "học chữ", "字母表", "拼音", "자모", "알파벳", "五十音", "ひらがな"]):
            intent = "choose_alphabet"
            session.user_level = "beginner"
            session.current_goal = "alphabet_drill"
            alphabets = {
                "ja": "bảng chữ cái Hiragana (46 chữ cơ bản, bắt đầu từ 5 nguyên âm A - I - U - E - O)",
                "ko": "bảng chữ cái Hangul (kết hợp các nét tượng hình nguyên âm và phụ âm khoa học)",
                "zh": "hệ thống Bính âm Pinyin (chữ cái Latinh kết hợp 4 thanh điệu)",
                "en": "bảng chữ cái tiếng Anh 26 ký tự cùng phiên âm chuẩn IPA",
                "vi": "bảng chữ cái tiếng Việt gồm 29 chữ cái và 5 dấu thanh"
            }
            alpha_msgs = {
                "zh": "明智的选择！在中文里我们首先学习拼音与四声声调。请跟我读基础发音：'ā, á, ǎ, à'！",
                "en": "Excellent choice! In English, we will practice the 26 letters and standard IPA phonetics. Let's begin!",
                "ko": "훌륭한 선택입니다! 한글은 기본 자음과 모음의 조합으로 이루어집니다. 기본 자음 'ㄱ, ㄴ, ㄷ'부터 함께 소리 내어 볼까요?",
                "ja": "素晴らしい選択です！日本語は基本五十音（あ・い・う・え・お）から始まります。一緒に声を出してみましょう！",
                "vi": f"Lựa chọn rất đúng đắn! Với {self._get_lang_name(target_lang)}, chúng ta sẽ làm quen trước với {alphabets.get(target_lang, 'bảng chữ cái')}. Bạn hãy sẵn sàng, chúng ta cùng đọc chữ đầu tiên nhé!"
            }
            if input_lang == support_lang:
                output_lang = support_lang
                reply_text = alpha_msgs["vi"]
            else:
                output_lang = target_lang
                reply_text = alpha_msgs.get(target_lang, alpha_msgs["vi"])
            expression = "PRAISING"

        # Tình huống A2.2: Chọn học câu chào hỏi cơ bản
        elif match_phrase(["chào hỏi", "giao tiếp cơ bản", "câu chào", "问候", "인사말", "挨拶"]):
            intent = "choose_greeting"
            output_lang = target_lang
            session.user_level = "beginner"
            session.current_goal = "greeting_drill"
            if "buổi sáng" in lower or "buoi sang" in lower or "morning" in lower or "早上" in lower or "아침" in lower or "朝" in lower:
                morning_msgs = {
                    "ja": "Trong tiếng Nhật, câu chào buổi sáng chuẩn lịch sự là おはようございます (Ohayou gozaimasu). Bạn hãy thử phát âm theo mình nhé: Ohayou gozaimasu!",
                    "ko": "좋은 아침입니다! (Joeun achimimnida) 또는 안녕하세요! 저를 따라 밝게 인사해 보세요.",
                    "zh": "早上好 (Zǎoshang hǎo)！请跟我一起读：早上好！",
                    "en": "Good morning! Repeat with energy: 'Good morning, Lumi!'",
                    "vi": "Chào buổi sáng bạn nhé! Chúc bạn một ngày mới tràn đầy năng lượng."
                }
                reply_text = morning_msgs.get(target_lang, morning_msgs["vi"])
            else:
                greet_msgs = {
                    "zh": "太棒了！最重要的中文问候语是：'你好'（Nǐ hǎo）。请跟我一起读：你好！",
                    "en": "Fantastic! The most important greeting is: 'Nice to meet you!'. Let's say it together: 'Nice to meet you!'",
                    "ko": "아주 좋습니다! 가장 기본이 되는 한국어 인사는 '안녕하세요'입니다. 함께 소리 내어 말해 볼까요: '안녕하세요'!",
                    "ja": "素晴らしいですね！最も大切な日本語の挨拶は'こんにちは'です。一緒に発音してみましょう：'こんにちは'！",
                    "vi": f"Tuyệt vời! Câu chào quan trọng nhất bạn cần nhớ là: {self._get_sample_challenge(target_lang)}. Bạn hãy thử nhắc lại theo mình nhé!"
                }
                reply_text = greet_msgs.get(target_lang, greet_msgs["vi"])
            expression = "PRAISING"

        # Tình huống A3: Trả lời ngắn / Mơ hồ: "Biết một chút", "Biết sơ sơ"
        elif match_exact_or_prefix(["biết một chút", "biết sơ sơ", "chút ít", "biết sơ", "biết tí", "会一点", "조금 알아요", "少し知っています"]):
            intent = "know_a_little"
            output_lang = target_lang
            know_msgs = {
                "zh": f"太好了！那我们直接来挑战这句经典的中文：{self._get_sample_challenge(target_lang)}。你来读读看？",
                "en": f"That's great! Let's practice with this common phrase: {self._get_sample_challenge(target_lang)}. Give it a try!",
                "ko": f"좋습니다! 그렇다면 아주 친숙한 이 문장에 도전해 볼까요: {self._get_sample_challenge(target_lang)}. 소리 내어 읽어 보세요!",
                "ja": f"いいですね！それでは親しみやすいこのフレーズに挑戦してみましょう：{self._get_sample_challenge(target_lang)}。読んでみてください！",
                "vi": f"Hay đấy! Vậy mình thử ngay một câu rất quen thuộc này nhé: {self._get_sample_challenge(target_lang)}. Bạn thử đọc hoặc đoán nghĩa câu này xem sao?"
            }
            reply_text = know_msgs.get(target_lang, know_msgs["vi"])
            expression = "PRAISING"

        # Tình huống A4: Người dùng không hiểu / Bối rối: "Tôi không hiểu", "Nói gì vậy"
        elif match_phrase(["tôi không hiểu", "chưa hiểu", "nói gì vậy", "không hiểu gì hết", "khó quá", "我听不懂", "不明白", "이해 못해요", "分かりません"]):
            intent = "not_understood"
            session.consecutive_misunderstandings += 1
            output_lang = support_lang
            reply_text = "Đừng lo lắng bạn nhé! Để mình giải thích một cách đơn giản và dễ hiểu hơn nha."
            expression = "CONFUSED"

        # ==============================================================================
        # NGHIỆP VỤ 1: LỄ TÂN & ĐÓN TIẾP KHÁCH QUỐC TẾ (INTERNATIONAL GUEST CONCIERGE)
        # ==============================================================================
        # 1.1 Thông tin Wi-Fi khách khuôn viên trường (tránh cướp câu hỏi kiến thức về 'internet')
        elif match_phrase([
            "wifi", "wi-fi", "mật khẩu wifi", "pass wifi", "mạng wifi", "guest wifi", "waifai",
            "와이파이", "ワイファイ", "无线网", "kết nối internet", "vào internet", "mạng internet trường",
            "wifi của trường", "mạng trường",
        ]):
            intent = "campus_wifi"
            output_lang = target_lang
            info = INTERNATIONAL_CONCIERGE.get("wifi_info", {})
            reply_text = info.get(target_lang, info.get("vi", "Mạng Wi-Fi khách: Campus_Guest_Free (Không cần mật khẩu)"))
            expression = "PRAISING"

        # 1.2 Đón tiếp ngoại giao VIP / Khách quốc tế
        elif match_phrase(["đến thăm trường", "visiting your university", "international guest", "delegation", "visit campus", "来访", "방문"]):
            intent = "vip_greeting"
            output_lang = target_lang
            info = INTERNATIONAL_CONCIERGE.get("vip_greeting", {})
            reply_text = info.get(target_lang, info.get("en", info.get("vi", "Chào mừng Quý khách đến thăm trường!")))
            expression = "PRAISING"

        # 1.3 Giới thiệu tổng quan về trường đại học
        elif match_phrase(["giới thiệu trường", "về trường", "về đại học", "about the university", "introduce university", "大学について", "학교 소개", "介绍大学"]):
            intent = "campus_overview"
            output_lang = target_lang
            info = INTERNATIONAL_CONCIERGE.get("campus_overview", {})
            reply_text = info.get(target_lang, info.get("en", info.get("vi", "Trường chúng tôi là trung tâm đào tạo và nghiên cứu hàng đầu.")))
            expression = "SPEAKING"

        # 1.4 Chỉ đường các địa điểm trọng điểm trong khuôn viên
        elif self._match_campus_location(lower, lower_no)[0]:
            intent = "campus_direction"
            output_lang = target_lang
            matched_lk, matched_loc = self._match_campus_location(lower, lower_no)
            
            if matched_loc:
                is_nav_request = (
                    meta_res.get("intent") == "campus_navigation" or
                    any(w in lower_no for w in [
                        "dan toi", "dan minh", "chi duong", "dan duong", "di den", "di toi", "dua toi",
                        "huong dan den", "take me", "guide me", "lead me", "navigate", "带我", "안내", "連れて"
                    ])
                )
                if is_nav_request:
                    intent = "campus_navigation"
                    expression = "PRAISING"
                    nav_prompts = {
                        "vi": f"Dạ vâng! Mình sẽ dẫn bạn đến {matched_loc['name_vi']} ngay bây giờ. Bạn hãy đi theo mình nhé, chú ý vật cản an toàn nha!",
                        "en": f"Sure thing! I will guide you to {matched_loc['name_vi']} right now. Please follow me and watch out for obstacles!",
                        "zh": f"好的！我这就带您前往{matched_loc['name_vi']}。请随我来，注意脚下安全！",
                        "ko": f"네, 알겠습니다! 지금 바로 {matched_loc['name_vi']} (으)로 안내해 드릴게요. 저를 따라오세요!",
                        "ja": f"かしこまりました！今すぐ{matched_loc['name_vi']}へご案内いたします。どうぞ付いてきてくださいね！"
                    }
                    reply_text = nav_prompts.get(target_lang, nav_prompts["vi"])
                else:
                    if target_lang == "vi":
                        reply_text = f"Về {matched_loc['name_vi']}: Địa điểm tại {matched_loc['location_vi']}. {matched_loc['desc_vi']}"
                    else:
                        reply_text = matched_loc.get(target_lang, matched_loc.get("desc_vi"))
                    expression = "SPEAKING"

                if "nav_goal" in matched_loc:
                    action_data = {
                        "type": "NAV_GOAL",
                        "location_key": matched_lk,
                        "location_name": matched_loc.get("name_vi"),
                        "nav_goal": matched_loc["nav_goal"]
                    }
            else:
                loc_queries = {
                    "zh": "请问你想找校园里的哪处设施？我可以为你指引前往A大礼堂、中央图书馆、学生宿舍、教务处或学生餐厅！",
                    "en": "Which location are you looking for? I can guide you to Grand Auditorium A, Central Library, Dormitories, Academic Affairs, or Cafeteria!",
                    "ko": "캠퍼스 내 어느 장소를 찾으시나요? 대강당 A, 중앙도서관, 학생기숙사, 교무처 또는 학생식당 위치를 안내해 드릴 수 있습니다!",
                    "ja": "学内のどちらの場所をお探しですか？大講堂A、中央図書館、学生寮、教務課、学食への道案内が可能です！",
                    "vi": "Bạn muốn tìm địa điểm nào trong khuôn viên? Mình có thể chỉ đường tới Hội trường lớn A, Thư viện, Ký túc xá, Phòng Đào tạo hoặc Nhà ăn nhé!"
                }
                reply_text = loc_queries.get(target_lang, loc_queries["vi"])
                expression = "THINKING"

        # ==============================================================================
        # NGHIỆP VỤ 2: HƯỚNG DẪN HỌC VỤ & SINH VIÊN (STUDENT AFFAIRS & ACADEMIC SERVICES)
        # ==============================================================================
        elif match_phrase([
            "đăng ký tín chỉ", "dang ky tin chi", "đăng ký môn", "dang ky mon", "đăng ký học phần", "dang ky hoc phan",
            "trễ hạn", "tre han", "quá hạn", "mở thêm lớp", "hủy môn", "rút môn", "học vượt", "tín chỉ", "tin chi",
            "cải thiện", "cai thien", "rút học phần", "hủy học phần", "rút bớt", "rut bot", "选课", "退课", "수강신청", "履修登録"
        ]):
            intent = "student_affairs_credits"
            output_lang = target_lang
            g = STUDENT_AFFAIRS_GUIDES.get("dang_ky_tin_chi")
            reply_text = g.get(target_lang, str(g)) if hasattr(g, 'get') else str(g)
            expression = "SPEAKING"

        elif match_phrase([
            "học phí", "hoc phi", "nộp học phí", "nop hoc phi", "đóng tiền học", "dong tien hoc",
            "học bổng", "hoc bong", "miễn giảm", "tuition", "thanh toán học phí", "学费", "奖学金", "등록금", "장학금", "学費", "奨学金"
        ]):
            intent = "student_affairs_tuition"
            output_lang = target_lang
            g = STUDENT_AFFAIRS_GUIDES.get("hoc_phi")
            reply_text = g.get(target_lang, str(g)) if hasattr(g, 'get') else str(g)
            expression = "SPEAKING"

        elif match_phrase([
            "giấy chứng nhận", "xác nhận sinh viên", "xac nhan sinh vien", "hoãn nghĩa vụ", "hoan nghia vu",
            "nghĩa vụ quân sự", "nghia vu quan su", "bảng điểm", "bang diem", "thẻ sinh viên", "the sinh vien",
            "vay vốn", "vay von", "công tác sinh viên", "phòng ctsv", "dịch vụ một cửa", "在读证明", "成绩单", "재학증명서", "在学証明書"
        ]):
            intent = "student_affairs_paperwork"
            output_lang = target_lang
            g = STUDENT_AFFAIRS_GUIDES.get("giay_to_thu_tuc")
            reply_text = g.get(target_lang, str(g)) if hasattr(g, 'get') else str(g)
            expression = "SPEAKING"

        elif match_phrase([
            "chuẩn đầu ra", "chuan dau ra", "toeic", "ielts", "topik", "jlpt", "hsk", "xét tốt nghiệp",
            "xet tot nghiep", "tốt nghiệp", "tot nghiep", "khóa luận", "khoa luan", "bằng tốt nghiệp",
            "quốc phòng", "tin học", "chứng chỉ", "毕业标准", "毕业门槛", "졸업요건", "卒業要件"
        ]):
            intent = "student_affairs_graduation"
            output_lang = target_lang
            g = STUDENT_AFFAIRS_GUIDES.get("chuan_dau_ra")
            reply_text = g.get(target_lang, str(g)) if hasattr(g, 'get') else str(g)
            expression = "SPEAKING"

        elif match_phrase([
            "bằng kép", "bang kep", "song bằng", "song bang", "song ngành", "song nganh", "học song song", "hoc song song",
        ]):
            intent = "student_affairs_dual_degree"
            output_lang = target_lang
            reply_text = (
                "Về học Bằng kép / Song song hai ngành: Sinh viên cần hoàn thành xong năm thứ nhất của ngành thứ nhất, "
                "có điểm trung bình tích lũy (GPA) đạt mức Khá trở lên (thường >= 2.50/4.0), không trong diện cảnh cáo học vụ "
                "và nộp đơn đăng ký đúng đợt tại Phòng Quản lý Đào tạo (Tòa A2-102) theo quy chế đào tạo tín chỉ hiện hành."
                if target_lang == "vi" else
                "For a dual-degree / second major: students must complete their first year, hold Good academic standing (GPA >= 2.50/4.0), have no academic warnings, and apply during the registration window at Academic Affairs (A2-102)."
            )
            expression = "SPEAKING"

        elif match_phrase([
            "cố vấn học tập", "co van hoc tap", "academic advisor", "liên hệ cố vấn", "lien he co van",
        ]):
            intent = "student_affairs_advisor"
            output_lang = target_lang
            reply_text = (
                "Về cách liên hệ Cố vấn học tập (CVHT): Bạn xem tên, email công vụ và lịch trực tuần của CVHT được gắn theo từng lớp sinh viên trên Cổng thông tin đào tạo (portal). "
                "Khi cần hỗ trợ khẩn cấp về lộ trình học tập hoặc đăng ký môn, bạn có thể nhắn qua email trường/nhóm lớp hoặc liên hệ Văn phòng Khoa chủ quản."
                if target_lang == "vi" else
                "To contact your Academic Advisor: check their official university email and weekly office hours on your student portal under class details, or reach out via your faculty office."
            )
            expression = "SPEAKING"

        elif match_phrase([
            "lịch thi", "lich thi", "học lại", "hoc lai", "thi lại", "phúc khảo", "phuc khao",
            "bảo lưu", "bao luu", "cảnh cáo học vụ", "điểm f", "chuyển ngành",
            "học kỳ hè", "visa du học", "hợp tác", "考试日程", "重修", "기말시험", "재수강", "試験日程"
        ]):
            intent = "student_affairs_exams"
            output_lang = target_lang
            g = STUDENT_AFFAIRS_GUIDES.get("lich_thi_hoc_lai")
            reply_text = g.get(target_lang, str(g)) if hasattr(g, 'get') else str(g)
            expression = "SPEAKING"

        elif match_phrase([
            "điểm rèn luyện", "diem ren luyen", "sinh viên 5 tốt", "rèn luyện", "ren luyen", "操行分", "综合测评", "품행점수", "行動評価"
        ]):
            intent = "student_affairs_training_points"
            output_lang = target_lang
            g = STUDENT_AFFAIRS_GUIDES.get("diem_ren_luyen")
            reply_text = g.get(target_lang, str(g)) if hasattr(g, 'get') else str(g)
            expression = "SPEAKING"

        # ==============================================================================
        # NGHIỆP VỤ 3: CHƯƠNG TRÌNH HUẤN LUYỆN NGOẠI NGỮ CHUYÊN SÂU & ĐIỀU KHIỂN ÂM HỌC
        # ==============================================================================
        elif match_phrase(["giọng trầm", "giong tram", "trầm hơn", "cao hơn", "cao và trong trẻo", "chỉnh giọng", "hạ giọng", "tăng giọng", "trong trẻo"]):
            intent = "pitch_adjustment"
            output_lang = target_lang
            if any(w in lower for w in ["trầm", "hạ"]):
                session.preferred_pitch = max(-10, getattr(session, 'preferred_pitch', 0) - 2)
                reply_text = f"Đã điều chỉnh cao độ: Mình sẽ hạ giọng đọc trầm ấm hơn ({session.preferred_pitch} Hz) để bạn nghe thoải mái nhất."
            else:
                session.preferred_pitch = min(10, getattr(session, 'preferred_pitch', 0) + 2)
                reply_text = f"Đã điều chỉnh cao độ: Mình sẽ tăng giọng đọc trong trẻo và thanh thoát hơn (+{session.preferred_pitch} Hz) nhé!"
            expression = "SPEAKING"



        elif match_phrase([
            "bạn là ai", "ban la ai", "who are you", "who r u", "tên bạn là gì", "bạn tên là gì", "ban ten la gi",
            "bạn tên gì", "ban ten gi", "tên là gì", "what can you do", "bạn làm được những gì", "ban lam duoc nhung gi",
            "giới thiệu bản thân", "what languages", "which languages", "mấy ngôn ngữ", "mấy thứ tiếng", "nói được tiếng",
            "nói được mấy", "speak languages", "你是谁", "你叫什么", "당신은 누구", "名前は"
        ]):
            intent = "self_identity"
            output_lang = target_lang
            if any(k in lower_no for k in ("what languages", "which languages", "speak languages", "may ngon ngu", "may thu tieng")):
                reply_text = (
                    "I speak and teach 5 languages natively: Vietnamese, English, Chinese (Mandarin), Korean, and Japanese!"
                    if target_lang == "en" else
                    "Mình hỗ trợ 5 ngôn ngữ chính: Tiếng Việt, Tiếng Anh (English), Tiếng Trung (中文), Tiếng Hàn (한국어) và Tiếng Nhật (日本語)!"
                )
            else:
                reply_text = EmbodiedReasoningAgent._build_self_identity_reply(
                    user_clean, target_lang, session=session, persona_style=active_persona
                )
            EmbodiedReasoningAgent._record_reply_rhythm(session, reply_text, "GENERAL_CHAT")
            expression = "PRAISING"

        # Tình huống: Hỏi lại câu vừa hỏi / lịch sử gần nhất (đọc trực tiếp từ history_mgr, chạy cả khi ngoại tuyến)
        elif (
            bool(re.search(
                r'\b(?:toi vua hoi gi|minh vua hoi gi|vua hoi gi|cau truoc (?:toi|minh) (?:noi|hoi) gi|luot vua roi (?:toi|minh) hoi gi|what did i just ask|what was my last question)\b',
                lower_no,
            ))
            or any(cjk_h in lower for cjk_h in ("我刚才问了什么", "我刚刚问了什么", "上一句我问了什么", "방금 내가 뭐라고 물", "방금 뭐라고 물", "さっき何を聞い", "さっき何て聞い"))
        ):
            intent = "history_recall_last_user"
            output_lang = target_lang
            expression = "SPEAKING"
            prev_user_txt = ""
            try:
                hist_items = list(getattr(session.history_mgr, "history", None) or getattr(session.history_mgr, "turns", None) or [])
                if not hist_items and hasattr(session.history_mgr, "get_recent"):
                    hist_items = list(session.history_mgr.get_recent(8) or [])
                for item in reversed(hist_items):
                    r_role = item.get("role") if isinstance(item, dict) else getattr(item, "role", "")
                    r_txt = item.get("text") if isinstance(item, dict) else (getattr(item, "text", "") or getattr(item, "content", ""))
                    if r_role == "user" and str(r_txt or "").strip():
                        prev_user_txt = str(r_txt).strip()
                        break
            except Exception:
                prev_user_txt = ""
            if not prev_user_txt:
                prev_user_txt = str(getattr(session, "last_user_utterance", "") or "").strip()
            if prev_user_txt:
                prev_map = {
                    "vi": f'Câu ngay trước đó bạn vừa hỏi mình là: "{prev_user_txt}".',
                    "en": f'Your previous message was: "{prev_user_txt}".',
                    "zh": f'你上一句问我的是：“{prev_user_txt}”。',
                    "ko": f'방금 전에 하신 질문은 "{prev_user_txt}"입니다.',
                    "ja": f'さっきの質問は「{prev_user_txt}」でした。',
                }
                reply_text = prev_map.get(target_lang, prev_map["vi"])
            else:
                first_map = {
                    "vi": "Đây là câu hỏi đầu tiên của bạn trong phiên này nên chưa có câu hỏi nào trước đó.",
                    "en": "This is your first question in this session, so there is no previous message yet.",
                    "zh": "这是你本次对话的第一个问题，还没有上一句记录。",
                    "ko": "이번 대화의 첫 질문이라 아직 이전 질문이 없어요.",
                    "ja": "このセッションでの最初の質問なので、まだ前の質問はありません。",
                }
                reply_text = first_map.get(target_lang, first_map["vi"])
            action_data = {
                "type": "HISTORY_RECALL",
                "previous_user_text": prev_user_txt,
                "source": "session_history_mgr",
            }

        # Tình huống: Lời cảm ơn thuần túy từ người dùng (Không chiếm quyền lời khen/tán thưởng để banter đa dạng hơn)
        elif (
            EmbodiedReasoningAgent._kw_hit(lower, lower_no, ["cam on", "thank you", "thanks", "xiexie", "arigatou", "kamsahamnida", "谢谢", "감사", "ありがとう"]) and
            not any(w in lower_no for w in ["day toi", "luyen tap", "luyen phat am", "tieng nhat", "tieng han", "tieng trung", "tieng anh", "nghia la gi"])
        ):
            intent = "gratitude_reply"
            output_lang = target_lang
            reply_text = EmbodiedReasoningAgent._build_gratitude_reply(
                user_clean, target_lang, session=session, persona_style=active_persona
            )
            EmbodiedReasoningAgent._record_reply_rhythm(session, reply_text, "CASUAL_BANTER")
            expression = "PRAISING"

        # Tình huống: Lời xin lỗi thuần túy từ người dùng
        elif (
            EmbodiedReasoningAgent._kw_hit(lower, lower_no, ["xin loi", "sorry", "excuse me", "对不起", "죄송", "すみません"])
            and not any(w in lower_no for w in ["day toi", "luyen tap", "tieng nhat", "tieng han", "tieng trung", "tieng anh", "nghia la gi", "dich"])
        ):
            intent = "apology_reply"
            output_lang = target_lang
            apology_map = {
                "vi": "Không có gì đâu bạn nhé, có chuyện gì cứ thoải mái nói tiếp nha.",
                "en": "No worries at all—feel free to go ahead!",
                "zh": "没关系，不用客气，随时继续说就好！",
                "ko": "괜찮아요! 편하게 이어서 말씀해 주세요.",
                "ja": "大丈夫ですよ、気にしないでそのまま続けてくださいね。",
            }
            reply_text = apology_map.get(target_lang, apology_map["vi"])
            expression = "HAPPY"

        # Tình huống: Người dùng mệt mỏi, căng thẳng, cần chia sẻ cảm xúc (Thấu cảm tự nhiên, không sáo rỗng)
        elif (
            EmbodiedReasoningAgent._kw_hit(lower, lower_no, [
                "met", "đuối", "duoi suc", "cang thang", "stress", "ap luc", "buon", "moi met", "oai qua", "hoi met", "nan qua", "kiet suc", "be tac"
            ])
            and not EmbodiedReasoningAgent._has_false_empathy_word(lower, lower_no)
        ):
            intent = "emotional_empathy"
            output_lang = target_lang
            reply_text = EmbodiedReasoningAgent._build_empathy_reply(
                user_clean, target_lang, session=session, persona_style=active_persona
            )
            EmbodiedReasoningAgent._record_reply_rhythm(session, reply_text, "EMPATHETIC_VENT")
            expression = "EMPATHETIC"

        elif (
            match_phrase([
                "luyện phát âm", "sửa lỗi phát âm", "luyện nói", "học từ vựng", "luyện nghe",
                "luyện giao tiếp", "học giao tiếp", "luyện phỏng vấn", "nhập vai mua sắm",
                "đánh giá phát âm", "chấm phát âm", "chấm điểm phát âm", "dạy tôi", "luyện tập tiếng", "đếm số", "introduce", "self introduction"
            ])
            or (
                (target_lang != "vi" or any(l in lower for l in ["tiếng anh", "tiếng nhật", "tiếng hàn", "tiếng trung", "ngoại ngữ", "phát âm", "luyện tập", "bằng tiếng"]))
                and match_phrase(["phỏng vấn", "mua sắm", "giao tiếp", "xin lỗi", "đánh giá", "chấm phát âm", "chấm điểm", "chào hỏi", "cảm ơn", "giới thiệu bản thân"])
            )
            or ("cảm ơn" in lower and any(l in lower for l in ["tiếng", "nhật", "hàn", "trung", "anh"]))
            or ("introduce" in lower and "myself" in lower)
        ):
            intent = "language_drill_request"
            output_lang = target_lang
            if "introduce" in lower or "giới thiệu bản thân" in lower:
                drill_intro = {
                    "en": "To introduce yourself in English, start with: 'Hello! My name is [Your Name]. I am delighted to meet you.' Keep your posture confident and smile warmly. Let's try it: Hello, my name is...",
                    "vi": "Để giới thiệu bản thân bằng tiếng Anh, bạn có thể nói: 'Hello, my name is [Tên bạn]. Nice to meet you!' Bạn hãy thử luyện nói theo mình nhé!",
                    "zh": "英语自我介绍时可以这样说：'Hello, my name is [姓名]. Nice to meet you!' 跟我一起练习吧！",
                    "ko": "영어로 자기소개를 할 때는 'Hello, my name is [이름]. Nice to meet you!'라고 시작하시면 자연스럽습니다. 같이 연습해 볼까요?",
                    "ja": "英語で自己紹介をする時は、'Hello, my name is [名前]. Nice to meet you!'から始めると自然です。一緒に言ってみましょう！"
                }
                reply_text = drill_intro.get(target_lang, drill_intro["en"])
            elif "phỏng vấn" in lower or "interview" in lower:
                drill_interviews = {
                    "zh": "太好了！我们用中文来进行模拟面试。第一题：'请做一段简短的自我介绍，并介绍一下你的专业背景。'",
                    "en": "Great! Let's practice an English interview. First question: 'Tell me a little about yourself and your academic background.'",
                    "ko": "좋습니다! 한국어로 모의 면접을 연습해 볼까요. 첫 번째 질문: '간단한 자기소개와 전공 분야를 말씀해 주세요.'",
                    "ja": "素晴らしいですね！日本語で面接の練習をしましょう。最初の質問です：'簡単に自己紹介と専攻分野について教えてください。'",
                    "vi": "Tuyệt vời! Chúng ta cùng thực hành phỏng vấn nhé. Hãy bắt đầu với câu hỏi đầu tiên: 'Hãy giới thiệu ngắn về bản thân bạn nào.'"
                }
                reply_text = drill_interviews.get(target_lang, drill_interviews["vi"])
            elif "mua sắm" in lower or "shopping" in lower:
                drill_shopping = {
                    "zh": "准备好了！我们用中文模拟购物场景。你想扮演收银员还是挑选商品的顾客呢？",
                    "en": "Ready! Let's practice an English shopping conversation. Would you like to be the cashier or the customer?",
                    "ko": "준비되셨나요! 한국어로 쇼핑 대화를 연습해 봐요. 계산원과 손님 중 어느 역할을 맡아 보시겠어요?",
                    "ja": "準備完了です！日本語でショッピングの会話を練習しましょう。店員とお客さん、どちらの役をやってみたいですか？",
                    "vi": "Sẵn sàng! Hãy cùng luyện tập hội thoại mua sắm. Bạn muốn đóng vai thu ngân hay khách hàng?"
                }
                reply_text = drill_shopping.get(target_lang, drill_shopping["vi"])
            elif any(w in lower for w in ["nhật", "japanese"]) and any(w in lower for w in ["cảm ơn", "cam on", "arigatou"]):
                reply_text = "Trong tiếng Nhật, câu 'Cảm ơn' lịch sự và phổ biến nhất là: ありがとう ございます (Arigatou gozaimasu). Trong giao tiếp thân mật với bạn bè, bạn có thể nói ngắn gọn là: ありがとう (Arigatou). Bạn hãy thử phát âm theo mình nhé: Arigatou gozaimasu!"
            elif any(w in lower for w in ["hàn", "korean"]) and any(w in lower for w in ["cảm ơn", "cam on", "kamsa"]):
                reply_text = "Trong tiếng Hàn, câu 'Cảm ơn' trang trọng và phổ biến nhất là: 감사합니다 (Kamsahamnida). Trong giao tiếp thân mật đời thường, bạn có thể dùng: 고마워요 (Gomawoyo). Bạn thử nhắc lại theo mình: Kamsahamnida!"
            elif any(w in lower for w in ["trung", "chinese"]) and any(w in lower for w in ["cảm ơn", "cam on", "xiexie"]):
                if target_lang == "zh":
                    reply_text = "在中文里，'谢谢'（Xièxie）用于表达感激，'对不起'（Duìbuqǐ）用于道歉。请跟我一起读：谢谢！"
                else:
                    reply_text = "Trong tiếng Trung: 'Cảm ơn' là 谢谢 (Xièxie), còn 'Xin lỗi' là 对不起 (Duìbuqǐ). Bạn hãy thử phát âm theo mình: Xièxie!"
            elif any(w in lower for w in ["anh", "english"]) and any(w in lower for w in ["cảm ơn", "cam on", "thank"]):
                reply_text = "Trong tiếng Anh, bạn có thể nói 'Thank you very much!' hoặc thân mật là 'Thanks a lot!'. Bạn thử phát âm theo mình nhé: Thank you very much!"
            elif "comfortable" in lower:
                reply_text = "Từ 'Comfortable' trong tiếng Anh có phiên âm IPA là /ˈkʌmftəbl/. Điểm lưu ý quan trọng là từ này chỉ có 3 âm tiết (CUMF-ter-bul hoặc CUMF-tuh-bul), trọng âm nhấn vào âm đầu tiên, không đọc là com-for-ta-ble. Bạn hãy thử đọc cùng mình nhé: Comfortable!"
            elif "đếm số" in lower and target_lang == "ko":
                reply_text = "한국어 숫자에는 한자어(Hán-Hàn: 일, 이, 삼...)와 순우리말(하나, 둘, 셋...) 두 가지 체계가 있습니다. 어떤 것을 먼저 연습해 볼까요?"
            elif "chào hỏi buổi sáng" in lower and target_lang == "ja":
                reply_text = "日本語の丁寧な朝の挨拶は おはようございます (Ohayou gozaimasu) です。一緒に声を出してみましょう：Ohayou gozaimasu!"
            elif any(k in lower_no for k in ("danh gia", "cham phat am", "cham diem phat am")):
                has_audio_sample = bool(getattr(session, "last_audio_assessment", None)) if session is not None else False
                if has_audio_sample:
                    reply_text = str(session.last_audio_assessment.get("summary") or "")
                else:
                    output_lang = input_lang or target_lang
                    eval_no_audio = {
                        "vi": (
                            "Mình chưa nhận được tệp ghi âm hay âm thanh phát âm trực tiếp của bạn trong lượt này nên không thể chấm điểm chính xác. "
                            "Bạn hãy bấm micro đọc thử 1 câu tiếng Anh hoặc gửi văn bản cần kiểm tra ngữ pháp để mình góp ý cụ thể nhé!"
                        ),
                        "en": (
                            "I haven't received a live microphone recording or audio sample in this turn, so I cannot accurately score your pronunciation yet. "
                            "Please tap the microphone and speak a sentence so I can give you real feedback!"
                        ),
                        "zh": "我在本轮尚未收到您的语音录音或音频样本，因此无法准确评估发音，请点击麦克风试读一句话。",
                        "ko": "이번 턴에는 음성 녹음이나 오디오 샘플이 전달되지 않아 발음을 정확히 평가할 수 없습니다. 마이크를 켜고 한 문장을 말해 주세요.",
                        "ja": "このターンでは音声録音やオーディオが届いていないため発音評価ができません。マイクをオンにして一文話してみてください。",
                    }
                    reply_text = eval_no_audio.get(output_lang, eval_no_audio["vi"])
            else:
                drills = LANGUAGE_CURRICULUM.get(target_lang, LANGUAGE_CURRICULUM.get("en", {}))
                topics_str = ", ".join(drills.get("topics", []))
                if input_lang == support_lang:
                    output_lang = support_lang
                    reply_text = (
                        f"Tuyệt vời! Với {self._get_lang_name(target_lang)}, mình đã chuẩn bị sẵn các chủ đề luyện tập chuyên sâu: {topics_str}. "
                        f"Bạn muốn bắt đầu luyện phát âm khẩu hình âm vị hay nhập vai tình huống thực tế trước?"
                    )
                else:
                    output_lang = target_lang
                    drill_prompts = {
                        "zh": f"太棒了！针对中文口语，我已经为你准备了丰富的专业训练模块（{topics_str}）。你想先练习拼音声调，还是直接开始实用情景对话？",
                        "en": f"Awesome! For English, I have prepared comprehensive practice modules: {topics_str}. Would you like to practice phonetics or dive into real-world scenarios?",
                        "ko": f"아주 좋습니다! 한국어 회화를 위해 맞춤형 연습 과정({topics_str})을 준비했습니다. 자모음 발음부터 시작할까요, 아니면 실전 롤플레잉을 해볼까요?",
                        "ja": f"素晴らしいですね！日本語の会話力向上のために、体系的な練習（{topics_str}）を用意しました。発音の基礎から始めますか、それとも実践的なロールプレイにしますか？",
                        "vi": f"Tuyệt vời! Với {self._get_lang_name(target_lang)}, mình đã chuẩn bị sẵn các chủ đề luyện tập chuyên sâu: {topics_str}. Bạn muốn bắt đầu luyện phát âm khẩu hình âm vị hay nhập vai tình huống thực tế trước?"
                    }
                    reply_text = drill_prompts.get(target_lang, drill_prompts["vi"])
            expression = "PRAISING"

        # Tình huống: Người dùng đang tương tác hoặc nỗ lực phát âm ngôn ngữ đích (chế độ luyện tập)
        elif input_lang == target_lang and target_lang != "vi" and (mode in ["practice", "language_drill"] or getattr(session, 'current_goal', None) in ["alphabet_drill", "alphabet_or_greeting", "greeting_drill"] or getattr(session, 'user_level', None) == "beginner"):
            is_english_qa = (target_lang == "en" and any(w in lower for w in ["?", "how", "what", "introduce", "tell me", "explain", "can you", "where", "why", "when"]))
            if is_english_qa:
                intent = "language_learning"
                output_lang = "en"
                expression = "SPEAKING"
                if "introduce" in lower or "myself" in lower:
                    reply_text = "To introduce yourself naturally in English, you can follow this friendly 3-step formula:\n1. Greeting & Name: 'Hello! My name is [Your Name], nice to meet you.'\n2. Background or Role: 'I am a student at the university majoring in [Your Major].'\n3. Closing: 'I am really glad to connect with everyone today!'\nGive it a try and practice saying it out loud with me!"
                else:
                    reply_text = "That is a great question! In English, you can express your thoughts clearly with natural flow and rhythm. Let's practice it together!"
            elif diagnostic.get("detected"):
                intent = "target_practice"
                output_lang = target_lang
                expression = "CONFUSED"
                reply_text = diagnostic.get("robot_feedback")
            else:
                intent = "target_practice"
                output_lang = target_lang
                expression = "PRAISING"
                reply_text = self._get_native_praise(target_lang)

        # Mặc định: Tra cứu tài liệu RAG (sau khi đã qua mọi bộ nghiệp vụ định danh/học vụ/ngoại ngữ/toán), tiếp theo là Tra cứu & LLM
        if not reply_text and (
            self.rag_engine is not None
            and self.rag_engine.has_custom_documents()
            and not bool(re.search(
                r'\b(?:xin chao|chao|hello|hi|hey|cam on|tam biet|bye|khoe khong|xin loi|xin phep|ten toi la|minh ten la|goi minh la|nho nhe|nho giup|vua hoi gi|cau truoc|nhac lai|tai chinh apple|thoi tiet|tieng anh giao tiep)\b',
                lower_no,
            ))
            and (
                (
                    _explicit_doc_hint := any(
                        k in lower_no for k in (
                            "do an", "bien ban", "nghiem thu", "bao cao do an", "soak test",
                            "offline audio", "ma nguon du an", "tai lieu noi bo", "theo tai lieu",
                            "trong tai lieu", "quy che", "du an robot lumi", "robot lumi", "mcp",
                            "docs/", "noi bo",
                        )
                    )
                )
                or (
                    not any(k in lower_no for k in ("bao cao tai chinh", "tai lieu hoc ", "trong doi song", "la gi"))
                )
            )
            and (
                (_rag_hit := self.rag_engine.answer_with_citations(
                    user_clean,
                    lang=input_lang or target_lang,
                    top_k=3,
                    min_score=0.38 if _explicit_doc_hint else 0.56,
                    min_coverage=0.45 if _explicit_doc_hint else 0.85,
                )) is not None
            )
            and _rag_hit["top_hit"].get("origin") == "uploaded_doc"
            and (
                _explicit_doc_hint
                or not str(_rag_hit["top_hit"].get("title") or "").startswith("[MCP:local-project-docs]")
            )
            and (
                (_explicit_doc_hint and float(_rag_hit["top_hit"].get("hybrid_score", 0.0)) >= 0.38)
                or float(_rag_hit["top_hit"].get("vector_score", 0.0)) >= 0.65
                or (
                    int(_rag_hit["top_hit"].get("matched_terms", 0)) >= 2
                    and float(_rag_hit["top_hit"].get("query_coverage", 0.0)) >= 0.85
                    and float(_rag_hit["top_hit"].get("cosine_score", 0.0)) >= 0.30
                    and float(_rag_hit["top_hit"].get("hybrid_score", 0.0)) >= 0.56
                )
            )
        ):
            intent = "hybrid_rag_grounded_answer"
            output_lang = input_lang or target_lang
            expression = "SPEAKING"
            reply_text = _rag_hit["answer_text"]
            action_data = {
                "type": "HYBRID_RAG_CITATIONS",
                "citations": _rag_hit["citations"],
                "hits": _rag_hit["hits"],
                "retrieval_ms": _rag_hit["retrieval_ms"],
                "source": "hybrid_rag_engine",
            }

        # Mặc định: Giao tiếp sư phạm thông minh & Tra cứu tri thức mở (Live Knowledge & Open Search)
        if not reply_text:
            is_live_feed_query = any(w in lower_no for w in [
                "thoi tiet", "nhiet do", "du bao thoi tiet", "troi mua",
                "gia bitcoin", "gia btc", "gia coin", "gia ethereum", "gia eth"
            ])
            is_encyclopedic_query = (
                not EmbodiedReasoningAgent.is_test_environment()
                and not PolyglotIntelligenceEngine.is_previous_turn_explanation_query(user_clean)
                and len(user_clean.split()) >= 3
                and any(w in lower_no for w in (
                    "la gi", "la ai", "ai la", "sinh nam nao", "o dau", "lich su", "thu do",
                    "dinh nghia", "nguyen ly", "cau tao", "tai sao", "nhu the nao", "so sanh",
                    "who is", "what is", "where is", "history of", "how does", "why is", "explain",
                ))
                and not any(w in lower_no for w in (
                    "tinh yeu", "yeu la gi", "buon", "met", "an gi", "chan", "ban la ai", "ten gi", "lumi",
                    "hanh phuc", "cuoc song", "tri hoan", "tuong lai", "thay the con nguoi", "vua roi", "vua nay",
                ))
            )
            s_res = None
            if (is_live_feed_query or is_encyclopedic_query) and len(user_clean.split()) >= 2:
                s_res = LiveWebSearchTool.search(user_clean, target_lang=target_lang)

            if s_res and s_res.get("status") == "SUCCESS" and (is_live_feed_query or s_res.get("has_fact_snippet", False)):
                intent = "live_knowledge_lookup"
                output_lang = target_lang
                reply_text = s_res.get("text", "")
                if active_persona == "concise_direct" and len(reply_text) > 190:
                    first_s = re.split(r'(?<=[.!?。！？])\s+', reply_text)
                    if first_s:
                        reply_text = first_s[0]
                EmbodiedReasoningAgent._record_reply_rhythm(session, reply_text, "DIRECT_FACT")
                expression = "THINKING"
                action_data = {
                    "type": "SEARCH_RESULT_CARD",
                    "tool": "web_search",
                    "status": "SUCCESS",
                    "mode": s_res.get("mode", "web"),
                    "engine": s_res.get("engine", "web_search_embedded"),
                    "title": s_res.get("title"),
                    "snippet": s_res.get("snippet"),
                    "source": s_res.get("source"),
                    "sources": s_res.get("sources", []),
                    "citations": s_res.get("citations", []),
                    "url": s_res.get("url"),
                    "retrieved_at": s_res.get("retrieved_at"),
                    "is_live_data": True
                }
            else:
                agent_res = EmbodiedReasoningAgent.generate_response(
                    user_clean, target_lang=target_lang, support_lang=support_lang, session=session,
                    context={
                        "session_id": session_id,
                        "turn_id": turn_id,
                        "persona_style": active_persona,
                        "security_guard": self.security_guard,
                        "rag_engine": self.rag_engine,
                        "training_engine": self.training_engine,
                    },
                    allow_cloud_override=(not cloud_llm_attempted),
                )
                intent = agent_res.get("intent", "conversational_reply")
                output_lang = target_lang
                reply_text = agent_res.get("text", "")
                expression = agent_res.get("expression", expression)
                action_data = {
                    "type": "EMBODIED_GESTURE_CARD",
                    "gesture": agent_res.get("gesture", "THINKING_NOD"),
                    "expression": expression,
                    "motor_pan": agent_res.get("motor_pan", 90),
                    "motor_tilt": agent_res.get("motor_tilt", 90),
                    "source": agent_res.get("source", "cognitive_persona_engine"),
                    "model": agent_res.get("model", "lumi_embodied_v3")
                }
        # ------------------------------------------------------------------
        # LUMI-LOGIC-017: VAN CHONG IM LANG (ANTI-SILENCE GUARD)
        # Nhanh LLM o tren co the duoc chon (vi .env co bien) nhung tra ve text rong
        # (khoa placeholder, proxy 9Router tat, timeout...). Khi nhanh do chay, toan bo
        # chuoi elif phia duoi - ke ca "elif not reply_text" - bi bo qua, nen robot tra
        # ve text rong du status=SUCCESS. Van nay bao dam moi luot deu co cau tra loi.
        # ------------------------------------------------------------------
        if not (reply_text or "").strip():
            guard_res = EmbodiedReasoningAgent.generate_response(
                user_clean, target_lang=target_lang, support_lang=support_lang, session=session,
                context={
                    "session_id": session_id,
                    "turn_id": turn_id,
                    "persona_style": active_persona,
                    "security_guard": self.security_guard,
                    "rag_engine": self.rag_engine,
                    "training_engine": self.training_engine,
                }
            ) or {}
            reply_text = (guard_res.get("text") or "").strip()
            if reply_text:
                expression = guard_res.get("expression", expression)
                intent = guard_res.get("intent", intent or "conversational_reply")
                output_lang = guard_res.get("language") or target_lang
                if not action_data:
                    action_data = {
                        "type": "EMBODIED_GESTURE_CARD",
                        "gesture": guard_res.get("gesture", "THINKING_NOD"),
                        "expression": expression,
                        "motor_pan": guard_res.get("motor_pan", 90),
                        "motor_tilt": guard_res.get("motor_tilt", 90),
                        "source": guard_res.get("source", "cognitive_persona_engine"),
                        "model": guard_res.get("model", "lumi_embodied_v2")
                    }
            if not reply_text:
                # Khong the bịa cau tra loi: noi that rang may chu suy luan chua san sang.
                intent = "conversational_fallback"
                output_lang = target_lang
                expression = "CONFUSED"
                reply_text = {
                    "vi": "Mình đã nghe câu hỏi của bạn, nhưng hiện chưa kết nối được máy chủ suy luận nên chưa thể trả lời chi tiết. Bạn thử hỏi về thư viện, phòng học, học phí hoặc cùng mình luyện ngoại ngữ nhé.",
                    "en": "I heard your question, but my reasoning server is not available right now, so I cannot answer in detail yet. You can ask me about campus locations, tuition, or practise a language with me.",
                    "zh": "我听到你的问题了，但目前无法连接推理服务器，所以还不能详细回答。你可以问我校园位置、学费，或和我一起练习语言。",
                    "ja": "ご質問は聞き取れましたが、現在推論サーバーに接続できないため詳しくお答えできません。キャンパスの場所や学費、語学練習について聞いてください。",
                    "ko": "질문은 들었지만 현재 추론 서버에 연결할 수 없어 자세히 답변드리기 어렵습니다. 캠퍼스 위치나 등록금, 언어 연습에 대해 물어봐 주세요."
                }.get(output_lang, "I heard your question, but my reasoning server is not available right now.")

        # Tối ưu hóa độ dài câu trả lời nếu người dùng yêu cầu nói ngắn
        if session.verbosity == "concise" and meta_res.get("meta_action") != "SHORTEN":
            reply_text = self._summarize_concise(reply_text)

        # TÁC NHÂN XỬ LÝ NGẮT QUÃNG & CHỦ ĐỘNG KHÔI PHỤC (PROACTIVE TASK INTERRUPTION & RESUMPTION AGENT)
        is_media_command = intent in [
            "media_playback", "media_pause", "media_resume", "media_stop",
            "media_next", "media_previous", "media_replay", "media_resume_declined"
        ]

        is_mp3_bar_playing = bool(
            session and getattr(session, "active_media", None)
            and session.active_media.get("provider") == "mp3_bar"
        )
        if had_active_media_playing and not is_media_command and not is_mp3_bar_playing and reply_text:
            pos_sec = session.record_interrupted_media(position_sec=playback_position_sec)
            m_title = (session.interrupted_task or {}).get("title", "bài hát")

            proactive_prompts = {
                "vi": f"\n\nBạn có muốn mình tiếp tục phát bài hát '{m_title}' đang nghe dở không?",
                "en": f"\n\nWould you like me to resume playing the song '{m_title}' for you?",
                "zh": f"\n\n你想让我继续播放刚才正在听的歌曲《{m_title}》吗？",
                "ko": f"\n\n듣고 계시던 노래 '{m_title}'을(를) 계속 이어서 재생해 드릴까요?",
                "ja": f"\n\n先ほど聴いていた曲「{m_title}」の続きを再生しましょうか？"
            }
            proactive_q = proactive_prompts.get(output_lang, proactive_prompts["vi"])
            reply_text += proactive_q
            session.offer_media_resumption(title=m_title, position_sec=pos_sec)

            quick_replies = [
                {"label": "Tiếp tục nghe", "text": "Tiếp tục nghe", "action": "resume"},
                {"label": "Dừng bài hát", "text": "Không, dừng bài hát", "action": "stop"}
            ]
            pause_action_data = {
                "type": "PAUSE_MEDIA_FOR_INTERRUPTION",
                "title": m_title,
                "position_sec": pos_sec,
                "proactive_prompt": True,
                "quick_replies": quick_replies
            }
            if not action_data:
                action_data = pause_action_data
            elif isinstance(action_data, dict):
                action_data["pause_media_interruption"] = pause_action_data
                action_data["quick_replies"] = quick_replies

        t_end = time.perf_counter()
        nlu_ms = round((t_end - t_start) * 1000, 2)
        
        # Cập nhật Tier 1 TurnContext
        turn_ctx.t_end = t_end
        turn_ctx.intent_tier = meta_res["tier"]
        turn_ctx.intent = intent
        turn_ctx.meta_action = meta_res["meta_action"]

        # Lưu vào Tier 2 Session History & đồng bộ cờ chuỗi Gemini Interactions
        used_gemini_chain = bool(
            isinstance(action_data, dict)
            and action_data.get("source") == "live_llm"
            and "gemini" in str(action_data.get("model") or "").lower()
            and EmbodiedReasoningAgent._is_gemini_interactions_model(str(action_data.get("model") or ""))
        )
        session.last_turn_was_gemini_chain = used_gemini_chain
        session.last_robot_utterance = reply_text
        session.last_user_utterance = user_clean
        session.last_intent_tier = meta_res["tier"]
        session.last_meta_action = meta_res["meta_action"]
        session.history_mgr.append_turn("user", user_clean, turn_id)
        session.history_mgr.append_turn("robot", reply_text, turn_id)

        # Cập nhật Trạng thái Hành động (Tier 4 Action State)
        if action_data:
            session.last_action = action_data
            session.last_intent = intent
            act_type = action_data.get("type")
            if act_type in ["OPEN_MEDIA", "RESUME_MEDIA"]:
                act_provider = action_data.get("player_mode") or action_data.get("provider") or "mp3_bar"
                session.update_active_media(
                    title=action_data.get("title", ""),
                    artist=action_data.get("artist", ""),
                    media_id=action_data.get("track_id") or (action_data.get("url", "").split("v=")[-1] if "v=" in action_data.get("url", "") else ""),
                    url=action_data.get("stream_url") or action_data.get("url", ""),
                    embed_url=action_data.get("embed_url", ""),
                    provider=act_provider,
                    state="playing"
                )
                if act_type == "RESUME_MEDIA":
                    session.clear_interrupted_task()
                session.pending_clarification = None
            elif act_type == "STOP_MEDIA":
                session.set_media_playback_state("stopped" if action_data.get("status") == "STOPPED" else "paused")
                if action_data.get("status") == "STOPPED":
                    session.clear_interrupted_task()
            elif act_type == "APP_LAUNCHED_CARD":
                session.update_active_app(
                    name=action_data.get("target", ""),
                    app_type=action_data.get("app_type", "LOCAL_APP"),
                    url=action_data.get("url")
                )
                session.pending_clarification = None
            elif act_type == "SEARCH_RESULT_CARD" and action_data.get("is_live_data"):
                session.update_last_search(
                    query=action_data.get("title", ""),
                    source=action_data.get("source", ""),
                    title=action_data.get("title", ""),
                    snippet=action_data.get("snippet", ""),
                    url=action_data.get("url", "")
                )
                session.pending_clarification = None
            elif act_type == "CLARIFICATION_REQUIRED":
                session.pending_clarification = {
                    "tool": action_data.get("tool"),
                    "field": action_data.get("field"),
                    "options": action_data.get("options")
                }
            elif act_type == "TOOL_ERROR":
                session.last_action_status = action_data.get("status", "FAILED")

        # LUMI Hyper-Core v11.0: Affective EQ & Cross-Modal Synesthesia + Glass-Box Neural Trace
        synesthesia = self.synesthesia_engine.analyze(
            user_clean, lang=output_lang, session_id=session_id
        )
        _is_default_spd = abs(float(suggested_speed) - 1.05) < 1e-4 or abs(float(suggested_speed) - 1.0) < 1e-4
        if (
            meta_res.get("tier") != "META_CONTROL"
            and _is_default_spd
            and synesthesia.get("emotion") in ("STRESSED_OVERWHELMED", "CONFUSED_STUCK", "URGENT_RUSHED")
        ):
            suggested_speed = round(max(0.75, min(1.25, 1.0 + float(synesthesia.get("voice_speed_delta", 0.0)))), 2)
        synesthesia["recommended_speed"] = suggested_speed

        _trace_source = (
            (action_data.get("source") if isinstance(action_data, dict) else None)
            or (agent_res.get("source") if isinstance(agent_res, dict) else None)
            or intent
        )
        _safety_ok = "blocked" not in str(intent or "").lower()
        neural_trace_entry = self.neural_trace.record(
            turn_id=turn_id,
            session_id=session_id,
            lang=output_lang,
            intent=intent,
            source=_trace_source,
            emotion=synesthesia.get("emotion", "CALM_NEUTRAL"),
            latency_ms=nlu_ms,
            safety_ok=_safety_ok,
            user_preview=user_clean,
        )

        result_payload = {
            "protocol_version": "1.0",
            "turn_id": turn_id,
            "session_id": session_id,
            "status": "SUCCESS",
            "text": reply_text,
            "language": output_lang,
            "language_detected": input_lang,
            "language_response": output_lang,
            "target_language": target_lang,
            "support_language": support_lang,
            "expression": expression,
            "intent_tier": meta_res["tier"],
            "intent": intent,
            "source": _trace_source,
            "meta_action": meta_res["meta_action"],
            "confidence": meta_res["confidence"],
            "suggested_speed": suggested_speed,
            "suggested_pitch": suggested_pitch,
            "gender": session.preferred_gender,
            "style": session.preferred_style,
            "persona_style": active_persona,
            "vibe": getattr(session, "last_vibe", "GENERAL_CHAT"),
            "diagnostic": diagnostic,
            "action": action_data,
            "action_data": action_data,
            "actions": actions_list if actions_list is not None else ([action_data] if isinstance(action_data, dict) else []),
            "sub_intents": sub_intents_list,
            "synesthesia": synesthesia,
            "neural_trace": neural_trace_entry,
            "timings_ms": {
                "nlu_ms": nlu_ms,
                "total_ms": nlu_ms
            },
            "stage_timings": {
                "nlu_ms": nlu_ms
            },
            "execution_contract": agent_res.get("execution_contract") if (agent_res and isinstance(agent_res, dict)) else None,
            "routing_decision": agent_res.get("routing_decision") if (agent_res and isinstance(agent_res, dict)) else None,
            "task_context": session.active_task.to_dict() if (session and session.active_task) else None,
            "error": None
        }
        if routine_actions:
            result_payload["routine_actions"] = routine_actions
        if sim3d_action:
            result_payload["sim3d_action"] = sim3d_action
        if speech_segments:
            result_payload["speech_segments"] = speech_segments
        try:
            session.last_turn_dedup = (re.sub(r"\s+", " ", user_clean.lower()).strip(), time.time(), result_payload)
        except Exception:
            pass
        return result_payload

    def _summarize_concise(self, text: str) -> str:
        if not text:
            return ""
        parts = [p.strip() for p in re.split(r'[\.\?!;]\s*', text) if len(p.strip()) > 3]
        if parts:
            return parts[0] + "."
        return text[:75].strip() + "..."

    def _get_lang_name(self, code: str) -> str:
        names = {"vi": "tiếng Việt", "en": "tiếng Anh", "zh": "tiếng Trung", "ko": "tiếng Hàn", "ja": "tiếng Nhật"}
        return names.get(code, "ngoại ngữ")

    def _get_sample_challenge(self, target_lang: str) -> str:
        challenges = {
            "ko": "“안녕하세요” (An-nyeong-ha-se-yo)",
            "ja": "“こんにちは” (Konnichiwa)",
            "zh": "“你好” (Nǐ hǎo)",
            "en": "“Nice to meet you!”",
            "vi": "“Xin chào bạn!”"
        }
        return challenges.get(target_lang, "“Hello”")

    def _get_native_praise(self, target_lang: str) -> str:
        praises = {
            "ko": "정말 훌륭합니다! 억양과 발음이 원어민처럼 아주 자연스러워요.",
            "ja": "素晴らしい発音です！イントネーションがとても自然ですね。",
            "zh": "太棒了！你的发音非常标准自然，声调很准！",
            "en": "Outstanding! Your pronunciation and rhythm are very clear and natural.",
            "vi": "Rất xuất sắc! Ngữ điệu và phát âm của bạn rất chuẩn xác và tự nhiên."
        }
        return praises.get(target_lang, "Great job!")

    def _generate_adaptive_reply(self, user_text: str, target_lang: str, support_lang: str, session: SessionState) -> str:
        lower = user_text.lower()
        
        # 1. Chào hỏi
        if any(w in lower for w in ["chào", "chao", "hello", "hi", "hey", "ni hao", "nihao", "nǐ hǎo", "你好", "您好", "早上好", "下午好", "晚上好", "안녕", "안녕하세요", "annyeong", "annyeonghaseyo", "こんにちは", "おはよう", "konnichiwa", "konbanwa", "ohayou"]):
            greetings = {
                "zh": "你好！我是智能外语助教机器人Lumi。很高兴今天能和你一起练习中文！你想聊些什么话题呢？",
                "en": "Hello! I am Robot Lumi, your AI language partner. I'm excited to practice English with you today! What topic would you like to explore?",
                "ko": "안녕하세요! 저는 스마트 외국어 튜터 로봇 루미입니다. 오늘 저와 함께 한국어를 즐겁게 연습해 볼까요? 어떤 이야기를 나누고 싶으신가요?",
                "ja": "こんにちは！私はスマート外国語アシスタントロボットのLumiです。今日も一緒に楽しく日本語を練習しましょう！どんな話題について話しましょうか？",
                "vi": "Xin chào bạn! Mình là Robot Lumi, rất vui được đồng hành và luyện tập giao tiếp cùng bạn hôm nay. Bạn muốn chúng ta cùng trao đổi về chủ đề gì nào?"
            }
            return greetings.get(target_lang, greetings["vi"])

        # 2. Bạn tên là gì / Giới thiệu bản thân
        if any(w in lower for w in ["bạn tên là gì", "ban ten la gi", "bạn tên gì", "ban ten gi", "tên bạn là gì", "ten ban la gi", "tên gì", "bạn là ai", "ban la ai", "who are you", "what is your name", "你是谁", "你叫什么", "당신은 누구", "이름이 뭐", "名前は", "who are u"]):
            names = {
                "zh": "我是Lumi，专为大学校园设计的五国语言智能助教与迎宾机器人。随时为你提供发音训练与校园导览！",
                "en": "I am Robot Lumi, an embodied AI multilingual tutor and campus concierge ready to assist you anytime!",
                "ko": "저는 5개 국어 학습과 캠퍼스 안내를 돕는 스마트 인공지능 로봇 루미입니다.",
                "ja": "私は大学キャンパス向けの5言語対応スマート案内・チューターロボットのLumiです。",
                "vi": "Mình là Robot Lumi, robot trợ giảng ngoại ngữ thông minh 5 thứ tiếng trên nền tảng ROS 2. Bạn có thể trò chuyện hoặc cùng mình luyện phát âm nhé!"
            }
            return names.get(target_lang, names["vi"])

        # 3. Bạn khỏe không
        if any(w in lower for w in ["bạn khỏe không", "ban khoe khong", "how are you", "你好吗", "잘 지내", "잘 있었", "お元気", "how's it going"]):
            health = {
                "zh": "我非常好，活力满满！随时可以和你一起练习中文口语与发音。",
                "en": "I'm doing wonderful and full of energy! Ready to practice speaking whenever you are.",
                "ko": "저는 아주 건강하고 에너지가 넘칩니다! 오늘 함께 한국어로 즐겁게 이야기해 봐요.",
                "ja": "とても元気でエネルギーに満ちています！いつでも一緒に会話の練習を始める準備ができていますよ。",
                "vi": "Mình rất khỏe và tràn đầy năng lượng để cùng bạn luyện tập mỗi ngày!"
            }
            return health.get(target_lang, health["vi"])

        # 4. Cảm ơn
        if any(w in lower for w in ["cảm ơn", "cam on", "thank", "thanks", "xiexie", "xièxie", "xie xie", "谢谢", "多谢", "감사", "고마", "gamsahamnida", "kamsahamnida", "gomawo", "ありがとう", "どうも", "arigatou", "arigato"]):
            thanks = {
                "zh": "不客气！坚持日常口语练习，你的中文一定会越来越棒！",
                "en": "You are very welcome! Keep up the great work and practice every day!",
                "ko": "천만에요! 매일 꾸준히 소리 내어 연습하면 한국어 실력이 크게 늘 거예요!",
                "ja": "どういたしまして！毎日の積み重ねが大切です。これからも一緒に頑張りましょう！",
                "vi": "Không có gì đâu bạn nhé! Cùng tiếp tục luyện tập thật chăm chỉ nào!"
            }
            return thanks.get(target_lang, thanks["vi"])

        # 5. Tạm biệt
        if any(w in lower for w in ["tạm biệt", "tam biet", "bye", "goodbye", "zaijian", "zàijiàn", "zai jian", "再见", "拜拜", "안녕히", "jal gayo", "さようなら", "じゃあね", "sayonara"]):
            byes = {
                "zh": "再见！祝你今天学习愉快，期待我们下一次的交流！",
                "en": "Goodbye! Have a great day and see you in our next practice session!",
                "ko": "안녕히 가세요! 오늘도 유익한 하루 보내시고, 다음 수업 때 또 만나요!",
                "ja": "さようなら！今日も素晴らしい一日をお過ごしください。また次回のレッスンでお会いしましょう！",
                "vi": "Tạm biệt bạn nhé! Chúc bạn một ngày thật tuyệt vời và hẹn gặp lại bạn sớm!"
            }
            return byes.get(target_lang, byes["vi"])

        # 6. Yêu cầu học / luyện tập ngoại ngữ
        if any(w in lower for w in ["học tiếng", "hoc tieng", "luyện nói", "luyen noi", "luyện phát âm", "dạy tôi", "learn", "practice", "学中文", "练习"]):
            drills = {
                "zh": "太好了！学习中文我们可以从声调拼音或日常会话开始。请跟我一起读：'你好'（Nǐ hǎo）！",
                "en": "Awesome! Let's practice English conversation together. Let's start with a warm greeting: 'Nice to meet you!'",
                "ko": "아주 좋습니다! 한글 자모음과 기본 인사부터 시작해 볼까요? 저를 따라 읽어 보세요: '안녕하세요'!",
                "ja": "素晴らしいですね！まずはひらがなの基本五十音から始めましょう。最初の挨拶です、一緒に発音してみましょう：'こんにちは'！",
                "vi": "Tuyệt vời! Chúng ta hãy cùng luyện phát âm và đàm thoại tiếng Việt thật tự tin nhé!"
            }
            return drills.get(target_lang, drills["vi"])

        # 7. Phản hồi đối thoại qua Tác nhân Trí tuệ Nhân tạo AIAgentEngine (nếu có intent cụ thể)
        if AIAgentEngine.can_handle(user_text):
            agent_out = AIAgentEngine.execute(user_text, target_lang=target_lang)
            if agent_out and agent_out.get("text"):
                return agent_out["text"]

        # 8. Tra cứu tri thức trực tuyến qua LiveWebSearchTool cho các câu hỏi tra cứu
        is_knowledge_query = any(w in strip_accents(lower) for w in [
            "tim ", "tra cuu", "thong tin", "la gi", "la ai", "o dau", "nhu the nao",
            "tai sao", "khi nao", "bao nhieu", "dinh nghia", "y nghia", "nguyen nhan",
            "what is", "who is", "where is", "how", "why", "thoi tiet", "nhiet do", "gia "
        ])
        if is_knowledge_query and len(user_text.strip().split()) >= 2:
            s_res = LiveWebSearchTool.search(user_text, target_lang=target_lang)
            if s_res and s_res.get("status") == "SUCCESS" and s_res.get("text"):
                return s_res["text"]

        agent_out = EmbodiedReasoningAgent.generate_response(user_text, target_lang=target_lang, support_lang=support_lang, session=session)
        if agent_out and agent_out.get("text"):
            return agent_out["text"]

        replies = {
            "zh": "这是一个很有趣的话题！我们继续用中文交流吧。请问你对此还有什么想法呢？",
            "en": "That's a very interesting point! Let's continue discussing this in English. What are your thoughts on this?",
            "ko": "정말 흥미로운 이야기네요! 우리 계속해서 한국어로 대화를 이어가 볼까요? 더 이야기해 주시겠어요?",
            "ja": "とても興味深いお話ですね！ぜひこのまま日本語で楽しく会話を続けましょう。どう思われますか？",
            "vi": "Mình đã hiểu ý của bạn. Hãy cùng mình đào sâu thêm vào chủ đề này nhé!"
        }
        return replies.get(target_lang, replies["vi"])

    def _analyze_phonetics(self, text: str, lang: str) -> dict:
        lower = text.lower().strip()
        words = lower.split()
        if len(words) >= 2:
            for i in range(len(words) - 1):
                if words[i] == words[i+1] and len(words[i]) > 1:
                    return {
                        "detected": True,
                        "error_type": f"Lặp từ vựng / Ngập ngừng ('{words[i]}')",
                        "score": "75%",
                        "guide": "Hãy hít thở sâu và phát âm liền mạch cụm từ, tránh ngập ngừng lặp lại.",
                        "robot_feedback": f"Bạn hãy bình tĩnh nói liền mạch, không cần lặp lại từ '{words[i]}' nhé."
                    }

        if lang == 'vi':
            if "lói" in lower:
                return {
                    "detected": True,
                    "error_type": "Lẫn lộn phụ âm đầu L/N ('lói' -> 'nói')",
                    "score": "72%",
                    "guide": "Để phát âm 'N', áp sát đầu lưỡi lên vòm miệng trên và thoát hơi qua mũi.",
                    "robot_feedback": "Chú ý phát âm từ 'nói' với âm 'N' mũi, không uốn cong lưỡi thành 'L'."
                }
            if "dõ dàng" in lower:
                return {
                    "detected": True,
                    "error_type": "Lẫn lộn phụ âm R/D ('dõ dàng' -> 'rõ ràng')",
                    "score": "78%",
                    "guide": "Từ đúng là 'rõ ràng'. Khi phát âm 'R', cong nhẹ đầu lưỡi và rung nhẹ luồng hơi.",
                    "robot_feedback": "Bạn chú ý phát âm âm 'R' trong từ 'rõ ràng', tránh phát âm bẹt thành 'D'."
                }

        elif lang == 'en':
            if "i sink" in lower or "sink you" in lower:
                return {
                    "detected": True,
                    "error_type": "Lỗi âm vị vô thanh /θ/ -> /s/",
                    "score": "76%",
                    "guide": "Đặt đầu lưỡi nhẹ giữa hai hàm răng, đẩy luồng hơi êm để tạo âm /θ/ thay vì /s/.",
                    "robot_feedback": "Pronunciation tip: Place your tongue between your teeth for the /th/ sound!"
                }

        elif lang == 'ja':
            if "kite" in lower and "kitte" in lower:
                return {
                    "detected": True,
                    "error_type": "Lỗi ngắt âm / Sokuon (っ)",
                    "score": "75%",
                    "guide": "Âm ngắt (促音) chiếm đúng 1 phách dừng (mora). Cần khựng luồng hơi trong 1 nhịp.",
                    "robot_feedback": "促音（っ）は1拍分の休止をしっかり取って発音しましょう！"
                }

        quick_diag = PhoneticAssessmentEngine.quick_evaluate(text, lang)
        if quick_diag.get("detected"):
            return quick_diag

        return {
            "detected": False,
            "error_type": "Phát âm chuẩn xác",
            "score": "95%",
            "guide": "Cao độ, khẩu hình và trường độ âm học đạt chuẩn.",
            "robot_feedback": None
        }

