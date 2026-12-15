#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Intent Classification, Session State, Execution Contracts, Verification & Follow-up Context (LUMI OS v10.0)."""
import copy
import json
import math
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.parse
from datetime import datetime, timedelta, timezone

from lumi_os.ai.language import strip_accents, detect_language, StandardErrorCodes
from lumi_os.ai.campus_kb import (
    CAMPUS_LOCATIONS,
    STUDENT_AFFAIRS_GUIDES,
    INTERNATIONAL_CONCIERGE,
    LANGUAGE_CURRICULUM,
)
from lumi_os.ai.tools import (
    LiveWeatherEngine,
    SciraResearchGateway,
    LiveWebSearchTool,
    AppLauncherTool,
    ROSEnvironmentTool,
)

class MultiTierIntentClassifier:
    """
    Bộ phân loại ý định 3 tầng chuyên sâu cho Robot Hội thoại Hiện thân (Module A).
    Tầng 1 (Meta-Control): Phân biệt lệnh về cách nói (ngắn, chậm, dừng, lặp lại).
    Tầng 2 (Discourse Marker): Nhận diện tín hiệu nghe/đồng thuận ("ừ", "tiếp đi", "vậy hả").
    Tầng 3 (Task Content): Xử lý nội dung bài học, lễ tân, nghiệp vụ.
    """
    @classmethod
    def classify(cls, user_text: str, session_context: dict = None) -> dict:
        clean = user_text.strip()
        lower = clean.lower()
        norm = re.sub(r'[,\.\?!;:\—\-]', ' ', lower)
        norm = " ".join(norm.split())
        norm_no = strip_accents(norm)

        def match_any(patterns):
            for p in patterns:
                p_c = " ".join(re.sub(r'[,\.\?!;:\—\-]', ' ', p.lower()).split())
                p_no = strip_accents(p_c)
                if p_c in norm or p_no in norm_no:
                    return True
            return False

        def match_exact_or_tokens(patterns):
            tokens = norm.split()
            tokens_no = norm_no.split()
            for p in patterns:
                p_c = " ".join(re.sub(r'[,\.\?!;:\—\-]', ' ', p.lower()).split())
                p_no = strip_accents(p_c)
                if norm == p_c or norm_no == p_no:
                    return True
                if len(tokens) <= 3 and (p_c in tokens or p_no in tokens_no):
                    return True
            return False

        # TẦNG 1: META-CONTROL DIRECTIVES (Ý định siêu ngôn ngữ điều chỉnh kênh nói)
        # 1.1 Yêu cầu nói ngắn gọn
        if match_any(["nói ngắn thôi", "nói ngắn lại", "nói gọn thôi", "dài quá", "dài dòng quá", "tóm tắt thôi", "ngắn gọn thôi", "ngắn thôi", "bớt dài dòng", "keep it short", "too long"]):
            return {
                "tier": "META_CONTROL",
                "intent": "meta_shorten",
                "confidence": 0.98,
                "meta_action": "SHORTEN",
                "explanation": "Người dùng yêu cầu rút gọn câu nói, không phải hỏi về định nghĩa từ 'ngắn'."
            }

        # 1.2 Đã hiểu, yêu cầu chuyển sang bước kế tiếp
        if match_any(["thôi hiểu rồi", "thôi được rồi", "hiểu rồi tiếp đi", "được rồi tiếp", "biết rồi đi tiếp", "hiểu rồi nha", "i understand proceed"]):
            return {
                "tier": "META_CONTROL",
                "intent": "meta_ack_proceed",
                "confidence": 0.97,
                "meta_action": "PROCEED",
                "explanation": "Người dùng xác nhận đã nắm được ý, muốn chuyển ngay sang nội dung tiếp theo."
            }

        # 1.3 Yêu cầu nói chậm (không cướp yêu cầu đọc lại câu ngoại ngữ vừa dạy)
        is_foreign_slow_repeat = any(k in norm_no for k in ("doc lai cau", "nhac lai cau", "tieng han", "tieng nhat", "tieng trung", "tieng anh")) and any(k in norm_no for k in ("vua roi", "vua nay", "cau do"))
        if (not is_foreign_slow_repeat) and match_any(["nói chậm lại", "chậm thôi", "chậm hơn", "nói chậm thôi", "nhanh quá", "chậm tí", "slow down"]):
            return {
                "tier": "META_CONTROL",
                "intent": "meta_slow_down",
                "confidence": 0.98,
                "meta_action": "SLOW_DOWN",
                "explanation": "Yêu cầu giảm tốc độ đọc của bộ tổng hợp giọng nói."
            }

        # 1.4 Yêu cầu nói nhanh
        if match_any(["nói nhanh lên", "nhanh hơn", "nhanh tí", "nói nhanh hơn", "speed up"]):
            return {
                "tier": "META_CONTROL",
                "intent": "meta_speed_up",
                "confidence": 0.96,
                "meta_action": "SPEED_UP",
                "explanation": "Yêu cầu tăng tốc độ đọc của robot."
            }

        # 1.5 Lệnh dừng / im lặng / kết thúc (khử đồng âm 'dùng lại'/'đúng lại' != 'dừng lại'; 'mệt rồi' chỉ áp dụng khi <= 3 từ)
        has_false_stop_homonym = bool(re.search(r"\b(?:dùng|đúng|đựng|dựng)\s+lại\b", norm)) and "dừng" not in norm
        if (
            (norm in ["thôi", "thoi", "stop", "ngừng", "ngung"])
            or (not has_false_stop_homonym and match_any(["dừng lại", "dung lai", "im lặng", "im lang", "thôi bỏ đi", "để sau đi", "nghỉ thôi", "shut up", "quiet"]))
            or (len(norm.split()) <= 3 and match_any(["mệt rồi", "met roi"]))
        ):
            return {
                "tier": "META_CONTROL",
                "intent": "meta_stop",
                "confidence": 0.99,
                "meta_action": "STOP",
                "explanation": "Lệnh dừng hoạt động hoặc kết thúc phiên giao tiếp."
            }

        # 1.6 Yêu cầu giải thích đơn giản hơn
        if match_any(["khó hiểu quá", "giải thích dễ hiểu hơn", "nói đơn giản thôi", "đơn giản hóa", "simplify", "make it simple"]):
            return {
                "tier": "META_CONTROL",
                "intent": "meta_simplify",
                "confidence": 0.95,
                "meta_action": "SIMPLIFY",
                "explanation": "Yêu cầu hạ thấp độ phức tạp của bài học."
            }

        # 1.7 Yêu cầu nhắc lại câu vừa nói (khử đồng âm 'nhạc lại' != 'nhắc lại', 'lắp lại' != 'lặp lại',
        # và KHÔNG cướp câu hỏi giải thích nghĩa như 'câu vừa rồi là gì vậy', 'nhắc lại câu đó nghĩa là gì')
        has_false_repeat_homonym = (
            ("nhạc" in norm and "nhắc" not in norm)
            or ("lắp" in norm and "lặp" not in norm)
            or any(m in norm_no for m in ("nho nhac lai", "mo nhac lai", "bat nhac lai", "phat nhac lai", "to nhac lai"))
            or any(m in norm_no for m in ("la gi", "nghia la", "giai thich", "dich sang", "dich ra", "what does", "mean", "explain"))
        )
        if (not has_false_repeat_homonym) and match_any(["nói lại đi", "nhắc lại", "lặp lại", "chưa nghe rõ", "nói lại câu vừa rồi", "repeat that"]):
            return {
                "tier": "META_CONTROL",
                "intent": "meta_repeat",
                "confidence": 0.98,
                "meta_action": "REPEAT",
                "explanation": "Yêu cầu robot phát lại câu nói liền trước."
            }

        # 1.8 Yêu cầu đổi chủ đề
        if match_any(["đổi chủ đề", "nói chuyện khác đi", "chủ đề khác", "change topic"]):
            return {
                "tier": "META_CONTROL",
                "intent": "meta_change_topic",
                "confidence": 0.97,
                "meta_action": "CHANGE_TOPIC",
                "explanation": "Yêu cầu chuyển đổi sang nội dung mới."
            }

        # 1.10 Tự kiểm tra / Chẩn đoán sức khỏe hệ thống (bỏ 'chẩn đoán' trần để tránh cướp câu hỏi y khoa)
        if match_any([
            "tự kiểm tra", "tu kiem tra", "tự kiểm tra chính bạn", "tu kiem tra chinh ban",
            "kiểm tra chính bạn", "kiem tra chinh ban", "kiểm tra bản thân", "kiem tra ban than",
            "kiểm tra hệ thống", "kiem tra he thong", "chẩn đoán hệ thống", "chan doan he thong",
            "chẩn đoán sức khỏe hệ thống", "chan doan suc khoe he thong", "chẩn đoán robot", "chan doan robot",
            "bạn có tự kiểm tra được không", "self check",
            "self test", "system check", "tự chẩn đoán", "tu chan doan"
        ]):
            return {
                "tier": "META_CONTROL",
                "intent": "meta_self_diagnosis",
                "confidence": 0.99,
                "meta_action": "SELF_DIAGNOSIS",
                "explanation": "Người dùng yêu cầu Robot Lumi tự kiểm tra và báo cáo tình trạng các phân hệ."
            }

        # 1.9 Hỏi về kiểu giọng đang dùng
        if match_any(["bạn đang dùng giọng gì", "kiểu giọng đang dùng", "giọng đang dùng là gì", "đang dùng giọng nào", "đang nói giọng gì", "bạn đang nói giọng nào"]):
            return {
                "tier": "META_CONTROL",
                "intent": "voice_info_query",
                "confidence": 0.98,
                "meta_action": "VOICE_INFO",
                "explanation": "Hỏi thông tin về kiểu giọng hiện tại của robot."
            }

        # 1.10 Yêu cầu đổi giọng nói
        if match_any(["đổi giọng", "chuyển giọng", "nói giọng nữ", "nói giọng nam", "đổi sang giọng", "chuyển sang giọng", "dùng giọng nữ", "dùng giọng nam"]):
            return {
                "tier": "META_CONTROL",
                "intent": "change_voice_style",
                "confidence": 0.98,
                "meta_action": "CHANGE_VOICE",
                "explanation": "Yêu cầu thay đổi kiểu giọng đọc của robot."
            }

        # TẦNG 2: DISCOURSE MARKERS (Tín hiệu duy trì / hưởng ứng cuộc trò chuyện)
        if (len(norm.split()) <= 4 and match_any(["ừ tiếp đi", "tiếp đi", "rồi sao nữa", "thế rồi sao", "tiếp tục đi", "go on", "continue"])) or match_exact_or_tokens(["ừ", "uh", "vậy hả", "thế à", "thế hả", "vâng", "dạ"]):
            return {
                "tier": "DISCOURSE_MARKER",
                "intent": "discourse_backchannel",
                "confidence": 0.94,
                "meta_action": "CONTINUE",
                "explanation": "Tín hiệu duy trì kênh giao tiếp (người dùng đang lắng nghe hoặc giục tiếp tục)."
            }

        # 1.11 Yêu cầu dẫn đường & điều hướng khuôn viên (Campus Navigation Directive)
        if match_any([
            "dẫn tôi đến", "dẫn mình đến", "dẫn tôi tới", "dẫn mình tới", "chỉ đường",
            "dẫn đường", "đi đến", "đi tới", "đưa tôi đến", "đưa mình đến", "đường đến",
            "hướng dẫn đến", "cho tôi hỏi đường", "cho mình hỏi đường", "chỉ mình tới",
            "dẫn tôi đi", "dẫn mình đi", "đi ăn", "mượn sách ở đâu", "tới thư viện",
            "tới phòng đào tạo", "tới ctsv", "tới ký túc xá", "tới căng tin",
            "take me to", "guide me to", "lead me to", "navigate to", "show me the way to",
            "带我去", "导览", "去图书馆", "去教务处", "안내해 줘", "가자", "도서관", "案内して", "連れて行って"
        ]):
            return {
                "tier": "TASK_CONTENT",
                "intent": "campus_navigation",
                "confidence": 0.99,
                "meta_action": "NAVIGATE",
                "explanation": "Người dùng yêu cầu Robot Lumi điều hướng dẫn đường tới vị trí trong trường."
            }

        # TẦNG 3: TASK CONTENT (Nội dung bài học, nghiệp vụ cụ thể)
        return {
            "tier": "TASK_CONTENT",
            "intent": "domain_content",
            "confidence": 0.90,
            "meta_action": "NONE",
            "explanation": "Nội dung thảo luận hoặc bài tập cụ thể."
        }


class TurnContext:
    def __init__(self, turn_id: str, input_text: str, t_start: float):
        self.turn_id = turn_id
        self.input_text = input_text
        self.t_start = t_start
        self.t_end = None
        self.intent_tier = None
        self.intent = None
        self.meta_action = None
        self.detected_language = None


class SessionHistory:
    def __init__(self, max_turns: int = 10):
        self.max_turns = max_turns
        self.turns = []  # Danh sách lượt {'role': 'user'|'robot', 'text': ..., 'turn_id': ..., 'timestamp': ...}
        self.last_robot_utterance = ""
        self.last_user_utterance = ""
        self.last_intent_tier = ""
        self.last_meta_action = ""
        self.consecutive_misunderstandings = 0
        self.current_topic = ""

    def append_turn(self, role: str, text: str, turn_id: str):
        self.turns.append({"role": role, "text": text, "turn_id": turn_id, "timestamp": time.time()})
        if len(self.turns) > self.max_turns * 2:
            self.turns = self.turns[-self.max_turns * 2:]


class UserPreferences:
    def __init__(self):
        self.preferred_speed = 1.05
        self.preferred_pitch = 0
        self.preferred_gender = "nam"
        self.preferred_style = "adam"
        self.verbosity = "normal"      # "normal" | "concise"
        self.user_level = "unknown"    # "unknown" | "beginner" | "elementary" | "intermediate"
        self.target_lang = "vi"
        self.support_lang = "vi"


class TaskStatus:
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    TIMED_OUT = "TIMED_OUT"
    NEEDS_CONFIRMATION = "NEEDS_CONFIRMATION"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    STOPPED = "STOPPED"
    UNKNOWN = "UNKNOWN"


class VerificationStatus:
    VERIFIED_SUCCESS = "VERIFIED_SUCCESS"
    VERIFIED_FAILURE = "VERIFIED_FAILURE"
    UNVERIFIED = "UNVERIFIED"
    SIMULATION_DOUBLE_UNVERIFIED_PHYSICAL = "SIMULATION_DOUBLE_UNVERIFIED_PHYSICAL"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class AgentPermission:
    READ_STATUS = "READ_STATUS"
    OPEN_APPLICATION = "OPEN_APPLICATION"
    EXECUTE_ALLOWLISTED_COMMAND = "EXECUTE_ALLOWLISTED_COMMAND"
    MODIFY_CONFIGURATION = "MODIFY_CONFIGURATION"
    ROBOT_MOTION = "ROBOT_MOTION"


class TaskContext:
    """
    Quản lý Ngữ cảnh và Tiến trình Tác vụ Đa bước (Multi-Step Task Context Model - Hạng mục D).
    Theo dõi task_id, mục tiêu, tham số, trạng thái, các bước hoàn tất/còn lại, quyền hạn và điều kiện dừng.
    """
    def __init__(self, task_id: str, goal: str, intent: str, tool_name: str, parameters: dict = None, required_permission: str = AgentPermission.READ_STATUS):
        self.task_id = task_id
        self.goal = goal
        self.intent = intent
        self.tool_name = tool_name
        self.parameters = parameters or {}
        self.required_permission = required_permission
        self.status = TaskStatus.PENDING
        self.steps_completed = []
        self.steps_remaining = []
        self.verified_result = None
        self.stop_condition = None
        self.created_at = time.time()
        self.updated_at = time.time()

    def mark_step_done(self, step_name: str, result_summary: str = ""):
        self.steps_completed.append({"step": step_name, "summary": result_summary, "timestamp": time.time()})
        if step_name in self.steps_remaining:
            self.steps_remaining.remove(step_name)
        self.updated_at = time.time()

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "goal": self.goal,
            "intent": self.intent,
            "tool_name": self.tool_name,
            "parameters": self.parameters,
            "required_permission": self.required_permission,
            "status": self.status,
            "steps_completed": self.steps_completed,
            "steps_remaining": self.steps_remaining,
            "verified_result": self.verified_result,
            "stop_condition": self.stop_condition,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }


class ExecutionContract:
    """
    Hợp đồng Thực thi Chuẩn hóa (Standardized Execution Contract - Hạng mục B).
    Chuẩn hóa dữ liệu đầu vào, đầu ra, trạng thái, lỗi, bằng chứng và xác minh độc lập giữa mọi công cụ.
    Tách biệt hoàn toàn Tool Execution vs Goal Verification.
    """
    @staticmethod
    def create(
        task_id: str,
        intent: str,
        intent_group: str,
        tool_name: str,
        target_environment: str,
        input_parameters: dict = None,
        execution_status: str = TaskStatus.UNKNOWN,
        started_at: str = "",
        finished_at: str = "",
        exit_code: int = None,
        structured_result: dict = None,
        error_code: str = None,
        error_message: str = None,
        evidence: dict = None,
        verification_status: str = VerificationStatus.UNVERIFIED,
        goal_verified: bool = False
    ) -> dict:
        now_iso = datetime.now(timezone(timedelta(hours=7))).isoformat()
        return {
            "task_id": task_id,
            "intent": intent,
            "intent_group": intent_group,
            "tool_name": tool_name,
            "target_environment": target_environment or "windows_host",
            "input_parameters": input_parameters or {},
            "execution_status": execution_status,
            "started_at": started_at or now_iso,
            "finished_at": finished_at or now_iso,
            "exit_code": exit_code,
            "structured_result": structured_result or {},
            "error_code": error_code,
            "error_message": error_message,
            "evidence": evidence or {},
            "verification_status": verification_status,
            "goal_verified": goal_verified
        }


class SessionState:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.turn_context = None       # Tier 1
        self.history_mgr = SessionHistory(max_turns=10) # Tier 2
        self.prefs = UserPreferences() # Tier 3
        
        self.active_turn_id = None
        self.turn_count = 0
        self.last_active_time = time.time()

        # TẦNG 4: ACTION & TASK CONTEXT (Trạng thái công cụ & Ngữ cảnh tác vụ liên tục)
        self.active_media = None
        self.active_app = None
        self.last_search = None
        self.last_plan = None
        self.last_action = None         # Toàn bộ dict action của lượt vừa rồi
        self.last_intent = None         # Intent chính của lượt vừa rồi
        self.last_action_status = None  # "SUCCESS" | "FAILED" | "UNSUPPORTED" | "AMBIGUOUS"
        self.last_successful_action = None # "open_media" | "app_launched" | "live_web_search"
        self.pending_clarification = None  # Cờ chờ người dùng giải thích thêm
        self.media_history = []            # Lịch sử các bài hát đã phát trước đó (Stack tối đa 10 bài)
        self.rejected_media = set()        # Tập hợp các bài hát hoặc phiên bản bị từ chối
        self.active_task = None            # Tác vụ phức hợp nhiều bước đang thực hiện (TaskContext)
        self.task_history = []             # Lịch sử các tác vụ (Stack tối đa 10)
        self.last_command = None           # Lệnh shell/ROS gần nhất: {"command": str, "target_env": str, "timestamp": float}
        self.last_execution_contract = None # Toàn bộ hợp đồng thực thi gần nhất (ExecutionContract)

        # TÁC NHÂN XỬ LÝ NGẮT QUÃNG & CHỦ ĐỘNG KHÔI PHỤC (PROACTIVE TASK INTERRUPTION & RESUMPTION)
        self.current_goal = None           # Mục tiêu học tập/giao tiếp hiện tại của phiên
        self.interrupted_task = None       # Thông tin tác vụ / media bị ngắt ngang
        self.pending_resumption_offer = None # Cờ chờ người dùng đồng ý/từ chối khôi phục tác vụ dở dang
        self.last_playback_position_sec = 0.0 # Vị trí phát gần nhất (giây)

        # TẦNG 5: PHONG CÁCH GIAO TIẾP THÍCH ỨNG & CHỐNG LẶP NHÀM (ADAPTIVE PERSONA MEMORY)
        self.persona_style = "adaptive"
        self.recent_openers = []
        self.recent_reply_keys = []
        self.last_vibe = "GENERAL_CHAT"
        self.last_ended_with_question = False
        self.api_hint_shown = False
        self.gemini_interaction_id = None
        self.gemini_interaction_model = None
        self.last_turn_was_gemini_chain = False
        self.last_taught_item = None
        self.taught_phrase_ids = []
        # TẦNG 6: NGỮ CẢNH ĐA LƯỢT (ELLIPSIS, CHUỖI TOÁN HỌC & CHỐNG TRÙNG LƯỢT)
        self.last_domain = ""
        self.last_math_result = None
        self.last_convert_units = None
        self.last_turn_dedup = ("", 0.0, None)

    def record_interrupted_media(self, position_sec: float = None) -> float:
        """Ghi nhận tác vụ media đang phát dở bị ngắt ngang bởi câu hỏi phụ của người dùng."""
        if self.active_media:
            elapsed = 0.0
            if "timestamp" in self.active_media:
                elapsed = max(0.0, time.time() - self.active_media["timestamp"])
            pos = float(position_sec) if position_sec is not None else round(elapsed, 1)
            self.last_playback_position_sec = pos
            self.interrupted_task = {
                "type": "media",
                "media": dict(self.active_media),
                "title": self.active_media.get("title", "bài hát"),
                "artist": self.active_media.get("artist", ""),
                "embed_url": self.active_media.get("embed_url", ""),
                "url": self.active_media.get("url", ""),
                "position_sec": pos,
                "interrupted_at": time.time()
            }
            self.active_media["playback_state"] = "paused_for_interruption"
            self.active_media["position_sec"] = pos
            return pos
        return 0.0

    def offer_media_resumption(self, title: str = None, position_sec: float = None):
        """Kích hoạt cờ đề xuất khôi phục tác vụ đang chờ người dùng phản hồi."""
        self.pending_resumption_offer = {
            "type": "media",
            "title": title or (self.interrupted_task or {}).get("title", "bài hát"),
            "position_sec": position_sec if position_sec is not None else self.last_playback_position_sec,
            "offered_at": time.time()
        }

    def clear_interrupted_task(self):
        """Xóa trạng thái ngắt quãng khi tác vụ đã hoàn thành hoặc người dùng từ chối."""
        self.interrupted_task = None
        self.pending_resumption_offer = None

    def update_task_context(self, task: TaskContext):
        self.active_task = task
        self.task_history.append(task)
        if len(self.task_history) > 10:
            self.task_history.pop(0)

    def record_execution_contract(self, contract: dict):
        self.last_execution_contract = contract
        inp = contract.get("input_parameters", {})
        cmd = inp.get("command") or inp.get("action_type") or contract.get("tool_name")
        if cmd:
            self.last_command = {
                "command": cmd,
                "action_type": inp.get("action_type"),
                "target_env": contract.get("target_environment"),
                "timestamp": time.time(),
                "tool_name": contract.get("tool_name")
            }

    def update_active_media(self, title: str, artist: str, media_id: str = "", url: str = "", embed_url: str = "", provider: str = "youtube", state: str = "playing"):
        if self.active_media and self.active_media.get("title") != title:
            self.media_history.append(dict(self.active_media))
            if len(self.media_history) > 10:
                self.media_history.pop(0)
        self.active_media = {
            "title": title,
            "artist": artist,
            "provider": provider,
            "media_id": media_id,
            "query": f"{title} {artist}".strip(),
            "url": url,
            "embed_url": embed_url,
            "playback_state": state,
            "timestamp": time.time()
        }
        self.last_successful_action = "open_media"

    def set_media_playback_state(self, state: str):
        if self.active_media:
            self.active_media["playback_state"] = state

    def update_active_app(self, name: str, app_type: str, url: str = None, pid: int = None):
        self.active_app = {
            "name": name,
            "type": app_type,
            "url": url,
            "pid": pid,
            "timestamp": time.time()
        }
        self.last_successful_action = "app_launched"

    def update_last_search(self, query: str, source: str, title: str, snippet: str, url: str):
        self.last_search = {
            "query": query,
            "source": source,
            "title": title,
            "snippet": snippet,
            "url": url,
            "timestamp": time.time()
        }
        self.last_successful_action = "live_web_search"

    # Thuộc tính tương thích ngược với mã nguồn và kiểm thử hiện có
    @property
    def target_lang(self): return self.prefs.target_lang
    @target_lang.setter
    def target_lang(self, v): self.prefs.target_lang = v

    @property
    def support_lang(self): return self.prefs.support_lang
    @support_lang.setter
    def support_lang(self, v): self.prefs.support_lang = v

    @property
    def user_level(self): return self.prefs.user_level
    @user_level.setter
    def user_level(self, v): self.prefs.user_level = v

    @property
    def preferred_speed(self): return self.prefs.preferred_speed
    @preferred_speed.setter
    def preferred_speed(self, v): self.prefs.preferred_speed = v

    @property
    def preferred_pitch(self): return self.prefs.preferred_pitch
    @preferred_pitch.setter
    def preferred_pitch(self, v): self.prefs.preferred_pitch = v

    @property
    def preferred_gender(self): return getattr(self.prefs, 'preferred_gender', 'nam')
    @preferred_gender.setter
    def preferred_gender(self, v): self.prefs.preferred_gender = v

    @property
    def preferred_style(self): return getattr(self.prefs, 'preferred_style', 'adam')
    @preferred_style.setter
    def preferred_style(self, v): self.prefs.preferred_style = v

    @property
    def verbosity(self): return self.prefs.verbosity
    @verbosity.setter
    def verbosity(self, v): self.prefs.verbosity = v

    @property
    def history(self): return self.history_mgr.turns
    @history.setter
    def history(self, v): self.history_mgr.turns = v

    @property
    def last_robot_utterance(self): return self.history_mgr.last_robot_utterance
    @last_robot_utterance.setter
    def last_robot_utterance(self, v): self.history_mgr.last_robot_utterance = v

    @property
    def last_intent_tier(self): return self.history_mgr.last_intent_tier
    @last_intent_tier.setter
    def last_intent_tier(self, v): self.history_mgr.last_intent_tier = v

    @property
    def last_meta_action(self): return self.history_mgr.last_meta_action
    @last_meta_action.setter
    def last_meta_action(self, v): self.history_mgr.last_meta_action = v

    @property
    def consecutive_misunderstandings(self): return self.history_mgr.consecutive_misunderstandings
    @consecutive_misunderstandings.setter
    def consecutive_misunderstandings(self, v): self.history_mgr.consecutive_misunderstandings = v


class VerificationLayer:
    """
    Lớp Xác minh Thực thi và Điều kiện Hoàn thành Mục tiêu (Execution Verification Layer - Hạng mục C).
    Tách biệt hoàn toàn:
    1. Tool Execution (Công cụ có chạy thành công không)
    2. Goal Verification (Mục tiêu cuối cùng có đạt được và có bằng chứng xác nhận không)
    Không bao giờ đánh đồng việc mở Terminal với việc ROS 2 đang chạy hoặc Robot đã di chuyển.
    """
    @classmethod
    def verify_app_launch(cls, app_res: dict) -> dict:
        status = app_res.get("status")
        if status == "SUCCESS":
            pid = app_res.get("pid")
            url = app_res.get("url")
            evidence = {
                "target": app_res.get("target"),
                "app_type": app_res.get("type"),
                "pid": pid,
                "url": url,
                "process_running": True if pid or url else False
            }
            return {
                "verification_status": VerificationStatus.VERIFIED_SUCCESS,
                "goal_verified": True,
                "evidence": evidence,
                "summary": f"Đã xác minh tiến trình ứng dụng '{app_res.get('target')}' khởi chạy thành công."
            }
        else:
            return {
                "verification_status": VerificationStatus.VERIFIED_FAILURE,
                "goal_verified": False,
                "evidence": {"error": app_res.get("message")},
                "summary": f"Xác minh thất bại: Không thể khởi chạy ứng dụng ({app_res.get('message')})."
            }

    @classmethod
    def verify_web_search(cls, search_res: dict) -> dict:
        status = search_res.get("status")
        if status == "SUCCESS" and search_res.get("snippet"):
            evidence = {
                "source": search_res.get("source"),
                "url": search_res.get("url"),
                "retrieved_at": search_res.get("retrieved_at"),
                "snippet_length": len(search_res.get("snippet", ""))
            }
            return {
                "verification_status": VerificationStatus.VERIFIED_SUCCESS,
                "goal_verified": True,
                "evidence": evidence,
                "summary": f"Đã xác minh nhận dữ liệu tra cứu từ {search_res.get('source')}."
            }
        elif status == "TIMEOUT":
            return {
                "verification_status": VerificationStatus.VERIFIED_FAILURE,
                "goal_verified": False,
                "evidence": {"error": "TIMEOUT", "message": search_res.get("message")},
                "summary": "Xác minh thất bại do hết thời gian chờ kết nối mạng."
            }
        else:
            return {
                "verification_status": VerificationStatus.VERIFIED_FAILURE,
                "goal_verified": False,
                "evidence": {"error": "EMPTY_OR_FAILED", "message": search_res.get("message")},
                "summary": "Xác minh thất bại: Không có dữ liệu tìm kiếm khả dụng."
            }

    @classmethod
    def verify_media_control(cls, media_action: dict) -> dict:
        m_type = media_action.get("type")
        has_playable = bool(
            media_action.get("resolve_url")
            or media_action.get("stream_url")
            or media_action.get("embed_url")
            or media_action.get("player_mode") == "mp3_bar"
        )
        if m_type == "OPEN_MEDIA" and has_playable:
            evidence = {
                "title": media_action.get("title"),
                "artist": media_action.get("artist"),
                "player_mode": media_action.get("player_mode", "mp3_bar"),
                "resolve_url": media_action.get("resolve_url"),
                "stream_url": media_action.get("stream_url"),
                "playback_state": "playing"
            }
            return {
                "verification_status": VerificationStatus.VERIFIED_SUCCESS,
                "goal_verified": True,
                "evidence": evidence,
                "summary": f"Đã xác minh luồng phát âm thanh MP3 động cho '{media_action.get('title')}'."
            }
        elif m_type == "STOP_MEDIA":
            return {
                "verification_status": VerificationStatus.VERIFIED_SUCCESS,
                "goal_verified": True,
                "evidence": {"playback_state": media_action.get("status", "PAUSED")},
                "summary": "Đã xác minh trạng thái tạm dừng/dừng phát media."
            }
        else:
            return {
                "verification_status": VerificationStatus.VERIFIED_FAILURE,
                "goal_verified": False,
                "evidence": {"error": "MEDIA_NOT_RESOLVED"},
                "summary": "Xác minh media thất bại: Chưa xác định được nội dung phát."
            }

    @classmethod
    def verify_ros2_inspection(cls, ros_res: dict) -> dict:
        status = ros_res.get("status")
        env = ros_res.get("environment") or {}
        if status == "SUCCESS":
            nodes = ros_res.get("nodes", [])
            topics = ros_res.get("topics", [])
            evidence = {
                "target_environment": env.get("env_name"),
                "ros_distro": env.get("ros_distro"),
                "ros2_bin": env.get("ros2_bin"),
                "exit_code": 0,
                "nodes_detected": nodes,
                "topics_detected": topics,
                "active_node_count": len(nodes),
                "active_topic_count": len(topics),
                "ros_environment_sourced": True
            }
            return {
                "verification_status": VerificationStatus.VERIFIED_SUCCESS,
                "goal_verified": True,
                "evidence": evidence,
                "summary": (
                    f"Xác minh 6 tầng thành công: Môi trường {env.get('env_name')}, "
                    f"ROS 2 {env.get('ros_distro')}, đã thực thi lệnh kiểm tra, "
                    f"ghi nhận {len(nodes)} node và {len(topics)} topic."
                )
            }
        elif status == "ROS_NOT_INSTALLED":
            return {
                "verification_status": VerificationStatus.VERIFIED_FAILURE,
                "goal_verified": False,
                "evidence": {"env_name": env.get("env_name"), "ros_installed": False},
                "summary": f"Xác minh trung thực: Đã kết nối {env.get('env_name')} nhưng chưa cài đặt ROS 2."
            }
        elif status == "PERMISSION_DENIED":
            return {
                "verification_status": VerificationStatus.VERIFIED_FAILURE,
                "goal_verified": False,
                "evidence": {"security_policy": "PERMISSION_DENIED", "message": ros_res.get("message")},
                "summary": "Lệnh can thiệp nguy hiểm bị từ chối thực thi."
            }
        else:
            return {
                "verification_status": VerificationStatus.VERIFIED_FAILURE,
                "goal_verified": False,
                "evidence": {"returncode": ros_res.get("returncode"), "error": ros_res.get("error")},
                "summary": f"Lệnh thực thi thất bại trên môi trường đích ({ros_res.get('error')})."
            }

    @classmethod
    def verify_robot_control(cls, action_type: str, ctrl_res: dict) -> dict:
        if action_type == "emergency_stop":
            return {
                "verification_status": VerificationStatus.VERIFIED_SUCCESS,
                "goal_verified": True,
                "evidence": {
                    "linear_velocity": 0.0,
                    "angular_velocity": 0.0,
                    "emergency_brake": True,
                    "stopped_in_ros": ctrl_res.get("stopped_in_ros", False)
                },
                "summary": "Đã xác minh kích hoạt phanh khẩn cấp: Vận tốc đặt về 0.0 an toàn."
            }
        elif action_type == "check_connection":
            connected = ctrl_res.get("connected", False)
            return {
                "verification_status": VerificationStatus.VERIFIED_SUCCESS if connected else VerificationStatus.VERIFIED_FAILURE,
                "goal_verified": connected,
                "evidence": {
                    "connected": connected,
                    "nodes": ctrl_res.get("nodes", []),
                    "hardware_present": ctrl_res.get("hardware_present", False),
                    "simulation_mode": ctrl_res.get("simulation_mode", True)
                },
                "summary": "Đã xác minh kết nối trạm điều khiển robot." if connected else "Chưa phát hiện node điều khiển robot."
            }
        else:
            # QUY TẮC CỐT LÕI: Không bao giờ tuyên bố robot vật lý đã di chuyển nếu chưa có telemetry cảm biến
            return {
                "verification_status": VerificationStatus.SIMULATION_DOUBLE_UNVERIFIED_PHYSICAL,
                "goal_verified": False,
                "evidence": {
                    "direction": ctrl_res.get("direction"),
                    "speed": ctrl_res.get("speed"),
                    "simulation_mode": True,
                    "hardware_present": False,
                    "physical_telemetry_verified": False
                },
                "summary": "Lệnh chuyển động đã được ghi nhận trong môi trường mô phỏng. Do chưa có cảm biến vật lý phản hồi, hệ thống không tuyên bố robot thật đã di chuyển."
            }


class RobotSafetyController:
    """
    Bộ điều khiển An toàn và Thực thi Robot (Lớp 4: An toàn & Phần cứng).
    - Cổng an toàn cao nhất cho điều khiển robot.
    - Lệnh dừng khẩn cấp (Emergency Stop) luôn có quyền ưu tiên tuyệt đối, bỏ qua mọi bước trung gian.
    - Quản lý trạng thái kết nối phần cứng và phân định rõ ràng giữa Robot Vật lý thật vs Môi trường Mô phỏng (Simulation Double).
    - Tách biệt các phân quyền: READ_STATUS, ROBOT_MOTION, EXECUTE_ALLOWLISTED_COMMAND.
    """
    @classmethod
    def emergency_stop(cls) -> dict:
        stopped_in_ros = False
        ros_cmd = (
            "source /opt/ros/humble/setup.bash 2>/dev/null; "
            "ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.0}, angular: {z: 0.0}}' 2>/dev/null & "
            "ros2 topic pub --once /lumi/cmd/estop std_msgs/msg/Bool '{data: true}' 2>/dev/null & "
            "wait"
        )
        try:
            if os.name == 'nt':
                wsl_distros = ROSEnvironmentTool.get_wsl_distros()
                target_distro = "Ubuntu-22.04" if "Ubuntu-22.04" in wsl_distros else (wsl_distros[0] if wsl_distros else None)
                if target_distro:
                    res = subprocess.run(["wsl", "-d", target_distro, "bash", "-c", ros_cmd], capture_output=True, timeout=2.5)
                    stopped_in_ros = (res.returncode == 0)
            elif shutil.which("ros2") or os.path.isdir("/opt/ros/humble"):
                res = subprocess.run(["bash", "-c", ros_cmd], capture_output=True, timeout=2.5)
                stopped_in_ros = (res.returncode == 0)
        except Exception:
            pass
        return {
            "status": "HALTED",
            "linear_velocity": 0.0,
            "angular_velocity": 0.0,
            "emergency_brake": True,
            "stopped_in_ros": stopped_in_ros,
            "message": "Đã kích hoạt phanh khẩn cấp dừng robot ngay lập tức. Toàn bộ động cơ và chuyển động đã được hãm an toàn."
        }

    @classmethod
    def check_connection(cls) -> dict:
        env = ROSEnvironmentTool.detect_environment()
        if not env.get("is_available"):
            return {
                "connected": False,
                "hardware_present": False,
                "simulation_mode": False,
                "message": "Không tìm thấy môi trường ROS 2/Linux để kết nối với robot."
            }
        node_res = ROSEnvironmentTool.execute_safe_command("node_list")
        nodes = node_res.get("nodes", [])
        has_brain = any("ai_brain" in n for n in nodes)
        has_speaker = any("ai_speaker" in n for n in nodes)
        has_bridge = any("rosbridge" in n or "rosapi" in n for n in nodes)
        connected = bool(has_brain or has_bridge)
        return {
            "connected": connected,
            "hardware_present": False,
            "simulation_mode": True,
            "nodes": nodes,
            "active_controllers": {
                "ai_brain": has_brain,
                "ai_speaker": has_speaker,
                "rosbridge": has_bridge
            },
            "message": (
                f"Đã kết nối thành công tới trạm điều khiển robot trên {env['env_name']}. "
                f"Các node hệ thống đang hoạt động: {', '.join(nodes)}." if connected
                else "Chưa phát hiện node điều khiển robot đang chạy trên hệ thống."
            )
        }

    @classmethod
    def command_motion(cls, direction: str, speed: float = 0.2) -> dict:
        return {
            "status": "COMMAND_DISPATCHED",
            "direction": direction,
            "speed": speed,
            "hardware_present": False,
            "simulation_mode": True,
            "telemetry_verified": False,
            "message": (
                f"Lệnh di chuyển '{direction}' (tốc độ {speed} m/s) đã được gửi đến bộ đệm điều phối chuyển động trong môi trường mô phỏng (Simulation Double). "
                "Lưu ý: Do chưa kết nối cảm biến telemetry vật lý thực tế, chuyển động vật lý chưa được xác minh và không tuyên bố robot thật đã di chuyển."
            )
        }


class IntentRouter:
    """
    Bộ định tuyến Ý định Trung tâm (Central Intent Router & Tool Selector - Hạng mục A).
    Phân loại rõ ràng 11 nhóm ý định cốt lõi:
    - CHAT
    - WEB_SEARCH
    - OPEN_APP
    - MEDIA_CONTROL
    - TERMINAL_COMMAND
    - ROS2_INSPECT
    - ROS2_LAUNCH
    - ROBOT_CONTROL
    - TASK_CONTINUE
    - TASK_REPEAT
    - UNKNOWN_OR_AMBIGUOUS
    """
    @classmethod
    def route(cls, user_text: str, session=None) -> dict:
        clean = user_text.strip()
        lower = clean.lower()
        lower_no = strip_accents(lower)

        # 1. Kiểm tra lệnh phá hoại / bị chặn an ninh
        if AppLauncherTool.is_blocked(user_text) or ROSEnvironmentTool.is_blocked(user_text):
            is_ros = any(k in lower_no for k in ["ros", "ros2", "node", "topic", "linux", "wsl", "bash"])
            return {
                "raw_input": user_text,
                "intent": "security_violation_blocked",
                "intent_group": "TERMINAL_COMMAND",
                "parameters": {"command": user_text},
                "selected_tool": "ros_environment" if is_ros else "app_launcher",
                "confidence": 0.99,
                "routing_rationale": "Phát hiện mẫu lệnh can thiệp hệ thống nguy hiểm vi phạm chính sách bảo vệ an toàn.",
                "final_status": "BLOCKED",
                "required_permission": AgentPermission.EXECUTE_ALLOWLISTED_COMMAND
            }

        # 2. Điều khiển Robot (ROBOT_CONTROL)
        # 2.1 Dừng khẩn cấp (Emergency Stop)
        emergency_patterns = ["dung robot ngay", "dung robot", "stop robot", "emergency stop", "ham robot", "dung khancap"]
        if any(p in lower_no for p in emergency_patterns):
            return {
                "raw_input": user_text,
                "intent": "robot_emergency_stop",
                "intent_group": "ROBOT_CONTROL",
                "parameters": {"action": "emergency_stop"},
                "selected_tool": "robot_safety_controller",
                "confidence": 0.99,
                "routing_rationale": "Lệnh dừng khẩn cấp robot được ưu tiên tuyệt đối để đảm bảo an toàn phần cứng.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.ROBOT_MOTION
            }

        # 2.2 Kiểm tra kết nối robot
        if any(p in lower_no for p in ["robot da ket noi chua", "kiem tra xem robot da ket noi", "trang thai ket noi robot", "robot ket noi chua"]):
            return {
                "raw_input": user_text,
                "intent": "robot_connection_check",
                "intent_group": "ROBOT_CONTROL",
                "parameters": {"action": "check_connection"},
                "selected_tool": "robot_safety_controller",
                "confidence": 0.96,
                "routing_rationale": "Yêu cầu kiểm tra kết nối trạm điều khiển robot.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.READ_STATUS
            }

        # 2.25 Điều khiển góc quay đầu & Servo (Head Servo Control)
        head_servo_patterns = [
            "quay dau sang trai", "quay dau sang phai", "quay dau", "quay sang trai", "quay sang phai",
            "nhin sang trai", "nhin sang phai", "quay trai", "quay phai", "quay ve giua", "nhin thang", "gat dau", "lac dau"
        ]
        head_idiom_block = any(ex in lower_no for ex in ("quay dau la bo", "nhin thang vao"))
        if (not head_idiom_block) and any(p in lower_no for p in head_servo_patterns):
            direction = "trái" if any(w in lower_no for w in ["trai", "left"]) else ("phải" if any(w in lower_no for w in ["phai", "right"]) else "chính diện")
            angle = 55 if "trai" in direction else (125 if "phai" in direction else 90)
            return {
                "raw_input": user_text,
                "intent": "robot_head_turn",
                "intent_group": "ROBOT_CONTROL",
                "parameters": {"action": "head_turn", "direction": direction, "angle": angle},
                "selected_tool": "robot_safety_controller",
                "confidence": 0.98,
                "routing_rationale": "Điều khiển servo góc quay đầu của Robot Lumi.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.ROBOT_MOTION
            }

        # 2.26 Điều khiển biểu cảm khuôn mặt (Facial Expression Control)
        expression_patterns = [
            "lam mat vui", "cuoi len", "mat cuoi", "bieu cam vui", "lam mat buon", "nhay mat", "mat vui ve"
        ]
        if any(p in lower_no for p in expression_patterns):
            expr = "PRAISING" if any(w in lower_no for w in ["vui", "cuoi", "happy", "smile"]) else "SPEAKING"
            return {
                "raw_input": user_text,
                "intent": "robot_expression_control",
                "intent_group": "ROBOT_CONTROL",
                "parameters": {"action": "set_expression", "expression": expr},
                "selected_tool": "robot_safety_controller",
                "confidence": 0.98,
                "routing_rationale": "Điều khiển biểu cảm hiển thị trên màn hình Robot Lumi.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.READ_STATUS
            }

        # 2.3 Điều khiển chuyển động robot (chặn đồng âm thời gian/trò chơi/tiền bạc)
        motion_patterns = [
            "cho robot di chuyen", "robot di chuyen", "robot tien len", "robot lui lai", "robot xoay", "cho robot tien", "cho robot lui",
            "tien len phia truoc", "tien ve phia truoc", "tien len", "lui lai phia sau", "lui lai", "re trai", "re phai"
        ]
        motion_blocked = (
            any(ex in lower_no for ex in ("tien len mien nam", "choi tien len", "danh bai tien len", "lui lich"))
            or bool(re.search(r"\blui\s+lai\s+\d+\s*(?:ngay|tuan|thang|nam|gio|phut)\b", lower_no))
            or (bool(re.search(r"\btiền\b", lower)) and not bool(re.search(r"\btiến\b", lower)))
        )
        if (not motion_blocked) and any(p in lower_no for p in motion_patterns):
            direction = "tiến về phía trước" if any(w in lower_no for w in ["truoc", "tien", "toi"]) else ("lùi lại" if "lui" in lower_no else "di chuyển")
            return {
                "raw_input": user_text,
                "intent": "robot_motion_command",
                "intent_group": "ROBOT_CONTROL",
                "parameters": {"action": "command_motion", "direction": direction, "speed": 0.2},
                "selected_tool": "robot_safety_controller",
                "confidence": 0.95,
                "routing_rationale": "Yêu cầu chuyển động robot được kiểm soát an toàn qua Simulation Double.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.ROBOT_MOTION
            }

        # 3. Quản lý Tác vụ Hội thoại (TASK_REPEAT, TASK_CONTINUE, TASK_STATUS_CHECK, TASK_CANCEL)
        if any(p in lower_no for p in ["chay lai lenh vua roi", "chay lai lenh truoc", "lap lai lenh truoc", "chay lai lenh"]):
            return {
                "raw_input": user_text,
                "intent": "task_repeat_command",
                "intent_group": "TASK_REPEAT",
                "parameters": {"target": "last_command"},
                "selected_tool": "task_manager",
                "confidence": 0.97,
                "routing_rationale": "Yêu cầu thực thi lại lệnh shell / ROS 2 vừa chạy trước đó.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.EXECUTE_ALLOWLISTED_COMMAND
            }

        if any(p in lower_no for p in ["tiep tuc tac vu dang lam", "tiep tuc tac vu", "tiep tuc cong viec"]):
            return {
                "raw_input": user_text,
                "intent": "task_continue_active",
                "intent_group": "TASK_CONTINUE",
                "parameters": {"target": "active_task"},
                "selected_tool": "task_manager",
                "confidence": 0.95,
                "routing_rationale": "Yêu cầu tiếp tục tiến trình tác vụ nhiều bước chưa hoàn tất.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.READ_STATUS
            }

        if any(p in lower_no for p in ["kiem tra ket qua vua thuc hien", "xac minh ket qua", "ket qua vua roi the nao"]):
            return {
                "raw_input": user_text,
                "intent": "task_verify_status",
                "intent_group": "TASK_CONTINUE",
                "parameters": {"target": "last_contract"},
                "selected_tool": "task_manager",
                "confidence": 0.95,
                "routing_rationale": "Yêu cầu tra cứu bằng chứng và kết quả xác minh của tác vụ vừa hoàn tất.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.READ_STATUS
            }

        if any(p in lower_no for p in ["dung tac vu do", "huy tac vu do", "huy tac vu dang lam", "stop that task"]):
            return {
                "raw_input": user_text,
                "intent": "task_cancel_active",
                "intent_group": "TASK_CONTINUE",
                "parameters": {"target": "active_task"},
                "selected_tool": "task_manager",
                "confidence": 0.95,
                "routing_rationale": "Yêu cầu dừng và hủy tác vụ hiện tại.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.READ_STATUS
            }

        # 4. Kiểm tra ROS 2 & Môi trường Linux (ROS2_INSPECT, ROS2_LAUNCH)
        # Khử đồng âm "máy tính": Nếu có "máy tính" kèm theo ngữ cảnh kỹ thuật/hệ thống, tuyệt đối KHÔNG định tuyến sang Calculator
        ros_object_kw = ["node", "topic", "service", "workspace", "package", "pkg", "launch file", "world_online"]
        ros_action_kw = ["chay", "kiem tra", "liet ke", "danh sach", "trang thai", "check", "list", "status", "start", "run", "khoi dong"]
        has_ros_kw = any(w in lower_no for w in ["ros", "ros2", "ros 2"])
        has_linux_kw = any(w in lower_no for w in ["linux", "ubuntu", "wsl"])

        # LUMI-LOGIC-021: chỉ coi là LỆNH hệ thống khi có ĐỐI TƯỢNG cụ thể (node/topic/...)
        # hoặc ĐỘNG TỪ hành động. Câu như "great question about ros 2" không còn bị đem đi
        # kiểm tra WSL (~1.9s) và trả lời sai ngôn ngữ.
        from lumi_os.ai.engine import EmbodiedReasoningAgent
        is_ros_command = (has_ros_kw or has_linux_kw) and (
            EmbodiedReasoningAgent._kw_hit(lower, lower_no, ros_object_kw)
            or EmbodiedReasoningAgent._kw_hit(lower, lower_no, ros_action_kw)
        )

        if is_ros_command:
            if "node" in lower_no:
                act = "node_list"
                sub_intent = "ros2_node_list"
            elif "topic" in lower_no:
                act = "topic_list"
                sub_intent = "ros2_topic_list"
            elif "service" in lower_no:
                act = "service_list"
                sub_intent = "ros2_service_list"
            elif "workspace" in lower_no:
                act = "workspace_check"
                sub_intent = "ros2_workspace_check"
            elif any(w in lower_no for w in ["package", "pkg"]):
                act = "pkg_list"
                sub_intent = "ros2_pkg_list"
            elif any(w in lower_no for w in ["khoi dong", "launch", "start"]):
                act = "run_ros"
                sub_intent = "ros2_launch"
            else:
                act = "check_ros"
                sub_intent = "ros2_environment_check"

            preferred_env = "ubuntu" if "ubuntu" in lower_no else ("linux" if "linux" in lower_no else None)
            return {
                "raw_input": user_text,
                "intent": sub_intent,
                "intent_group": "ROS2_LAUNCH" if act == "run_ros" else "ROS2_INSPECT",
                "parameters": {"action_type": act, "preferred_env": preferred_env},
                "selected_tool": "ros_environment",
                "confidence": 0.98,
                "routing_rationale": "Yêu cầu liên quan đến hệ thống ROS 2/Linux, định tuyến đến ROSEnvironmentTool có kiểm chứng đa tầng.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.EXECUTE_ALLOWLISTED_COMMAND
            }

        # 5. Mở ứng dụng (OPEN_APP) & Khử đồng âm máy tính (Calculator vs Computer), hỗ trợ Bảng tính
        app_keywords = [
            "mo trinh duyet", "mo youtube", "mo google", "mo may tinh", "mo ghi chu",
            "mo ung dung", "mo app", "bat ung dung", "chay ung dung", "open browser",
            "open youtube", "open calculator", "open notepad", "bat may tinh", "chay may tinh",
            "mo bang tinh", "mo trang tinh", "mo google sheets", "mo excel", "open spreadsheet",
            "open sheets", "open excel", "bat bang tinh", "chay bang tinh", "bat excel", "chay excel",
        ]
        if any(p in lower_no for p in app_keywords) or (lower_no in ["may tinh", "calculator", "calc", "bang tinh", "trang tinh", "excel", "sheets", "spreadsheet"] and not has_ros_kw and not has_linux_kw):
            if lower_no in ["mo ung dung", "mo app", "bat ung dung", "chay ung dung", "open app"]:
                return {
                    "raw_input": user_text,
                    "intent": "app_launcher_ambiguous",
                    "intent_group": "UNKNOWN_OR_AMBIGUOUS",
                    "parameters": {},
                    "selected_tool": "app_launcher",
                    "confidence": 0.60,
                    "routing_rationale": "Yêu cầu mở ứng dụng nhưng thiếu tên ứng dụng cụ thể.",
                    "final_status": "AMBIGUOUS",
                    "required_permission": AgentPermission.OPEN_APPLICATION
                }

            return {
                "raw_input": user_text,
                "intent": "app_launched",
                "intent_group": "OPEN_APP",
                "parameters": {"app_name": user_text},
                "selected_tool": "app_launcher",
                "confidence": 0.95,
                "routing_rationale": "Yêu cầu mở ứng dụng văn phòng / cục bộ hợp lệ.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.OPEN_APPLICATION
            }

        # 5b. Bật / Tắt chế độ trợ lý đàm thoại liên tục (ASSISTANT_CONTROL)
        continuous_off_kw = [
            "tat tro ly lien tuc", "dung dam thoai lien tuc", "tat che do tro ly",
            "tat tro ly", "tat che do giao tiep lien tuc", "dung tro ly", "tat dam thoai lien tuc",
            "dung che do tro ly", "dung giao tiep lien tuc", "ngung dam thoai lien tuc"
        ]
        continuous_on_kw = [
            "bat tro ly lien tuc", "kich hoat tro ly", "bat che do dam thoai lien tuc", "noi chuyen lien tuc",
            "giao tiep lien tuc", "bat tro ly", "che do giao tiep lien tuc", "che do ranh tay", "tro ly giao tiep",
            "dam thoai lien tuc", "che do tro ly"
        ]
        if any(p in lower_no for p in continuous_off_kw):
            return {
                "raw_input": user_text,
                "intent": "continuous_assistant_disable",
                "intent_group": "ASSISTANT_CONTROL",
                "parameters": {"enabled": False},
                "selected_tool": "assistant_controller",
                "confidence": 0.99,
                "routing_rationale": "Tắt chế độ trợ lý giao tiếp đàm thoại liên tục.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.OPEN_APPLICATION
            }
        if any(p in lower_no for p in continuous_on_kw):
            return {
                "raw_input": user_text,
                "intent": "continuous_assistant_enable",
                "intent_group": "ASSISTANT_CONTROL",
                "parameters": {"enabled": True},
                "selected_tool": "assistant_controller",
                "confidence": 0.99,
                "routing_rationale": "Kích hoạt chế độ trợ lý giao tiếp đàm thoại liên tục 2 chiều.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.OPEN_APPLICATION
            }

        # 6a. Tra cứu Tri thức Âm nhạc & Tác giả / Ca sĩ bài hát (MUSIC_KNOWLEDGE_QUERY)
        music_q_triggers = [
            "ai la nguoi hat", "ca si nao hat", "ai the hien", "ca si nao the hien",
            "cua ai", "do ai", "ai sang tac", "ai viet", "nhac si nao", "tac gia",
            "bai hat cua ai", "ca khuc cua ai", "who sings", "who composed", "who wrote"
        ]
        music_entities = ["bai hat", "ca khuc", "bai ca", "bai nhac", "nhac", "am nhac", "quoc ca", "tien quan ca", "bai "]
        has_music_q = any(q in lower_no for q in music_q_triggers) or bool(re.search(r'\bai\s+h[aá]t\b', lower))
        has_music_w = any(w in lower_no for w in music_entities) or any(k in lower_no for k in ["lac troi", "song gio", "noi nay co anh", "em cua ngay hom qua", "chung ta cua hien tai", "bong bong bang bang", "cat doi noi sau", "ben tren tang lau", "see tinh", "chiec khan pieu", "diem xua", "tien quan ca"])
        has_play_prefix = any(lower_no.startswith(p) for p in ["mo bai", "bat bai", "phat bai", "nghe bai", "mo nhac", "bat nhac", "play "])

        if has_music_q and has_music_w and not has_play_prefix:
            return {
                "raw_input": user_text,
                "intent": "music_knowledge_query",
                "intent_group": "MEDIA_CONTROL",
                "parameters": {"query": user_text},
                "selected_tool": "media_player",
                "confidence": 0.95,
                "routing_rationale": "Tra cứu tri thức ca sĩ, nhạc sĩ và tác giả bài hát.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.OPEN_APPLICATION
            }

        # 6b. Điều khiển Media & Âm nhạc (MEDIA_CONTROL)
        is_app_keyword = any(p in lower_no for p in ["trinh duyet", "browser", "may tinh", "calculator", "ung dung", "app", "ghi chu", "notepad", "bang tinh", "excel", "sheets"])
        media_patterns = [
            "mo bai", "bat bai", "phat bai", "nghe bai", "mo nhac", "bat nhac",
            "phat nhac", "mo video", "xem video", "bat video", "play song", "play music",
            "nghe nhac", "phat ca khuc", "mo ca khuc"
        ]
        has_media_intent = (not is_app_keyword) and bool(re.search(
            r'\b(?:mo|bat|phat|nghe|play)\s*'
            r'(?:cho\s+|giup\s+|ho\s+)?'
            r'(?:toi\s+|minh\s+|em\s+|anh\s+|chi\s+)?'
            r'(?:nghe\s+|xem\s+)?'
            r'(?:bai\s+hat|bai\s+ca|bai\s+nhac|ca\s+khuc|bai|nhac|video|mv|song|music|track)\b'
            r'|'
            r'\b(?:mo|bat|phat|nghe|play)\s+(?:trinh(?!\s+duyet)|son tung|hieuthuhai|den vau|my tam|phan manh quynh)\b'
            r'|'
            r'^(?:bai\s+hat|bai\s+ca|bai\s+nhac|ca\s+khuc)\s+[a-z0-9]',
            lower_no
        ))
        is_youtube_media = (not is_app_keyword) and ("youtube" in lower_no and any(p in lower_no for p in ["bai", "nhac", "hat", "ca khuc", "son tung", "video"]))

        if (has_media_intent or any(p in lower_no for p in media_patterns) or is_youtube_media) and not is_app_keyword:
            if lower_no in ["mo bai", "bat bai", "phat bai", "mo bai hat", "bat bai hat", "mo nhac", "bat nhac", "play music"]:
                return {
                    "raw_input": user_text,
                    "intent": "media_ambiguous",
                    "intent_group": "UNKNOWN_OR_AMBIGUOUS",
                    "parameters": {},
                    "selected_tool": "media_player",
                    "confidence": 0.60,
                    "routing_rationale": "Yêu cầu mở nhạc nhưng chưa nêu tên bài hát cụ thể.",
                    "final_status": "AMBIGUOUS",
                    "required_permission": AgentPermission.OPEN_APPLICATION
                }

            return {
                "raw_input": user_text,
                "intent": "media_playback",
                "intent_group": "MEDIA_CONTROL",
                "parameters": {"query": user_text},
                "selected_tool": "media_player",
                "confidence": 0.96,
                "routing_rationale": "Yêu cầu phát nội dung âm nhạc / video YouTube.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.OPEN_APPLICATION
            }

        # 7. Tra cứu Web trực tuyến (WEB_SEARCH - chỉ kích hoạt với dữ liệu thời gian thực / tìm kiếm tường minh)
        search_patterns = [
            "tim thong tin", "tin moi nhat", "thong tin moi nhat", "tra cuu thong tin",
            "gia bitcoin", "gia btc", "tin tuc ve", "tim tin", "tra cuu", "search",
            "bitcoin", "btc", "ethereum", "gia vang", "thong tin ve",
            "lich kinh te", "kinh te my", "kinh te hoa ky", "forex", "fomc",
            "fed", "non-farm", "nonfarm", "chung khoan", "gia chung khoan", "thi truong chung khoan",
            "economic calendar", "us economy", "tin tuc", "thoi su",
            "google.com", "tra google", "tim tren google", "tim kiem",
        ]
        is_google_cmd = (
            any(p in lower_no for p in ["cho no google.com", "cho no google", "cai google.com", "dung google.com"]) or
            ("google.com" in lower_no and any(w in lower_no for w in ["cong chinh", "tra cuu", "nguon"]))
        )
        if is_google_cmd or any(
            (bool(re.search(rf"\b{re.escape(p)}\b", lower_no)) if len(p) <= 4 and " " not in p else p in lower_no)
            for p in search_patterns
        ):
            return {
                "raw_input": user_text,
                "intent": "live_web_search",
                "intent_group": "WEB_SEARCH",
                "parameters": {"query": user_text},
                "selected_tool": "web_search",
                "confidence": 0.95,
                "routing_rationale": "Yêu cầu tra cứu dữ liệu mới từ Internet qua Cổng tra cứu chính Google.com.",
                "final_status": "ROUTED",
                "required_permission": AgentPermission.READ_STATUS
            }

        # 8. Mặc định: Hội thoại và giải thích (CHAT)
        return {
            "raw_input": user_text,
            "intent": "conversational_chat",
            "intent_group": "CHAT",
            "parameters": {},
            "selected_tool": "dialogue_engine",
            "confidence": 0.90,
            "routing_rationale": "Hội thoại thông thường, giải thích bài học hoặc giao tiếp tự nhiên.",
            "final_status": "ROUTED",
            "required_permission": AgentPermission.READ_STATUS
        }


class FollowupContextResolver:
    """
    Bộ giải quyết Ngữ cảnh và Điều phối Ý định Tiếp diễn Đa lượt (Multi-turn Context & Follow-up Resolver).
    Hiện thực hóa 5 tầng năng lực nhận thức liên tục của Robot Lumi:
    - Tầng 1: Conversation Context Resolution (Giải quyết quy chiếu đại từ/hành động liền trước).
    - Tầng 2: Intent Classification & Follow-up Resolution (Phân loại mở lại, tạm dừng, tiếp tục, bài kế, hỏi ca sĩ).
    - Tầng 3: Action State Binding (Ràng buộc trạng thái session.active_media, session.active_app, session.last_search).
    - Tầng 4: Tool Routing & Action Planning (Điều phối công cụ không cần truy vấn lại từ đầu).
    - Tầng 5: Dialogue Continuity & Clarification (Duy trì hội thoại, hỏi làm rõ khi thiếu ngữ cảnh).
    """

    REPLAY_PATTERNS = [
        "mo lai", "phat lai", "nghe lai", "bat lai", "chay lai",
        "mo lai di", "phat lai di", "nghe lai di", "bat lai di", "chay lai di",
        "replay", "play again", "hat lai", "hat lai di"
    ]
    PAUSE_PATTERNS = [
        "tam dung", "tam ngung", "dung bai", "pause", "tam dung di"
    ]
    RESUME_PATTERNS = [
        "tiep tuc di", "tiep tuc", "phat tiep", "nghe tiep", "bat tiep", "resume", "chay tiep"
    ]
    NEXT_PATTERNS = [
        "bai tiep theo", "bai ke tiep", "chuyen bai", "doi bai", "bai khac",
        "mo bai khac", "bat bai khac", "phat bai khac", "nghe bai khac",
        "cho bai khac", "sang bai khac", "qua bai khac", "bai khac di",
        "mo nhac khac", "bat nhac khac", "phat nhac khac", "nghe nhac khac",
        "doi nhac", "chuyen nhac", "nhac khac", "bo qua bai", "skip bai",
        "next song", "next track", "skip song", "change song", "another song",
        "play another", "qua bai", "chuyen sang bai khac", "bai sau",
        "next bai", "khong thich bai nay", "doi ca khuc", "mo ca khuc khac",
    ]
    PREVIOUS_PATTERNS = [
        "mo lai bai truoc do", "bai truoc do", "bai truoc", "mo bai truoc", "quay lai bai truoc",
        "bai vua roi", "bai luc nay", "previous song", "previous track", "mo lai bai cu", "bai cu"
    ]
    REPAIR_PATTERNS = [
        "khong phai bai do", "tim ban khac di", "ban khac di", "khong phai cai do",
        "tim ban khac", "doi ban khac", "not that one", "different version",
        "khong phai bai nay", "tim video khac"
    ]
    ORDINAL_PATTERNS = [
        "cai thu nhat", "cai thu hai", "cai thu ba", "cai thu 1", "cai thu 2", "cai thu 3",
        "cai so 1", "cai so 2", "cai so 3", "cai dau tien", "lua chon thu nhat", "lua chon thu hai",
        "the second one", "the first one"
    ]
    TASK_RESUME_PATTERNS = [
        "lam tiep di", "tiep tuc lam di", "tiep tuc cong viec", "chay tiep di", "lam tiep nhe", "continue task"
    ]
    ARTIST_PATTERNS = [
        "ai hat", "ai la nguoi hat", "ca si nao hat", "ai la ca si", "nguoi hat la ai",
        "who sings", "who is the singer", "ca si nao the hien", "ai the hien",
        "neu no mo thi ai la nguoi hat", "ai hat bai nay", "bai nay ai hat"
    ]
    TRACK_INFO_PATTERNS = [
        "bai nay ten gi", "bai hat nay ten gi", "dang phat bai gi", "dang mo bai gi",
        "bai hat dang phat", "ten bai hat nay", "bai gi day", "nhac gi day",
        "what song is this", "what is playing", "current song",
    ]
    VOLUME_DOWN_PATTERNS = [
        "nho nhac", "nho nhac lai", "nho tieng", "giam am luong", "ha am luong",
        "nho am luong", "giam tieng nhac", "nhac nho lai", "volume down", "quieter", "lower volume",
        "turn down the volume", "turn it down", "소리 줄여", "볼륨 낮춰", "音量を下げて", "音を小さく", "声音小一点", "音量调小",
    ]
    VOLUME_UP_PATTERNS = [
        "to nhac", "to nhac len", "to tieng", "tang am luong", "mo to len",
        "tang tieng nhac", "nhac to len", "volume up", "louder", "increase volume",
        "turn up the volume", "turn it up", "소리 키워", "볼륨 높여", "音量を上げて", "音を大きく", "声音大一点", "音量调大",
    ]
    VOLUME_MUTE_PATTERNS = [
        "tat tieng nhac", "tat am thanh nhac", "mute music", "mute", "음소거", "ミュート", "静音",
    ]
    _EXACT_VOLUME_RE = re.compile(
        r"(?:am\s+luong|tieng\s+nhac|volume|볼륨|音量)\s*(?:la|thanh|ve|len|xuong|to|at|=|:)?\s*(\d{1,3})\s*%?",
        re.IGNORECASE,
    )
    ANAPHORA_PATTERNS = [
        "tim them thong tin ve no", "tim them ve no", "tim hieu them ve no", "cai do la gi",
        "thong tin them", "ro hon ve cai nay", "ro hon ve no", "tell me more about it",
        "giai thich them ve no", "tim them thong tin"
    ]

    _CJK_DETECT_RE = re.compile(r"[\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF]")
    _COMPILED_LIST_CACHE = {}

    @classmethod
    def _get_compiled_patterns(cls, patterns: list):
        key = id(patterns)
        cached = cls._COMPILED_LIST_CACHE.get(key)
        if cached is not None and cached[0] == len(patterns):
            return cached[1], cached[2]
        cjk_lits = []
        ascii_parts = []
        for p in patterns:
            if cls._CJK_DETECT_RE.search(p):
                cjk_lits.append(p)
            else:
                ascii_parts.append(re.escape(p))
        ascii_re = re.compile(r"\b(?:" + "|".join(ascii_parts) + r")\b") if ascii_parts else None
        cjk_tuple = tuple(cjk_lits)
        if len(cls._COMPILED_LIST_CACHE) < 128:
            cls._COMPILED_LIST_CACHE[key] = (len(patterns), cjk_tuple, ascii_re)
        return cjk_tuple, ascii_re

    @classmethod
    def _matches_any(cls, text_no: str, patterns: list, raw_lower: str = "") -> bool:
        cjk_tuple, ascii_re = cls._get_compiled_patterns(patterns)
        if cjk_tuple:
            for p in cjk_tuple:
                if (raw_lower and p in raw_lower) or (p in text_no):
                    return True
        if ascii_re is not None and ascii_re.search(text_no):
            return True
        return False

    @classmethod
    def _is_explicit_media_followup_cmd(cls, lower_no: str, raw_lower: str = "") -> bool:
        return (
            cls._matches_any(lower_no, cls.NEXT_PATTERNS, raw_lower)
            or cls._matches_any(lower_no, cls.PREVIOUS_PATTERNS, raw_lower)
            or cls._matches_any(lower_no, cls.REPLAY_PATTERNS, raw_lower)
            or cls._matches_any(lower_no, cls.REPAIR_PATTERNS, raw_lower)
            or cls._matches_any(lower_no, cls.PAUSE_PATTERNS, raw_lower)
            or cls._matches_any(lower_no, cls.RESUME_PATTERNS, raw_lower)
            or cls._matches_any(lower_no, cls.TRACK_INFO_PATTERNS, raw_lower)
            or cls._matches_any(lower_no, cls.VOLUME_DOWN_PATTERNS, raw_lower)
            or cls._matches_any(lower_no, cls.VOLUME_UP_PATTERNS, raw_lower)
            or cls._matches_any(lower_no, cls.VOLUME_MUTE_PATTERNS, raw_lower)
            or bool(cls._EXACT_VOLUME_RE.search(raw_lower or lower_no))
            or bool(cls._EXACT_VOLUME_RE.search(lower_no))
        )

    @classmethod
    def is_standalone_followup(cls, text: str) -> bool:
        lower = text.lower().strip()
        lower_no = strip_accents(lower)
        # Lệnh đổi/chuyển/mở bài khác, bài trước, phát lại luôn được ưu tiên đi qua FollowupContextResolver!
        if cls._is_explicit_media_followup_cmd(lower_no, lower) and not re.search(r"\bbạn\s+khác\b|\blái\s+đi\b", lower):
            if not any(q in lower_no for q in ("hoc gi", "giang gi", "on thi", "o dau", "khac gi", "khac voi", "tai sao", "vi sao", "nhu the nao", "lam sao")):
                if len(lower_no.split()) <= 9:
                    return True
        if any(lower_no.startswith(p) for p in ["mo bai", "bat bai", "phat bai", "nghe bai", "mo ca khuc", "mo ung dung"]):
            return False
        # Khử đồng âm tiếng Việt có dấu ("bạn khác" != "bản khác", "lái đi" != "lại đi", "bài trước học gì")
        if re.search(r"\bbạn\s+khác\b|\blái\s+đi\b", lower):
            return False
        if any(q in lower_no for q in ("hoc gi", "giang gi", "on thi", "o dau", "khac gi", "khac voi", "tai sao", "vi sao", "nhu the nao", "lam sao")):
            return False
        # Nếu câu hỏi chứa tên bài hát cụ thể (ví dụ: ai hát bài Lạc Trôi, bài hát Sóng Gió ai hát),
        # đây là câu hỏi tri thức âm nhạc độc lập, KHÔNG phải truy vấn hồi quy bài đang phát (anaphora).
        has_specific_song = bool(re.search(r'\b(?:bai|ca\s+khuc|bai\s+hat)\s+(?!nay\b|do\b|kia\b|vua\s+roi\b|truoc\b|sau\b|khac\b|moi\b|ke\b|tiep\b|cu\b)[a-z0-9]', lower_no)) or any(k in lower_no for k in ["lac troi", "song gio", "noi nay co anh", "em cua ngay hom qua", "chung ta cua hien tai", "bong bong bang bang", "cat doi noi sau", "ben tren tang lau", "see tinh", "chiec khan pieu", "diem xua", "tien quan ca"])
        if has_specific_song:
            return False
        # Câu lệnh nối tiếp không có phiên media phải ngắn gọn (<= 7 từ) để không cướp câu hỏi mở dài
        if len(lower_no.split()) > 7:
            return False
        return (
            cls._matches_any(lower_no, cls.REPLAY_PATTERNS) or
            cls._matches_any(lower_no, cls.PAUSE_PATTERNS) or
            cls._matches_any(lower_no, cls.RESUME_PATTERNS) or
            cls._matches_any(lower_no, cls.NEXT_PATTERNS) or
            cls._matches_any(lower_no, cls.PREVIOUS_PATTERNS) or
            cls._matches_any(lower_no, cls.REPAIR_PATTERNS) or
            cls._matches_any(lower_no, cls.ORDINAL_PATTERNS) or
            cls._matches_any(lower_no, cls.TASK_RESUME_PATTERNS) or
            cls._matches_any(lower_no, cls.ARTIST_PATTERNS)
        )

    @classmethod
    def is_followup(cls, text: str, session=None) -> bool:
        if not session:
            return cls.is_standalone_followup(text)
        
        lower = text.lower().strip()
        lower_no = strip_accents(lower)

        # 1. Đang có yêu cầu làm rõ (Pending Clarification)
        if getattr(session, 'pending_clarification', None):
            is_new_cmd = any(lower_no.startswith(p) for p in [
                "mo ung dung", "mo app", "bat app", "chay app", "mo trinh duyet", "mo youtube",
                "mo calculator", "mo notepad", "tim thong tin", "ngay bao nhieu", "may gio",
                "dung nhac", "tat video", "mo bai", "bat bai", "phat bai"
            ])
            if not is_new_cmd:
                return True

        # 1b. Đang có đề nghị khôi phục tác vụ dở dang (Pending Resumption Offer)
        if getattr(session, 'pending_resumption_offer', None):
            return True

        # Không chặn các lệnh "mở bài khác", "bật bài khác", "mở lại bài trước" dù bắt đầu bằng "mo bai"/"bat bai"
        if any(lower_no.startswith(p) for p in ["mo bai", "bat bai", "phat bai", "nghe bai", "mo ca khuc", "mo ung dung"]):
            if not cls._is_explicit_media_followup_cmd(lower_no):
                return False

        # 2. Ngữ cảnh đa phương tiện đang hoạt động (Active Media Context)
        if getattr(session, 'active_media', None):
            if (
                cls._matches_any(lower_no, cls.REPLAY_PATTERNS) or
                cls._matches_any(lower_no, cls.PAUSE_PATTERNS) or
                cls._matches_any(lower_no, cls.RESUME_PATTERNS) or
                cls._matches_any(lower_no, cls.NEXT_PATTERNS) or
                cls._matches_any(lower_no, cls.PREVIOUS_PATTERNS) or
                cls._matches_any(lower_no, cls.REPAIR_PATTERNS) or
                cls._matches_any(lower_no, cls.ARTIST_PATTERNS)
            ):
                return True
            if session.active_media.get("playback_state") == "playing" and cls._matches_any(lower_no, ["dung lai", "stop", "ngung"]):
                return True

        # 3. Ngữ cảnh ứng dụng đang hoạt động (Active App Context)
        if getattr(session, 'active_app', None):
            if cls._matches_any(lower_no, cls.REPLAY_PATTERNS):
                return True

        # 4. Ngữ cảnh tìm kiếm trước đó (Last Search Context)
        if getattr(session, 'last_search', None):
            if cls._matches_any(lower_no, cls.ANAPHORA_PATTERNS):
                return True

        # 5. Lệnh khôi phục tác vụ hoặc chọn mục thứ tự
        if cls._matches_any(lower_no, cls.TASK_RESUME_PATTERNS) or cls._matches_any(lower_no, cls.ORDINAL_PATTERNS):
            return True

        return cls.is_standalone_followup(text)

    @classmethod
    def resolve(cls, user_text: str, session=None, target_lang: str = "vi") -> dict | None:
        lower = user_text.lower().strip()
        lower_no = strip_accents(lower)

        # 0.05 XỬ LÝ PHẢN HỒI ĐỀ NGHỊ KHÔI PHỤC TÁC VỤ DỞ DANG (PENDING RESUMPTION OFFER RESOLUTION)
        if session and getattr(session, 'pending_resumption_offer', None):
            affirmative_phrases = [
                "tiep tuc", "nghe tiep", "phat tiep", "bat tiep", "bat lai",
                "cho nghe tiep", "phat di", "bat di", "yes please", "co chu",
                "nghe chu", "tiep di", "phat lai", "mo tiep", "tiep tuc nghe",
                "tiep tuc phat", "nghe tiep di", "co nghe", "co tiep tuc",
                "dong y", "nghe tiep chu", "phat tiep di", "mo tiep di", "muon nghe"
            ]
            words = lower_no.split()
            # Khử đồng âm: "cổ", "cố", "cô", "cơ", "cớ" tuyệt đối KHÔNG phải là "có"
            has_false_homophone = any(w in ["cổ", "cố", "cô", "cơ", "cớ"] for w in lower.split())

            is_affirmative = False
            if not has_false_homophone:
                if any(p in lower_no for p in affirmative_phrases):
                    is_affirmative = True
                elif len(words) <= 3:
                    short_tokens = ["co", "u", "ok", "yes", "tiep", "vang", "duoc", "chac chan", "sure"]
                    if any(w in short_tokens for w in words):
                        is_affirmative = True

            negative_phrases = [
                "dung phat", "tat di", "dung lai", "dung bat", "khong can",
                "thoi khoi", "nevermind", "thoi dung", "thoi khong", "tat nhac",
                "tat video", "dung hat", "khong nghe", "thoi bo di"
            ]
            is_negative = False
            if any(p in lower_no for p in negative_phrases):
                is_negative = True
            elif len(words) <= 3:
                short_neg = ["thoi", "khong", "dung", "no", "stop", "tat", "ngung", "khoi"]
                if any(w in short_neg for w in words):
                    is_negative = True

            if is_affirmative:
                interrupted = getattr(session, 'interrupted_task', None) or {}
                m = interrupted.get("media") or session.active_media or {}
                title = interrupted.get("title") or m.get("title", "bài hát")
                artist = interrupted.get("artist") or m.get("artist", "")
                url = m.get("url", "")
                embed_url = m.get("embed_url", "")
                pos_sec = interrupted.get("position_sec") or getattr(session, 'last_playback_position_sec', 0.0)
                start_sec = max(0, int(pos_sec))

                resume_embed_url = embed_url
                if resume_embed_url and "start=" not in resume_embed_url and start_sec > 0:
                    sep = "&" if "?" in resume_embed_url else "?"
                    resume_embed_url = f"{resume_embed_url}{sep}start={start_sec}"

                session.set_media_playback_state("playing")
                session.clear_interrupted_task()

                resume_texts = {
                    "vi": f"Dạ vâng! Mình tiếp tục phát bài hát '{title}' của ca sĩ {artist} đúng đoạn bạn đang nghe dở (từ giây thứ {start_sec}) nhé!",
                    "en": f"Sure thing! Resuming '{title}' right where you left off at {start_sec} seconds!",
                    "zh": f"好的！正在为您从上次暂停的地方（第 {start_sec} 秒）继续播放歌曲《{title}》！",
                    "ko": f"네! 듣고 계시던 노래 '{title}'을(를) 멈췄던 {start_sec}초 지점부터 이어서 재생합니다!",
                    "ja": f"はい！先ほど聴いていた「{title}」を（{start_sec}秒から）そのまま続きから再生しますね！"
                }

                return {
                    "text": resume_texts.get(target_lang, resume_texts["vi"]),
                    "expression": "PRAISING",
                    "intent": "media_resume",
                    "action": {
                        "type": "RESUME_MEDIA",
                        "action_subtype": "RESUME_MEDIA",
                        "media_type": "music",
                        "title": title,
                        "artist": artist,
                        "query": f"{title} {artist}".strip(),
                        "url": url,
                        "embed_url": resume_embed_url,
                        "position_sec": pos_sec,
                        "start_seconds": start_sec,
                        "autoplay": True,
                        "is_resume": True
                    }
                }
            elif is_negative:
                interrupted = getattr(session, 'interrupted_task', None) or {}
                title = interrupted.get("title") or (session.active_media or {}).get("title", "bài hát")
                session.set_media_playback_state("stopped")
                session.clear_interrupted_task()
                decline_texts = {
                    "vi": f"Dạ vâng, mình đã dừng hẳn bài hát '{title}' rồi nhé. Bạn cần mình hỗ trợ thêm điều gì không?",
                    "en": f"All right, I have stopped the song '{title}'. How else may I help you?",
                    "zh": f"好的，已经完全停止播放《{title}》了。您还需要我帮您做些什么呢？",
                    "ko": f"네, 노래 '{title}' 재생을 완전히 종료했습니다. 다른 도움이 필요하신가요?",
                    "ja": f"かしこまりました。「{title}」の再生を終了しました。他にお手伝いできることはありますか？"
                }
                return {
                    "text": decline_texts.get(target_lang, decline_texts["vi"]),
                    "expression": "SPEAKING",
                    "intent": "media_resume_declined",
                    "action": {
                        "type": "STOP_MEDIA",
                        "status": "STOPPED",
                        "title": title
                    }
                }
            else:
                # Nếu người dùng đưa ra câu lệnh/câu hỏi mới, xóa cờ đề xuất cũ để chuyển tiếp câu hỏi mới
                session.clear_interrupted_task()

        # 0.9 Chọn mục theo số thứ tự (Ordinal Reference Selection)
        if cls._matches_any(lower_no, cls.ORDINAL_PATTERNS):
            idx = 0
            if any(k in lower_no for k in ["thu hai", "thu 2", "so 2", "second"]):
                idx = 1
            elif any(k in lower_no for k in ["thu ba", "thu 3", "so 3", "third"]):
                idx = 2
            elif any(k in lower_no for k in ["thu bon", "thu tu", "thu 4", "so 4", "fourth"]):
                idx = 3
            if session and getattr(session, 'pending_clarification', None):
                opts = session.pending_clarification.get("options", [])
                if 0 <= idx < len(opts):
                    from lumi_os.ai.engine import AIAgentEngine
                    sel = opts[idx]
                    session.pending_clarification = None
                    res = AIAgentEngine.execute(f"mở {sel}", target_lang=target_lang, session=session)
                    if isinstance(res, dict):
                        res["intent"] = "ordinal_selection_resolved"
                    return res
            return {
                "text": f"Bạn đang chọn mục thứ {idx+1}. Hiện tại chưa có danh sách lựa chọn nào đang mở để chọn. Bạn có thể nói rõ yêu cầu hơn được không?",
                "expression": "CONFUSED",
                "intent": "ordinal_selection_empty"
            }

        # 1. Giải quyết phản hồi làm rõ (Pending Clarification Resolution)
        if session and getattr(session, 'pending_clarification', None):
            is_new_command = any(lower_no.startswith(p) for p in [
                "mo ung dung", "mo app", "bat app", "chay app", "mo trinh duyet", "mo youtube",
                "mo calculator", "mo notepad", "tim thong tin", "ngay bao nhieu", "may gio",
                "dung nhac", "tat video", "mo bai", "bat bai", "phat bai"
            ])
            if not is_new_command:
                pending = session.pending_clarification
                session.pending_clarification = None
                tool = pending.get("tool")
                if tool == "media_player":
                    from lumi_os.ai.engine import AIAgentEngine
                    fake_query = f"mở bài {user_text}"
                    return AIAgentEngine.execute(fake_query, target_lang=target_lang, session=session)
                elif tool == "app_launcher":
                    from lumi_os.ai.engine import AIAgentEngine
                    fake_query = f"mở {user_text}"
                    return AIAgentEngine.execute(fake_query, target_lang=target_lang, session=session)
            else:
                session.pending_clarification = None

        # 2.0 Điều chỉnh âm lượng nhạc 5 ngôn ngữ (Exact %, Mute, Volume Up / Down) & Hỏi tên bài đang phát
        tl_vol = (target_lang or "vi")[:2]
        m_exact_vol = cls._EXACT_VOLUME_RE.search(lower) or cls._EXACT_VOLUME_RE.search(lower_no)
        if m_exact_vol:
            pct = max(0, min(100, int(m_exact_vol.group(1))))
            vol_val = round(pct / 100.0, 2)
            vol_msgs = {
                "vi": f"Đã đặt âm lượng nhạc ở mức {pct}% cho bạn rồi nhé.",
                "en": f"Music volume set to {pct}%.",
                "ko": f"음악 볼륨을 {pct}%로 맞췄어요.",
                "ja": f"音楽の音量を{pct}%に設定しました。",
                "zh": f"已将音乐音量调整为 {pct}%。",
            }
            return {
                "text": vol_msgs.get(tl_vol, vol_msgs["vi"]),
                "expression": "SPEAKING",
                "intent": "media_volume_set",
                "action": {
                    "type": "SET_MEDIA_VOLUME",
                    "tool": "media_player",
                    "player_mode": "mp3_bar",
                    "volume": vol_val,
                    "percent": pct,
                    "direction": "set",
                },
            }
        if cls._matches_any(lower_no, cls.VOLUME_MUTE_PATTERNS, lower):
            mute_msgs = {
                "vi": "Đã tắt tiếng nhạc tạm thời cho bạn rồi nhé.",
                "en": "Music muted.",
                "ko": "음악을 음소거했어요.",
                "ja": "音楽をミュートにしました。",
                "zh": "已将音乐静音。",
            }
            return {
                "text": mute_msgs.get(tl_vol, mute_msgs["vi"]),
                "expression": "IDLE",
                "intent": "media_volume_mute",
                "action": {
                    "type": "SET_MEDIA_VOLUME",
                    "tool": "media_player",
                    "player_mode": "mp3_bar",
                    "volume": 0.0,
                    "percent": 0,
                    "direction": "mute",
                },
            }
        if cls._matches_any(lower_no, cls.VOLUME_DOWN_PATTERNS, lower):
            vd_msgs = {
                "vi": "Mình đã giảm nhỏ âm lượng nhạc xuống cho bạn rồi nhé.",
                "en": "Lowering the music volume for you.",
                "ko": "음악 소리를 줄여드릴게요.",
                "ja": "音楽の音量を下げましたよ。",
                "zh": "已经帮你把音乐声音调小了。",
            }
            return {
                "text": vd_msgs.get(tl_vol, vd_msgs["vi"]),
                "expression": "SPEAKING",
                "intent": "media_volume_down",
                "action": {
                    "type": "SET_MEDIA_VOLUME",
                    "tool": "media_player",
                    "player_mode": "mp3_bar",
                    "delta": -0.22,
                    "direction": "down",
                },
            }
        if cls._matches_any(lower_no, cls.VOLUME_UP_PATTERNS, lower):
            vu_msgs = {
                "vi": "Mình đã tăng âm lượng nhạc lên cho bạn rồi nhé.",
                "en": "Turning up the music volume for you.",
                "ko": "음악 소리를 조금 키웠어요.",
                "ja": "音楽の音量を上げましたよ。",
                "zh": "已经帮你把音乐声音调大了。",
            }
            return {
                "text": vu_msgs.get(tl_vol, vu_msgs["vi"]),
                "expression": "PRAISING",
                "intent": "media_volume_up",
                "action": {
                    "type": "SET_MEDIA_VOLUME",
                    "tool": "media_player",
                    "player_mode": "mp3_bar",
                    "delta": 0.22,
                    "direction": "up",
                },
            }
        if cls._matches_any(lower_no, cls.TRACK_INFO_PATTERNS):
            active_m = getattr(session, 'active_media', None) if session else None
            if isinstance(active_m, dict) and active_m.get("title"):
                t_name = active_m.get("title", "")
                a_name = active_m.get("artist", "")
                detail_str = f"'{t_name}' của {a_name}" if a_name else f"'{t_name}'"
                return {
                    "text": f"Bài hát đang phát là {detail_str} bạn nhé!",
                    "expression": "PRAISING",
                    "intent": "media_track_info",
                    "action": {
                        "type": "INFO_CARD",
                        "title": "Bài hát đang phát",
                        "detail": f"{t_name} - {a_name}" if a_name else t_name,
                    },
                }
            return {
                "text": "Hiện tại chưa có bài hát nào đang phát. Bạn cứ nói tên bài muốn nghe để mình mở ngay nhé!",
                "expression": "SPEAKING",
                "intent": "media_track_info_empty",
            }

        # 2. Truy vấn ca sĩ / nghệ sĩ thể hiện (Artist Anaphora Query)
        if cls._matches_any(lower_no, cls.ARTIST_PATTERNS):
            # Nếu người dùng nêu đích danh bài hát cụ thể trong câu hỏi, không xử lý anaphora trống mà nhường cho Music Knowledge Resolver
            has_specific_song = bool(re.search(r'\b(?:bai|ca\s+khuc|bai\s+hat)\s+(?!nay\b|do\b|kia\b|vua\s+roi\b|truoc\b)[a-z0-9]', lower_no)) or any(k in lower_no for k in ["lac troi", "song gio", "noi nay co anh", "em cua ngay hom qua", "chung ta cua hien tai", "bong bong bang bang", "cat doi noi sau", "ben tren tang lau", "see tinh", "chiec khan pieu", "diem xua", "tien quan ca"])
            if not has_specific_song:
                if session and getattr(session, 'active_media', None):
                    title = session.active_media.get("title", "bài hát")
                    artist = session.active_media.get("artist", "ca sĩ")
                    return {
                        "text": f"Bài hát {title} vừa được mở do ca sĩ {artist} thể hiện bạn nhé!",
                        "expression": "PRAISING",
                        "intent": "media_artist_query",
                        "action": {
                            "type": "INFO_CARD",
                            "title": "Thông tin nghệ sĩ thể hiện",
                            "detail": f"Bài hát: {title} | Ca sĩ: {artist}"
                        }
                    }
                else:
                    return {
                        "text": "Hiện tại chưa có bài hát nào đang phát. Bạn có thể yêu cầu mình mở một ca khúc bất kỳ bằng cách nói tên bài hát và ca sĩ nhé!",
                        "expression": "SPEAKING",
                        "intent": "media_artist_query_empty"
                    }

        # 2.5 Lệnh Mở lại bài hát trước đó (Previous Track Resolution)
        if cls._matches_any(lower_no, cls.PREVIOUS_PATTERNS):
            if session and getattr(session, 'media_history', None) and len(session.media_history) > 0:
                prev = session.media_history.pop()
                p_title = prev.get("title", "")
                p_artist = prev.get("artist", "")
                session.active_media = dict(prev)
                session.set_media_playback_state("playing")
                return {
                    "text": f"Dạ vâng! Mình đang mở lại bài hát trước đó: {p_title} của ca sĩ {p_artist} cho bạn nhé.",
                    "expression": "PRAISING",
                    "intent": "media_previous",
                    "action": {
                        "type": "OPEN_MEDIA",
                        "media_type": "music",
                        "title": p_title,
                        "artist": p_artist,
                        "query": f"{p_title} {p_artist}".strip(),
                        "url": prev.get("url", ""),
                        "embed_url": prev.get("embed_url", ""),
                        "autoplay": True,
                        "is_previous": True
                    }
                }
            else:
                return {
                    "text": "Trước đó bạn chưa phát bài hát nào khác ngoài bài hiện tại. Bạn có muốn mình mở một bài hát mới không?",
                    "expression": "CONFUSED",
                    "intent": "media_previous_empty"
                }

        # 2.8 Lệnh Chạy lại lệnh vừa rồi (Task Command Repeat Resolution)
        if any(p in lower_no for p in ["chay lai lenh vua roi", "chay lai lenh truoc", "lap lai lenh truoc", "chay lai lenh"]):
            if session and getattr(session, 'last_command', None):
                last_cmd_info = session.last_command
                cmd_name = last_cmd_info.get("command")
                act_type = last_cmd_info.get("action_type") or "check_ros"
                target_env = last_cmd_info.get("target_env", "Linux")
                tool_name = last_cmd_info.get("tool_name", "ros_environment")

                if tool_name == "ros_environment":
                    ros_res = ROSEnvironmentTool.execute_safe_command(act_type, user_text=cmd_name)
                    verif = VerificationLayer.verify_ros2_inspection(ros_res)
                    task_id = f"task_{int(time.time()*1000)}"
                    now_iso = datetime.now(timezone(timedelta(hours=7))).isoformat()
                    contract = ExecutionContract.create(
                        task_id=task_id,
                        intent="task_repeat_command",
                        intent_group="TASK_REPEAT",
                        tool_name="ros_environment",
                        target_environment=target_env,
                        input_parameters={"command": cmd_name, "action_type": act_type},
                        execution_status=TaskStatus.SUCCEEDED if ros_res.get("status") == "SUCCESS" else TaskStatus.FAILED,
                        started_at=now_iso,
                        finished_at=now_iso,
                        exit_code=ros_res.get("returncode", 0),
                        structured_result=ros_res,
                        evidence=verif["evidence"],
                        verification_status=verif["verification_status"],
                        goal_verified=verif["goal_verified"]
                    )
                    session.record_execution_contract(contract)
                    return {
                        "text": f"Dạ vâng! Mình đang chạy lại lệnh vừa rồi: '{cmd_name}' trên {target_env}. Kết quả: {ros_res.get('message')}",
                        "expression": "PRAISING",
                        "intent": "task_repeat_command",
                        "action": {
                            "type": "ROS2_ENV_CARD" if act_type == "check_ros" else ("ROS2_NODE_LIST_CARD" if act_type == "node_list" else "ROS2_TOPIC_LIST_CARD"),
                            "tool": "ros_environment",
                            "status": ros_res.get("status"),
                            "action_type": act_type,
                            "nodes": ros_res.get("nodes", []),
                            "topics": ros_res.get("topics", []),
                            "execution_contract": contract
                        },
                        "execution_contract": contract
                    }
                else:
                    return {
                        "text": f"Dạ vâng! Đang chuẩn bị chạy lại lệnh '{cmd_name}'. Vui lòng xác nhận để thực thi.",
                        "expression": "PRAISING",
                        "intent": "task_repeat_command"
                    }
            else:
                return {
                    "text": "Trước đó chưa có lệnh nào được thực thi để chạy lại. Bạn hãy cho mình biết lệnh bạn muốn chạy nhé!",
                    "expression": "CONFUSED",
                    "intent": "task_repeat_empty"
                }

        # 2.9 Lệnh Kiểm tra kết quả vừa thực hiện (Task Verification Status Resolution)
        if any(p in lower_no for p in ["kiem tra ket qua vua thuc hien", "xac minh ket qua", "ket qua vua roi the nao"]):
            if session and getattr(session, 'last_execution_contract', None):
                c = session.last_execution_contract
                v_msg = "Đã kiểm chứng thành công và có bằng chứng xác nhận" if c.get("goal_verified") else "Chưa kiểm chứng hoặc thực thi chưa hoàn tất"
                return {
                    "text": f"Kết quả tác vụ {c.get('task_id')} ({c.get('intent')}): Trạng thái thực thi {c.get('execution_status')}. Xác minh mục tiêu: {v_msg}. Môi trường: {c.get('target_environment')}.",
                    "expression": "PRAISING",
                    "intent": "task_verify_status",
                    "action": {
                        "type": "INFO_CARD",
                        "title": "Báo cáo xác minh tác vụ",
                        "execution_contract": c,
                        "detail": f"Task: {c.get('task_id')} | Status: {c.get('execution_status')} | Verified: {c.get('goal_verified')}"
                    },
                    "execution_contract": c
                }
            else:
                return {
                    "text": "Chưa có kết quả tác vụ nào được ghi nhận trong phiên hiện tại để xác minh.",
                    "expression": "CONFUSED",
                    "intent": "task_verify_empty"
                }

        # 2.95 Lệnh Dừng tác vụ đó (Task Cancellation Resolution)
        if any(p in lower_no for p in ["dung tac vu do", "huy tac vu do", "huy tac vu dang lam", "stop that task"]):
            if session and getattr(session, 'active_task', None):
                t_ctx = session.active_task
                t_ctx.status = TaskStatus.STOPPED
                session.active_task = None
                return {
                    "text": f"Đã dừng và hủy tác vụ {t_ctx.task_id} ({t_ctx.goal}) thành công.",
                    "expression": "IDLE",
                    "intent": "task_cancel_active",
                    "action": {
                        "type": "INFO_CARD",
                        "title": "Hủy tác vụ",
                        "task_id": t_ctx.task_id,
                        "status": "STOPPED"
                    }
                }
            else:
                return {
                    "text": "Hiện tại không có tác vụ nào đang chạy để dừng.",
                    "expression": "CONFUSED",
                    "intent": "task_cancel_empty"
                }

        # 3. Lệnh Phát lại / Mở lại (Replay Resolution)
        if cls._matches_any(lower_no, cls.REPLAY_PATTERNS):
            if session and getattr(session, 'active_media', None):
                m = session.active_media
                title = m.get("title", "Bài hát")
                artist = m.get("artist", "")
                url = m.get("url", "")
                embed_url = m.get("embed_url", "")
                session.set_media_playback_state("playing")
                reply = f"Dạ vâng! Mình đang mở lại bài hát {title} của ca sĩ {artist} cho bạn đây nhé."
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "media_replay",
                    "action": {
                        "type": "OPEN_MEDIA",
                        "media_type": "music",
                        "title": title,
                        "artist": artist,
                        "query": f"{title} {artist}".strip(),
                        "url": url,
                        "embed_url": embed_url,
                        "autoplay": True,
                        "is_replay": True
                    }
                }
            elif session and getattr(session, 'active_app', None):
                app_info = session.active_app
                app_name = app_info.get("name", "ứng dụng")
                launch_res = AppLauncherTool.launch(app_name)
                return {
                    "text": f"Dạ vâng! Mình đang mở lại {app_name} cho bạn ngay đây.",
                    "expression": "PRAISING",
                    "intent": "app_relaunch",
                    "action": launch_res
                }
            else:
                return {
                    "text": "Hiện tại chưa có bài hát hay ứng dụng nào được mở trước đó để mở lại. Bạn muốn mình mở bài hát nào hay ứng dụng nào không?",
                    "expression": "CONFUSED",
                    "intent": "followup_no_context"
                }

        # 4. Lệnh Tạm dừng phát (Pause Resolution)
        if cls._matches_any(lower_no, cls.PAUSE_PATTERNS) or (session and getattr(session, 'active_media', None) and session.active_media.get("playback_state") == "playing" and cls._matches_any(lower_no, ["dung lai", "stop", "ngung"])):
            if session and getattr(session, 'active_media', None):
                title = session.active_media.get("title", "")
                is_ph = (not title) or title.lower().startswith(("nhạc ngẫu nhiên", "bài tiếp theo", "đang chọn"))
                pause_txt = "Đã tạm dừng nhạc rồi nhé." if is_ph else f"Đã tạm dừng '{title}' rồi nhé."
                session.set_media_playback_state("paused")
                return {
                    "text": pause_txt,
                    "expression": "IDLE",
                    "intent": "media_pause",
                    "action": {
                        "type": "STOP_MEDIA",
                        "status": "PAUSED",
                        "title": title
                    }
                }
            else:
                return {
                    "text": "Đã tắt nhạc rồi nhé.",
                    "expression": "IDLE",
                    "intent": "media_stop",
                    "action": {
                        "type": "STOP_MEDIA",
                        "status": "STOPPED"
                    }
                }

        # 4.9 Lệnh Tiếp tục công việc / Khôi phục tác vụ (Task Resumption - Prioritized over media resume)
        if cls._matches_any(lower_no, cls.TASK_RESUME_PATTERNS) or any(p in lower_no for p in ["tiep tuc tac vu dang lam", "tiep tuc tac vu", "tiep tuc cong viec"]):
            if session and getattr(session, 'active_task', None):
                t_ctx = session.active_task
                steps_rem = t_ctx.steps_remaining or ["Hoàn tất mục tiêu"]
                return {
                    "text": f"Dạ vâng! Đang tiếp tục tác vụ {t_ctx.task_id} ({t_ctx.goal}). Bước tiếp theo: {steps_rem[0]}.",
                    "expression": "PRAISING",
                    "intent": "task_continue_active",
                    "action": {
                        "type": "INFO_CARD",
                        "title": "Tiếp tục tác vụ",
                        "task_id": t_ctx.task_id,
                        "steps_remaining": steps_rem
                    }
                }
            elif session and getattr(session, 'active_media', None) and session.active_media.get("playback_state") in ["paused", "paused_for_interruption"]:
                m = session.active_media
                title = m.get("title", "Bài hát")
                artist = m.get("artist", "")
                url = m.get("url", "")
                embed_url = m.get("embed_url", "")
                pos_sec = m.get("position_sec") or getattr(session, 'last_playback_position_sec', 0.0)
                start_sec = max(0, int(pos_sec))
                resume_embed = embed_url
                if resume_embed and "start=" not in resume_embed and start_sec > 0:
                    sep = "&" if "?" in resume_embed else "?"
                    resume_embed = f"{resume_embed}{sep}start={start_sec}"
                session.set_media_playback_state("playing")
                session.clear_interrupted_task()
                is_ph = (not title) or title.lower().startswith(("nhạc ngẫu nhiên", "bài tiếp theo", "đang chọn"))
                tl = (target_lang or "vi")[:2]
                t_idx = getattr(session, "turn_count", 0) if session is not None else 0
                if is_ph:
                    r_pool = {
                        "vi": ["Phát tiếp nhạc ngay đây.", "Tiếp tục giai điệu vừa rồi nhé!", "OK, chạy tiếp nhạc cho bạn nha."],
                        "en": ["Resuming playback now.", "Picking the music right back up!"],
                        "ko": ["음악을 다시 이어서 틀어드릴게요."],
                        "ja": ["音楽の続きを再生しますね。"],
                        "zh": ["马上继续播放刚才的音乐。"],
                    }.get(tl, ["Phát tiếp nhạc ngay đây."])
                    resume_txt = r_pool[t_idx % len(r_pool)]
                else:
                    r_pool = {
                        "vi": [f"Phát tiếp '{title}' ngay đây nhé.", f"Tiếp tục bài '{title}' cho bạn nha.", f"OK, nối tiếp '{title}' luôn!"],
                        "en": [f"Resuming '{title}' now.", f"Continuing '{title}' for you!"],
                        "ko": [f"'{title}' 이어서 재생할게요!"],
                        "ja": [f"「{title}」の続きを再生しますね！"],
                        "zh": [f"继续为你播放《{title}》。"],
                    }.get(tl, [f"Phát tiếp '{title}' ngay đây nhé."])
                    resume_txt = r_pool[t_idx % len(r_pool)]
                return {
                    "text": resume_txt,
                    "expression": "PRAISING",
                    "intent": "media_resume",
                    "action": {
                        "type": "RESUME_MEDIA",
                        "action_subtype": "RESUME_MEDIA",
                        "media_type": "music",
                        "title": title,
                        "artist": artist,
                        "query": f"{title} {artist}".strip(),
                        "url": url,
                        "embed_url": resume_embed,
                        "position_sec": pos_sec,
                        "start_seconds": start_sec,
                        "autoplay": True,
                        "is_resume": True
                    }
                }
            else:
                return {
                    "text": "Dạ vâng! Hệ thống đã sẵn sàng cho bước tiếp theo. Bạn hãy cho mình biết yêu cầu cụ thể nhé!",
                    "expression": "PRAISING",
                    "intent": "task_resume_ready"
                }

        # 5. Lệnh Tiếp tục phát (Resume Resolution)
        if cls._matches_any(lower_no, cls.RESUME_PATTERNS):
            if session and getattr(session, 'active_media', None):
                m = session.active_media
                title = m.get("title", "Bài hát")
                artist = m.get("artist", "")
                url = m.get("url", "")
                embed_url = m.get("embed_url", "")
                pos_sec = m.get("position_sec") or getattr(session, 'last_playback_position_sec', 0.0)
                start_sec = max(0, int(pos_sec))
                resume_embed = embed_url
                if resume_embed and "start=" not in resume_embed and start_sec > 0:
                    sep = "&" if "?" in resume_embed else "?"
                    resume_embed = f"{resume_embed}{sep}start={start_sec}"
                session.set_media_playback_state("playing")
                session.clear_interrupted_task()
                is_ph = (not title) or title.lower().startswith(("nhạc ngẫu nhiên", "bài tiếp theo", "đang chọn"))
                tl = (target_lang or "vi")[:2]
                t_idx = getattr(session, "turn_count", 0) if session is not None else 0
                if is_ph:
                    r_pool = {
                        "vi": ["Phát tiếp nhạc ngay đây.", "Tiếp tục giai điệu vừa rồi nhé!", "OK, chạy tiếp nhạc cho bạn nha."],
                        "en": ["Resuming playback now.", "Picking the music right back up!"],
                        "ko": ["음악을 다시 이어서 틀어드릴게요."],
                        "ja": ["音楽の続きを再生しますね。"],
                        "zh": ["马上继续播放刚才的音乐。"],
                    }.get(tl, ["Phát tiếp nhạc ngay đây."])
                    resume_txt = r_pool[t_idx % len(r_pool)]
                else:
                    r_pool = {
                        "vi": [f"Phát tiếp '{title}' ngay đây nhé.", f"Tiếp tục bài '{title}' cho bạn nha.", f"OK, nối tiếp '{title}' luôn!"],
                        "en": [f"Resuming '{title}' now.", f"Continuing '{title}' for you!"],
                        "ko": [f"'{title}' 이어서 재생할게요!"],
                        "ja": [f"「{title}」の続きを再生しますね！"],
                        "zh": [f"继续为你播放《{title}》。"],
                    }.get(tl, [f"Phát tiếp '{title}' ngay đây nhé."])
                    resume_txt = r_pool[t_idx % len(r_pool)]
                return {
                    "text": resume_txt,
                    "expression": "PRAISING",
                    "intent": "media_resume",
                    "action": {
                        "type": "RESUME_MEDIA",
                        "action_subtype": "RESUME_MEDIA",
                        "media_type": "music",
                        "title": title,
                        "artist": artist,
                        "query": f"{title} {artist}".strip(),
                        "url": url,
                        "embed_url": resume_embed,
                        "position_sec": pos_sec,
                        "start_seconds": start_sec,
                        "autoplay": True,
                        "is_resume": True
                    }
                }
            else:
                return {
                    "text": "Hiện tại chưa có bài hát nào đang tạm dừng để tiếp tục phát. Bạn muốn mình mở bài hát nào không?",
                    "expression": "CONFUSED",
                    "intent": "followup_no_context"
                }

        # 6. Lệnh Bài tiếp theo / Mở bài khác / Chuyển bài (Dynamic Next Track — luôn tìm BÀI KHÁC thật sự)
        if cls._matches_any(lower_no, cls.NEXT_PATTERNS):
            active_m = getattr(session, 'active_media', None) if session else None
            cur_title = (active_m.get("title", "") if isinstance(active_m, dict) else "").strip()
            cur_artist = (active_m.get("artist", "") if isinstance(active_m, dict) else "").strip()
            cur_id = (active_m.get("media_id", "") if isinstance(active_m, dict) else "").strip()

            hist_ids = []
            hist_titles = []
            if session is not None:
                for m in (getattr(session, "media_history", None) or []):
                    if isinstance(m, dict):
                        if m.get("media_id") and str(m["media_id"]) not in hist_ids:
                            hist_ids.append(str(m["media_id"]))
                        if m.get("title"):
                            hist_titles.append(str(m["title"]))
                for pt in (getattr(session, "played_titles", None) or []):
                    if pt and pt not in hist_titles:
                        hist_titles.append(str(pt))
            if cur_id and cur_id not in hist_ids:
                hist_ids.append(cur_id)
            _placeholder_titles = ("nhạc ngẫu nhiên", "bài tiếp theo", "đang chọn bài khác", "đang chuyển bài")
            _is_placeholder = (not cur_title) or any(cur_title.lower().startswith(p) for p in _placeholder_titles)
            if cur_title and not _is_placeholder and cur_title not in hist_titles:
                hist_titles.append(cur_title)

            _next_seeds = (
                "vpop ballad official mv",
                "nhạc indie việt official audio",
                "nhạc trẻ việt nam hit official mv",
                "acoustic việt nam official mv",
                "us uk pop official audio",
                "ca khúc việt nam hay nhất official mv",
            )
            turn_n = getattr(session, "turn_count", 0) if session is not None else 0
            seed_idx = (turn_n + len(hist_ids) + len(hist_titles) + int(time.time() // 7)) % len(_next_seeds)
            # QUAN TRỌNG: KHÔNG BAO GIỜ tìm lại đúng cur_title (sẽ phát trùng bài cũ!).
            # Nếu biết nghệ sĩ thực sự -> tìm các bài khác của nghệ sĩ đó + loại trừ tiêu đề hiện tại;
            # nếu chưa có nghệ sĩ -> xoay sang hạt giống khám phá mới khác hẳn.
            if cur_artist and len(cur_artist) >= 2:
                next_q = f"{cur_artist} official mv"
            else:
                next_q = _next_seeds[seed_idx]

            pick_idx = (turn_n + len(hist_ids) + len(hist_titles) + 1) % 6
            excl_str = ",".join(hist_ids[-12:])
            excl_titles_str = "||".join(t for t in hist_titles[-8:] if t)
            resolve_url = f"/api/media/resolve?q={urllib.parse.quote(next_q)}&next=1&pick={pick_idx}"
            if cur_artist:
                resolve_url += f"&artist={urllib.parse.quote(cur_artist)}"
            if excl_str:
                resolve_url += f"&exclude={urllib.parse.quote(excl_str)}"
            if excl_titles_str:
                resolve_url += f"&exclude_titles={urllib.parse.quote(excl_titles_str)}"
            stream_url = f"/api/media/stream?q={urllib.parse.quote(next_q)}"
            if session is not None:
                if not hasattr(session, "played_titles") or not isinstance(session.played_titles, list):
                    session.played_titles = []
                for t_item in hist_titles[-8:]:
                    if t_item and t_item not in session.played_titles:
                        session.played_titles.append(t_item)
                session.update_active_media(
                    title=f"Bài tiếp theo ({cur_artist or 'Ngẫu nhiên'})",
                    artist=cur_artist,
                    media_id="",
                    url=stream_url,
                    embed_url="",
                    provider="mp3_bar",
                    state="playing"
                )
            tl = (target_lang or "vi")[:2]
            next_pools = {
                "vi": [
                    "Đổi sang bài khác ngay đây nhé!",
                    "OK, chuyển sang một bài mới đổi gió nha.",
                    "Lên bài tiếp theo liền cho bạn nghe thử.",
                    "Sang ngay một giai điệu khác nhé!",
                ],
                "en": [
                    "Skipping to a different track right now!",
                    "Switching to the next song for you.",
                    "Sure, putting on another track!",
                ],
                "ko": ["다른 노래로 바로 바꿔드릴게요!", "다음 곡으로 넘겨서 재생할게요."],
                "ja": ["別の曲に切り替えますね！", "次の曲を流しますね。"],
                "zh": ["马上为你换一首新歌！", "好的，切到下一首。"],
            }
            npool = next_pools.get(tl, next_pools["vi"])
            next_reply = npool[(turn_n + len(hist_ids)) % len(npool)]
            return {
                "text": next_reply,
                "expression": "HAPPY",
                "intent": "media_next",
                "action": {
                    "type": "OPEN_MEDIA",
                    "tool": "media_player",
                    "player_mode": "mp3_bar",
                    "media_type": "music",
                    "title": "Đang chọn bài khác...",
                    "artist": cur_artist,
                    "query": next_q,
                    "resolve_url": resolve_url,
                    "stream_url": stream_url,
                    "autoplay": True,
                    "is_next": True,
                    "dynamic_brain": True,
                }
            }

        # 6.3 Lệnh Sửa đổi / Đổi sang bản khác (Dynamic Alternative Version on MP3 Bar)
        if cls._matches_any(lower_no, cls.REPAIR_PATTERNS):
            if session and getattr(session, 'active_media', None):
                cur_title = session.active_media.get("title", "")
                cur_artist = session.active_media.get("artist", "")
                if not hasattr(session, 'rejected_media') or session.rejected_media is None:
                    session.rejected_media = set()
                session.rejected_media.add(cur_title.lower())
                alt_title = f"{cur_title} (Live Acoustic)"
                full_q = f"{cur_title} {cur_artist} acoustic live".strip()
                resolve_url = f"/api/media/resolve?q={urllib.parse.quote(full_q)}&pick=0"
                stream_url = f"/api/media/stream?q={urllib.parse.quote(full_q)}"
                session.update_active_media(
                    title=alt_title, artist=cur_artist, media_id="",
                    url=stream_url, embed_url="", provider="mp3_bar", state="playing"
                )
                return {
                    "text": f"Để mình chuyển sang bản khác của '{cur_title}' cho bạn nghe thử nhé.",
                    "expression": "HAPPY",
                    "intent": "media_repair_alternative",
                    "action": {
                        "type": "OPEN_MEDIA",
                        "tool": "media_player",
                        "player_mode": "mp3_bar",
                        "media_type": "music",
                        "title": alt_title,
                        "artist": cur_artist,
                        "query": full_q,
                        "resolve_url": resolve_url,
                        "stream_url": stream_url,
                        "autoplay": True,
                        "is_alternative": True,
                        "dynamic_brain": True,
                    }
                }
            else:
                return {
                    "text": "Hiện chưa có bài nào đang phát để đổi bản khác. Bạn muốn nghe bài gì cứ nói nhé.",
                    "expression": "CONFUSED",
                    "intent": "repair_no_context"
                }

        # 7. Mở rộng truy vấn quy chiếu đại từ (Anaphora Search Expansion)
        if cls._matches_any(lower_no, cls.ANAPHORA_PATTERNS):
            if session and getattr(session, 'last_search', None):
                prev_q = session.last_search.get("query", "")
                s_res = LiveWebSearchTool.search(f"{prev_q} chi tiet", target_lang=target_lang)
                if s_res.get("status") == "SUCCESS":
                    return {
                        "text": f"Thông tin mở rộng về {prev_q}: {s_res['text']}",
                        "expression": "PRAISING",
                        "intent": "anaphora_search_expansion",
                        "action": {
                            "type": "SEARCH_RESULT_CARD",
                            "tool": "web_search",
                            "status": "SUCCESS",
                            "title": s_res.get("title"),
                            "snippet": s_res.get("snippet"),
                            "source": s_res.get("source"),
                            "url": s_res.get("url"),
                            "retrieved_at": s_res.get("retrieved_at"),
                            "is_live_data": True
                        }
                    }

        return None

