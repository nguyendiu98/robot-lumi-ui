#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pedagogy, Phonetic Assessment, Choreography, Learner Profile & Hardware Guardrail (LUMI OS v10.0)."""
import copy
import json
import math
import os
import re
import threading
import time
import unicodedata

from lumi_os.ai.language import strip_accents, detect_language
from lumi_os.ai.campus_kb import LANGUAGE_CURRICULUM

class HardwareSafetyGuardrail:
    """
    Module G: Lớp bảo vệ phần cứng và điều hòa chuyển động cơ cấu servo (ROS 2 HAL).
    Chống giật bánh răng, tự động giới hạn góc an toàn (Soft Limits)
    và điều hòa tốc độ di chuyển (Slew Rate Limiting).
    """
    PAN_MIN = 15.0
    PAN_MAX = 165.0
    TILT_MIN = 30.0
    TILT_MAX = 120.0
    NEUTRAL_PAN = 90.0
    NEUTRAL_TILT = 90.0

    MAX_PAN_RATE = 90.0   # Tối đa 90 độ / giây
    MAX_TILT_RATE = 60.0  # Tối đa 60 độ / giây

    def __init__(self):
        self.current_pan = self.NEUTRAL_PAN
        self.current_tilt = self.NEUTRAL_TILT
        self.last_update_time = time.time()
        self.last_command_time = time.time()

    def clamp_and_slew(self, target_pan: float, target_tilt: float = 90.0) -> tuple:
        now = time.time()
        dt = max(0.001, min(0.5, now - self.last_update_time))
        self.last_update_time = now

        try:
            p_raw = float(target_pan)
            t_raw = float(target_tilt)
            if not (math.isfinite(p_raw) and math.isfinite(t_raw)):
                raise ValueError("Non-finite servo target")
            p = max(self.PAN_MIN, min(self.PAN_MAX, p_raw))
            t = max(self.TILT_MIN, min(self.TILT_MAX, t_raw))
        except (ValueError, TypeError):
            p, t = self.NEUTRAL_PAN, self.NEUTRAL_TILT

        if not math.isfinite(self.current_pan):
            self.current_pan = self.NEUTRAL_PAN
        if not math.isfinite(self.current_tilt):
            self.current_tilt = self.NEUTRAL_TILT

        max_pan_step = self.MAX_PAN_RATE * dt
        diff_pan = p - self.current_pan
        if abs(diff_pan) > max_pan_step:
            p = self.current_pan + math.copysign(max_pan_step, diff_pan)

        max_tilt_step = self.MAX_TILT_RATE * dt
        diff_tilt = t - self.current_tilt
        if abs(diff_tilt) > max_tilt_step:
            t = self.current_tilt + math.copysign(max_tilt_step, diff_tilt)

        self.current_pan = p
        self.current_tilt = t
        return round(p, 2), round(t, 2)

    def apply_hardware_command(self, pan: float, tilt: float = 90.0) -> dict:
        warnings = []
        is_safe = True

        try:
            p_val = float(pan)
            t_val = float(tilt)
            if not (math.isfinite(p_val) and math.isfinite(t_val)):
                raise ValueError("Non-finite servo angle")
        except (ValueError, TypeError):
            return {
                "pan": self.NEUTRAL_PAN,
                "tilt": self.NEUTRAL_TILT,
                "target_pan": self.NEUTRAL_PAN,
                "target_tilt": self.NEUTRAL_TILT,
                "warnings": ["Giá trị góc không hợp lệ (NaN/Inf/None) -> Đã khôi phục góc trung lập 90°"],
                "safe": False
            }

        clamped_pan = p_val
        if p_val < self.PAN_MIN:
            clamped_pan = self.PAN_MIN
            warnings.append(f"Pan {p_val}° thấp hơn giới hạn an toàn {self.PAN_MIN}° -> Đã ghim ở {self.PAN_MIN}°")
            is_safe = False
        elif p_val > self.PAN_MAX:
            clamped_pan = self.PAN_MAX
            warnings.append(f"Pan {p_val}° vượt quá giới hạn an toàn {self.PAN_MAX}° -> Đã ghim ở {self.PAN_MAX}°")
            is_safe = False

        clamped_tilt = t_val
        if t_val < self.TILT_MIN:
            clamped_tilt = self.TILT_MIN
            warnings.append(f"Tilt {t_val}° thấp hơn giới hạn an toàn {self.TILT_MIN}° -> Đã ghim ở {self.TILT_MIN}°")
            is_safe = False
        elif t_val > self.TILT_MAX:
            clamped_tilt = self.TILT_MAX
            warnings.append(f"Tilt {t_val}° vượt quá giới hạn an toàn {self.TILT_MAX}° -> Đã ghim ở {self.TILT_MAX}°")
            is_safe = False

        slew_pan, slew_tilt = self.clamp_and_slew(clamped_pan, clamped_tilt)

        return {
            "pan": slew_pan,
            "tilt": slew_tilt,
            "target_pan": clamped_pan,
            "target_tilt": clamped_tilt,
            "warnings": warnings,
            "safe": is_safe
        }


class PhoneticAssessmentEngine:
    """
    Module H: Động cơ Đánh giá Âm vị học và Chẩn đoán Khẩu hình Đa ngôn ngữ (5 thứ tiếng: VI, EN, ZH, JA, KO).
    Cung cấp:
      1. Ngân hàng câu luyện âm chuẩn sư phạm (DRILL_BANK)
      2. Chấm điểm chi tiết câu phát âm so với câu mẫu (assess)
      3. Chẩn đoán nhanh trong luồng đàm thoại tự do (quick_evaluate)
    """
    DRILL_BANK = {
        "vi": [
            {
                "id": "vi_drill_1",
                "target_text": "Lúa nếp là lúa nếp làng, lúa lên lớp lớp lòng nàng lâng lâng",
                "phonetic_guide": "/lǔə nep lǎː lǔə nep laːŋ, lǔə len ləp ləp lawŋ naːŋ ləŋ ləŋ/",
                "translation": "Vietnamese tongue twister for L/N differentiation",
                "focus": "Phân biệt phụ âm đầu L / N và thanh điệu Tiếng Việt",
                "difficulty": "Trung cấp"
            },
            {
                "id": "vi_drill_2",
                "target_text": "Rõ ràng rành mạch trong từng câu chữ",
                "phonetic_guide": "/rɔ̌ː raːŋ rǎjŋ mək ʈawŋ tɨŋ kəw cɨ̌/",
                "translation": "Clear and distinct pronunciation in every syllable",
                "focus": "Phát âm phụ âm rung R và thanh hỏi / ngã / nặng",
                "difficulty": "Cơ bản"
            },
            {
                "id": "vi_drill_3",
                "target_text": "Nồi đồng nấu ốc, nồi đất nấu ếch",
                "phonetic_guide": "/noj dowŋ nəw əwk, noj dət nəw ek/",
                "translation": "Copper pot cooks snails, clay pot cooks frogs",
                "focus": "Khẩu hình âm tắc /d/ và âm mũi /n/",
                "difficulty": "Nâng cao"
            }
        ],
        "en": [
            {
                "id": "en_drill_1",
                "target_text": "Comfortable and thoroughly professional",
                "phonetic_guide": "/ˈkʌmftəbl ænd ˈθʌrəli prəˈfeʃənl/",
                "translation": "Thoải mái và hoàn toàn chuyên nghiệp",
                "focus": "Voiceless dental fricative /θ/ and syllable reduction",
                "difficulty": "Advanced"
            },
            {
                "id": "en_drill_2",
                "target_text": "She sells seashells by the seashore",
                "phonetic_guide": "/ʃiː sɛlz ˈsiːˌʃɛlz baɪ ðə ˈsiːˌʃɔːr/",
                "translation": "Cô ấy bán vỏ sò bên bờ biển",
                "focus": "Contrast between alveolar /s/ and postalveolar /ʃ/",
                "difficulty": "Intermediate"
            },
            {
                "id": "en_drill_3",
                "target_text": "Think thirty thrilling thoughts together",
                "phonetic_guide": "/θɪŋk ˈθɜːti ˈθrɪlɪŋ θɔːts təˈɡɛðər/",
                "translation": "Cùng nhau nghĩ ba mươi ý nghĩ đầy hứng khởi",
                "focus": "Dental fricatives /θ/ and /ð/ consonant clusters",
                "difficulty": "Advanced"
            }
        ],
        "zh": [
            {
                "id": "zh_drill_1",
                "target_text": "四是四，十是十，十四是十四，四十是四十",
                "phonetic_guide": "Sì shì sì, shí shì shí, shísì shì shísì, sìshí shì sìshí",
                "translation": "Bốn là bốn, mười là mười, mười bốn là mười bốn, bốn mươi là bốn mươi",
                "focus": "Phân biệt phụ âm uốn lưỡi sh/s và thanh điệu 4 và 2",
                "difficulty": "Nâng cao"
            },
            {
                "id": "zh_drill_2",
                "target_text": "你好，很高兴认识你！",
                "phonetic_guide": "Nǐ hǎo, hěn gāoxìng rènshí nǐ!",
                "translation": "Xin chào, rất vui được làm quen với bạn!",
                "focus": "Biến điệu thanh 3 (Half 3rd tone) và âm nhẹ",
                "difficulty": "Cơ bản"
            },
            {
                "id": "zh_drill_3",
                "target_text": "吃葡萄不吐葡萄皮，不吃葡萄倒吐葡萄皮",
                "phonetic_guide": "Chī pútao bù tǔ pútao pí, bù chī pútao dào tǔ pútao pí",
                "translation": "Ăn nho không nhả vỏ nho, không ăn nho lại nhả vỏ nho",
                "focus": "Âm bật hơi /pʰ/ và phụ âm mặt lưỡi ch /ʈʂʰ/",
                "difficulty": "Nâng cao"
            }
        ],
        "ja": [
            {
                "id": "ja_drill_1",
                "target_text": "東京特許許可局局長",
                "phonetic_guide": "Tōkyō tokkyo kyokakyoku kyokuchō",
                "translation": "Cục trưởng Cục Cấp phép Sáng chế Tokyo",
                "focus": "Âm ghép 拗音 (kkyo, kyo) và trường âm 長音",
                "difficulty": "Nâng cao"
            },
            {
                "id": "ja_drill_2",
                "target_text": "切手を買ってきてください",
                "phonetic_guide": "Kitte o katte kite kudasai",
                "translation": "Xin vui lòng mua tem giúp tôi",
                "focus": "Âm ngắt 促音 (っ - sokuon) giữ đúng 1 phách",
                "difficulty": "Trung cấp"
            },
            {
                "id": "ja_drill_3",
                "target_text": "すもももももももものうち",
                "phonetic_guide": "Sumomo mo momo mo momo no uchi",
                "translation": "Mận hay đào thì đều thuộc họ đào cả",
                "focus": "Trường âm môi /m/ và tiết tấu ngắt nhịp mora",
                "difficulty": "Trung cấp"
            }
        ],
        "ko": [
            {
                "id": "ko_drill_1",
                "target_text": "간장 공장 공장장은 강 공장장이다",
                "phonetic_guide": "Ganjang gongjang gongjangjangeun gang gongjangjang-ida",
                "translation": "Quản đốc xưởng nước tương là quản đốc Kang",
                "focus": "Phụ âm cuối Patchim /ŋ/ và phụ âm căng/bật",
                "difficulty": "Nâng cao"
            },
            {
                "id": "ko_drill_2",
                "target_text": "안녕하세요, 만나서 반갑습니다",
                "phonetic_guide": "Annyeonghaseyo, mannaseo bangabseumnida",
                "translation": "Xin chào, rất vui được gặp bạn",
                "focus": "Nối âm /n/ và biến âm phụ âm mũi",
                "difficulty": "Cơ bản"
            },
            {
                "id": "ko_drill_3",
                "target_text": "경찰청 창살 쇠창살",
                "phonetic_guide": "Gyeongchalcheong changsal soechangsal",
                "translation": "Song sắt của cơ quan cảnh sát là song sắt thép",
                "focus": "Phụ âm bật hơi ㅊ (ch) và phụ âm xát ㅅ (s)",
                "difficulty": "Nâng cao"
            }
        ]
    }

    @classmethod
    def get_drills(cls, lang: str = "all") -> list:
        if lang and lang != "all" and lang in cls.DRILL_BANK:
            return cls.DRILL_BANK[lang]
        res = []
        for l_drills in cls.DRILL_BANK.values():
            res.extend(l_drills)
        return res

    @classmethod
    def get_drill_by_id(cls, drill_id: str) -> dict:
        for l_drills in cls.DRILL_BANK.values():
            for d in l_drills:
                if d["id"] == drill_id:
                    return d
        return None

    @classmethod
    def _clean_text(cls, text: str) -> str:
        if not text:
            return ""
        s = re.sub(r'[\.,\?!;:，。？！"“”\'’、/\\(\)\[\]]+', ' ', text)
        return re.sub(r'\s+', ' ', s).strip().lower()

    @classmethod
    def _levenshtein(cls, s1: str, s2: str) -> int:
        if len(s1) < len(s2):
            return cls._levenshtein(s2, s1)
        if len(s2) == 0:
            return len(s1)
        prev = list(range(len(s2) + 1))
        for i, c1 in enumerate(s1):
            curr = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = prev[j + 1] + 1
                deletions = curr[j] + 1
                substitutions = prev[j] + (0 if c1 == c2 else 1)
                curr.append(min(insertions, deletions, substitutions))
            prev = curr
        return prev[-1]

    @classmethod
    def _char_similarity(cls, s1: str, s2: str) -> float:
        if not s1 and not s2:
            return 1.0
        if not s1 or not s2:
            return 0.0
        dist = cls._levenshtein(s1, s2)
        max_len = max(len(s1), len(s2))
        return max(0.0, 1.0 - (dist / max_len))

    @classmethod
    def assess(cls, target_text: str, spoken_text: str, lang: str = "vi", audio_duration_ms: float = None) -> dict:
        """
        Đánh giá câu nói của người học so với câu mục tiêu sư phạm.
        Tính điểm 0 - 100%, phân tích từng từ, phát hiện lỗi âm vị và đưa ra hướng dẫn khẩu hình.
        """
        import html as _html
        safe_target = str(target_text or "")[:400]
        safe_spoken = str(spoken_text or "")[:400]
        lang = (str(lang or "vi").strip().lower()[:2]) or "vi"
        target_clean = cls._clean_text(safe_target)
        spoken_clean = cls._clean_text(safe_spoken)
        ssml_target = _html.escape(safe_target)

        if not spoken_clean or not target_clean:
            return {
                "success": True,
                "score": 0,
                "grade": "NEEDS_PRACTICE",
                "grade_label": "Chưa nhận diện được âm thanh" if not spoken_clean else "Thiếu câu mẫu mục tiêu",
                "target_text": safe_target,
                "spoken_text": safe_spoken,
                "language": lang,
                "word_analysis": [],
                "detected_issues": ["Không có tín hiệu âm thanh hoặc người học chưa phát âm." if not spoken_clean else "Thiếu câu mẫu để chấm điểm."],
                "mouth_guide": "Hãy đảm bảo micro hoạt động và phát âm to, rõ ràng theo câu mẫu.",
                "feedback_text": "Lumi chưa nghe thấy bạn nói. Hãy bấm nút micro và phát âm lại nhé!" if not spoken_clean else "Vui lòng chọn một câu mẫu trước khi luyện phát âm nhé!",
                "demonstration_ssml": f"<speak><prosody rate='-15%'>{ssml_target}</prosody></speak>"
            }

        # Tokenize từ (đối với tiếng Trung/Nhật không có dấu cách, tách theo ký tự)
        if lang in ('zh', 'ja'):
            target_tokens = [c for c in target_clean if not c.isspace()]
            spoken_tokens = [c for c in spoken_clean if not c.isspace()]
        else:
            target_tokens = target_clean.split()
            spoken_tokens = spoken_clean.split()

        word_analysis = []
        matched_count = 0.0
        issues = []
        penalties = 0

        # Đối sánh từng từ hoặc ký tự mục tiêu
        for i, t_tok in enumerate(target_tokens):
            best_sim = 0.0
            best_match = None
            for s_tok in spoken_tokens:
                sim = cls._char_similarity(t_tok, s_tok)
                if sim > best_sim:
                    best_sim = sim
                    best_match = s_tok

            if best_sim >= 0.85:
                status = "MATCH"
                matched_count += 1.0
            elif best_sim >= 0.50:
                status = "SUBSTITUTE"
                matched_count += 0.5
                penalties += 5
                issues.append(f"Từ '{t_tok}' bị phát âm lệch thành '{best_match or '?'}'")
            else:
                status = "MISSING"
                penalties += 10
                issues.append(f"Thiếu hoặc bỏ sót từ '{t_tok}'")

            word_analysis.append({
                "target": t_tok,
                "spoken": best_match if best_sim >= 0.50 else None,
                "status": status,
                "similarity": round(best_sim, 2)
            })

        token_ratio = matched_count / max(len(target_tokens), 1)
        full_char_sim = cls._char_similarity(target_clean, spoken_clean)

        # Phát hiện lỗi âm vị đặc trưng theo từng ngôn ngữ
        lang_guide = ""
        lang_feedback = ""

        if lang == 'vi':
            if ('l' in target_clean and 'n' in spoken_clean) or ('n' in target_clean and 'l' in spoken_clean):
                if any(w in spoken_clean for w in ['lói', 'lếp', 'lớp lếp', 'làng lếp', 'nóng lánh']):
                    issues.append("Nhầm lẫn phụ âm đầu L và N")
                    penalties += 12
                    lang_guide = "Để phát âm 'N', ép chặt đầu lưỡi vào vòm họng trên và đẩy hơi qua khoang mũi. Khi phát âm 'L', đầu lưỡi cong nhẹ chạm chân răng trên."
            if 'r' in target_clean and any(w in spoken_clean for w in ['dõ dàng', 'dành mạch', 'da vào']):
                issues.append("Bẹt âm phụ âm rung R thành D/Gi")
                penalties += 6
                lang_guide = "Phụ âm R cần cong đầu lưỡi và rung nhẹ dòng khí, không bẹt lưỡi thành âm D."
        elif lang == 'en':
            if ('th' in target_clean) and any(w in spoken_clean for w in ['sink', 'free', 'tank', 'tick']):
                issues.append("Lỗi phụ âm răng /θ/ bị thay thế bằng /s/ hoặc /f/")
                penalties += 8
                lang_guide = "Đặt đầu lưỡi nhẹ giữa hai hàng răng, đẩy luồng hơi êm và nhẹ để tạo âm /θ/ chuẩn."
        elif lang == 'zh':
            if ('sh' in target_clean and 's' in spoken_clean) or ('s' in target_clean and 'sh' in spoken_clean):
                issues.append("Nhầm lẫn giữa phụ âm uốn lưỡi sh (卷舌音) và phụ âm đầu lưỡi s (平舌音)")
                penalties += 8
                lang_guide = "Với âm 'sh', đầu lưỡi uốn cong hướng lên ngạc cứng. Với âm 's', đầu lưỡi chạm mặt trong răng cửa dưới."
        elif lang == 'ja':
            if ('っ' in safe_target or 'tt' in target_clean or 'kk' in target_clean) and not any(k in spoken_clean for k in ['tt', 'kk', 'pp', 'っ']):
                issues.append("Bỏ quên âm ngắt 促音 (Sokuon - っ)")
                penalties += 10
                lang_guide = "Âm ngắt 促音 chiếm đúng 1 phách dừng (mora). Cần khựng luồng hơi trong 1 nhịp trước khi phát âm âm tiết tiếp theo."
        elif lang == 'ko':
            if any(p in target_clean for p in ['gongjang', 'gang']) and any(p in spoken_clean for p in ['gonjang', 'gan']):
                issues.append("Bỏ sót phụ âm cuối Patchim /ŋ/ (ㅇ)")
                penalties += 8
                lang_guide = "Khi kết thúc âm tiết bằng 'ㅇ', nâng cuống lưỡi chạm vòm miệng mềm để thoát hơi hoàn toàn qua mũi."

        raw_score = (token_ratio * 55.0) + (full_char_sim * 45.0) - penalties
        score = max(0, min(100, int(round(raw_score))))

        if score >= 90:
            grade = "EXCELLENT"
            grade_label = "Xuất sắc (Native-level)"
            lang_feedback = "Phát âm tuyệt vời! Khẩu hình chuẩn xác và âm điệu rất tự nhiên."
            if not lang_guide:
                lang_guide = "Khẩu hình, cao độ và trường độ âm học hoàn toàn đạt chuẩn quốc tế."
        elif score >= 75:
            grade = "GOOD"
            grade_label = "Tốt (Clear & Fluent)"
            lang_feedback = "Bạn phát âm rất tốt, người bản xứ nghe rất rõ ràng! Chỉ cần chú ý thêm một vài âm tiết nhỏ."
            if not lang_guide:
                lang_guide = "Duy trì trường độ hơi thở đều đặn và chú ý kết thúc âm tiết dứt khoát."
        elif score >= 50:
            grade = "FAIR"
            grade_label = "Khá (Understandable)"
            lang_feedback = "Phát âm ở mức khá, cần chỉnh sửa lại vị trí đặt lưỡi và ngắt nhịp."
            if not lang_guide:
                lang_guide = "Tập trung vào khẩu hình miệng mở rộng và điều tiết luồng hơi chậm rãi."
        else:
            grade = "NEEDS_PRACTICE"
            grade_label = "Cần luyện thêm (Needs Practice)"
            lang_feedback = "Chưa chuẩn xác, đừng nản lòng nhé! Hãy nghe Lumi phát âm mẫu chậm để cảm nhận cách đặt lưỡi."
            if not lang_guide:
                lang_guide = "Luyện tập từng âm đơn lẻ trước khi ghép vào cả cụm từ hoàn chỉnh."

        return {
            "success": True,
            "score": score,
            "grade": grade,
            "grade_label": grade_label,
            "target_text": safe_target,
            "spoken_text": safe_spoken,
            "language": lang,
            "word_analysis": word_analysis,
            "detected_issues": issues if issues else ["Không phát hiện lỗi âm vị lớn."],
            "mouth_guide": lang_guide,
            "feedback_text": lang_feedback,
            "demonstration_ssml": f"<speak><prosody rate='-15%' pitch='+0Hz'>{ssml_target}</prosody></speak>"
        }

    @classmethod
    def quick_evaluate(cls, text: str, lang: str) -> dict:
        """
        Chẩn đoán nhanh âm vị dùng cho ConversationEngine khi người dùng nói chuyện tự do.
        """
        if not isinstance(text, str):
            text = str(text or "")
        lang = str(lang or "vi").strip().lower()[:2]
        lower = text.lower().strip()
        words = lower.split()

        # 1. Phát hiện ngập ngừng / lặp từ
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

        # 2. Tiếng Việt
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
            if "chời mưa" in lower:
                return {
                    "detected": True,
                    "error_type": "Lẫn lộn phụ âm uốn lưỡi TR/CH ('chời' -> 'trời')",
                    "score": "75%",
                    "guide": "Với âm 'TR', đầu lưỡi uốn chạm vòm cứng trên, bật âm dứt khoát.",
                    "robot_feedback": "Từ đúng là 'trời mưa' với phụ âm TR uốn lưỡi nhẹ bạn nhé."
                }
            if "xuy nghĩ" in lower:
                return {
                    "detected": True,
                    "error_type": "Lẫn lộn phụ âm S/X ('xuy nghĩ' -> 'suy nghĩ')",
                    "score": "76%",
                    "guide": "Từ đúng là 'suy nghĩ' với phụ âm uốn lưỡi S nhẹ.",
                    "robot_feedback": "Chú ý chính tả và phát âm từ 'suy nghĩ' với phụ âm 'S'."
                }

        # 3. Tiếng Anh
        elif lang == 'en':
            if "i sink" in lower or "sink you" in lower:
                return {
                    "detected": True,
                    "error_type": "Lỗi âm vị vô thanh /θ/ -> /s/",
                    "score": "76%",
                    "guide": "Đặt đầu lưỡi nhẹ giữa hai hàm răng, đẩy luồng hơi êm để tạo âm /θ/ thay vì /s/.",
                    "robot_feedback": "Pronunciation tip: Place your tongue between your teeth for the /th/ sound!"
                }
            if "tree of them" in lower:
                return {
                    "detected": True,
                    "error_type": "Lỗi âm vị /θr/ -> /tr/ ('three' -> 'tree')",
                    "score": "74%",
                    "guide": "Phát âm /θ/ trước khi trượt lưỡi vào âm /r/ trong số đếm 'three'.",
                    "robot_feedback": "Notice the difference between 'three' (/θriː/) and 'tree' (/triː/)."
                }

        # 4. Tiếng Trung
        elif lang == 'zh':
            if "sisi" in lower or "shishi" in lower:
                return {
                    "detected": True,
                    "error_type": "Nhầm lẫn phụ âm uốn lưỡi sh/s (平翘舌音)",
                    "score": "74%",
                    "guide": "Âm 'si' để lưỡi thẳng chạm chân răng dưới, âm 'shi' cong đầu lưỡi lên ngạc cứng.",
                    "robot_feedback": "请注意平翘舌音的区别：'四' (sì) 是平舌音，'十' (shí) 是翘舌音！"
                }

        # 5. Tiếng Nhật
        elif lang == 'ja':
            if ("kite" in lower and "kitte" in lower) or ("kiite" in lower and "kite" in lower):
                return {
                    "detected": True,
                    "error_type": "Lỗi ngắt âm Sokuon (っ) hoặc trường âm",
                    "score": "75%",
                    "guide": "Âm ngắt (促音) chiếm đúng 1 phách dừng (mora). Cần khựng luồng hơi trong 1 nhịp.",
                    "robot_feedback": "促音（っ）は1拍分の休止をしっかり取って発音しましょう！"
                }

        # 6. Tiếng Hàn
        elif lang == 'ko':
            if "공장장" in text and "곤장장" in text:
                return {
                    "detected": True,
                    "error_type": "Lỗi phụ âm cuối Patchim /ŋ/ (ㅇ) -> /n/ (ㄴ)",
                    "score": "73%",
                    "guide": "Khi phát âm '공', cuống lưỡi áp vào vòm miệng mềm tạo âm mũi /ŋ/.",
                    "robot_feedback": "받침 'ㅇ'은 비음으로 목구멍을 닫고 코로 소리를 내야 합니다!"
                }

        return {
            "detected": False,
            "error_type": "Phát âm chuẩn xác",
            "score": "95%",
            "guide": "Cao độ, khẩu hình và trường độ âm học đạt chuẩn.",
            "robot_feedback": None
        }


class RobotChoreographyEngine:
    """
    Module I: Động cơ Điều phối Kịch bản Cử chỉ & Vũ đạo Thân hình học (Embodied Gesture Choreography).
    Kết hợp góc quay 2 servo (Pan/Tilt), biểu cảm khuôn mặt LED/OLED và âm thanh tương tác.
    Tất cả các frame đều được kiểm tra nghiêm ngặt qua HardwareSafetyGuardrail.
    """
    GUARDRAIL = HardwareSafetyGuardrail()

    GESTURES = {
        "BOW_GREETING": {
            "name": "Chào lễ phép (Greeting Bow)",
            "description": "Robot cúi đầu cung kính 15°, mắt chớp thân thiện chào đón khách đến trạm.",
            "expression": "HAPPY",
            "audio_cue": "chime_welcome",
            "frames": [
                {"pan": 90.0, "tilt": 75.0, "speed_dps": 40.0, "hold_ms": 600, "expression": "HAPPY"},
                {"pan": 90.0, "tilt": 90.0, "speed_dps": 35.0, "hold_ms": 400, "expression": "BLINK"}
            ]
        },
        "THINKING_NOD": {
            "name": "Suy ngẫm tập trung (Deep Thinking)",
            "description": "Robot nghiêng đầu phân tích dữ liệu, mắt chuyển trạng thái tiếp thu kiến thức.",
            "expression": "LISTENING",
            "audio_cue": "blip_thinking",
            "frames": [
                {"pan": 105.0, "tilt": 100.0, "speed_dps": 30.0, "hold_ms": 500, "expression": "LISTENING"},
                {"pan": 95.0, "tilt": 85.0, "speed_dps": 25.0, "hold_ms": 500, "expression": "NEUTRAL"},
                {"pan": 90.0, "tilt": 90.0, "speed_dps": 35.0, "hold_ms": 300, "expression": "HAPPY"}
            ]
        },
        "VICTORY_CELEBRATION": {
            "name": "Tán dương xuất sắc (Victory Celebration)",
            "description": "Vũ điệu mừng thành tích phát âm đạt điểm tuyệt đối với ánh mắt ngôi sao.",
            "expression": "STAR_EYES",
            "audio_cue": "fanfare_victory",
            "frames": [
                {"pan": 65.0, "tilt": 95.0, "speed_dps": 70.0, "hold_ms": 250, "expression": "STAR_EYES"},
                {"pan": 115.0, "tilt": 95.0, "speed_dps": 70.0, "hold_ms": 250, "expression": "PROUD"},
                {"pan": 75.0, "tilt": 88.0, "speed_dps": 60.0, "hold_ms": 250, "expression": "STAR_EYES"},
                {"pan": 90.0, "tilt": 90.0, "speed_dps": 45.0, "hold_ms": 400, "expression": "HAPPY"}
            ]
        },
        "EMPATHIC_LISTENING": {
            "name": "Lắng nghe ân cần (Empathic Listening)",
            "description": "Đầu nghiêng nhẹ ân cần, ánh mắt ấm áp xoa dịu áp lực học tập và mệt mỏi.",
            "expression": "EMPATHETIC",
            "audio_cue": "soft_hum",
            "frames": [
                {"pan": 98.0, "tilt": 85.0, "speed_dps": 25.0, "hold_ms": 700, "expression": "EMPATHETIC"},
                {"pan": 90.0, "tilt": 90.0, "speed_dps": 20.0, "hold_ms": 400, "expression": "HAPPY"}
            ]
        },
        "CONFUSED_TILT": {
            "name": "Nghiêng đầu thắc mắc (Puzzled Tilt)",
            "description": "Nghiêng đầu sang một bên khi gặp câu hỏi chưa rõ hoặc yêu cầu nhắc lại.",
            "expression": "CONFUSED",
            "audio_cue": "curious_ping",
            "frames": [
                {"pan": 110.0, "tilt": 98.0, "speed_dps": 45.0, "hold_ms": 600, "expression": "CONFUSED"},
                {"pan": 90.0, "tilt": 90.0, "speed_dps": 35.0, "hold_ms": 300, "expression": "IDLE"}
            ]
        }
    }

    @classmethod
    def get_available_gestures(cls) -> list:
        res = []
        for k, v in cls.GESTURES.items():
            total_duration = sum(f.get("hold_ms", 400) for f in v["frames"])
            res.append({
                "action": k,
                "name": v["name"],
                "description": v["description"],
                "default_expression": v["expression"],
                "total_duration_ms": total_duration,
                "frame_count": len(v["frames"]),
                "audio_cue": v.get("audio_cue")
            })
        return res

    GESTURE_ALIASES = {
        "cui chao": "BOW_GREETING",
        "chao": "BOW_GREETING",
        "chao hoi": "BOW_GREETING",
        "bow": "BOW_GREETING",
        "greet": "BOW_GREETING",
        "gat dau": "THINKING_NOD",
        "suy nghi": "THINKING_NOD",
        "nod": "THINKING_NOD",
        "think": "THINKING_NOD",
        "an mung": "VICTORY_CELEBRATION",
        "chuc mung": "VICTORY_CELEBRATION",
        "chien thang": "VICTORY_CELEBRATION",
        "celebrate": "VICTORY_CELEBRATION",
        "victory": "VICTORY_CELEBRATION",
        "lang nghe": "EMPATHIC_LISTENING",
        "dong cam": "EMPATHIC_LISTENING",
        "listen": "EMPATHIC_LISTENING",
        "nghieng dau": "CONFUSED_TILT",
        "thac mac": "CONFUSED_TILT",
        "confused": "CONFUSED_TILT",
    }

    @classmethod
    def generate_sequence(cls, action_key: str) -> dict:
        raw_str = str(action_key or "").strip()
        key = raw_str.upper()
        if key not in cls.GESTURES:
            alias_norm = strip_accents(raw_str.lower())
            key = cls.GESTURE_ALIASES.get(alias_norm, key)
        if key not in cls.GESTURES:
            return {
                "success": False,
                "error": f"Không tìm thấy kịch bản cử chỉ '{action_key}'",
                "valid_actions": list(cls.GESTURES.keys())
            }

        gesture = cls.GESTURES[key]
        validated_frames = []
        warnings = []

        for idx, frame in enumerate(gesture["frames"]):
            p = frame.get("pan", 90.0)
            t = frame.get("tilt", 90.0)
            safety_res = cls.GUARDRAIL.apply_hardware_command(p, t)
            if safety_res.get("warnings"):
                warnings.extend(safety_res["warnings"])

            validated_frames.append({
                "frame_index": idx + 1,
                "pan": safety_res["pan"],
                "tilt": safety_res["tilt"],
                "speed_dps": frame.get("speed_dps", 40.0),
                "hold_ms": frame.get("hold_ms", 400),
                "expression": frame.get("expression", "HAPPY")
            })

        total_ms = sum(f["hold_ms"] for f in validated_frames)

        return {
            "success": True,
            "action": key,
            "name": gesture["name"],
            "description": gesture["description"],
            "total_duration_ms": total_ms,
            "frames": validated_frames,
            "audio_cue": gesture.get("audio_cue"),
            "safety_checked": True,
            "warnings": warnings
        }


class LearnerProfileManager:
    """
    Module J: Quản lý Hồ sơ Năng lực & Tiến độ Học tập Ngoại ngữ (Learner Mastery Tracker).
    Theo dõi thống kê số phiên, điểm trung bình 5 thứ tiếng, danh hiệu và bài tập vừa thực hiện.
    Đảm bảo thread-safety với threading.Lock.
    """
    _lock = threading.Lock()
    _total_assessments = 0
    _history = []
    _language_stats = {
        "vi": {"count": 0, "total_score": 0, "avg_score": 0.0},
        "en": {"count": 0, "total_score": 0, "avg_score": 0.0},
        "zh": {"count": 0, "total_score": 0, "avg_score": 0.0},
        "ja": {"count": 0, "total_score": 0, "avg_score": 0.0},
        "ko": {"count": 0, "total_score": 0, "avg_score": 0.0}
    }
    _achievements = [
        {"id": "FIRST_STEP", "name": "Bước đầu tự tin", "desc": "Hoàn thành bài kiểm tra phát âm đầu tiên", "unlocked": False, "icon": "[Tien_Bo]"},
        {"id": "SHARP_TONGUE", "name": "Bậc thầy khẩu hình", "desc": "Đạt điểm phát âm xuất sắc ≥ 95%", "unlocked": False, "icon": "[Chuan_Xac]"},
        {"id": "POLYGLOT_STUDENT", "name": "Nhà ngôn ngữ đa tài", "desc": "Thực hành phát âm trên 3 ngôn ngữ khác nhau", "unlocked": False, "icon": "[Da_Ngon_Ngu]"},
        {"id": "DILIGENT_LEARNER", "name": "Chiến binh kiên trì", "desc": "Hoàn thành 10 lượt luyện tập", "unlocked": False, "icon": "[Kien_Tri]"}
    ]

    @classmethod
    def record_assessment(cls, assessment_data: dict) -> dict:
        if not isinstance(assessment_data, dict):
            assessment_data = {}
        with cls._lock:
            cls._total_assessments += 1
            lang = str(assessment_data.get("language") or "vi").strip().lower()[:2] or "vi"
            raw_sc = assessment_data.get("score", 0)
            if isinstance(raw_sc, bool) or raw_sc is None:
                score = 0
            else:
                try:
                    fv = float(raw_sc)
                    score = max(0, min(100, int(round(fv)))) if math.isfinite(fv) else 0
                except (ValueError, TypeError):
                    score = 0

            if lang in cls._language_stats:
                st = cls._language_stats[lang]
                st["count"] += 1
                st["total_score"] += score
                st["avg_score"] = round(st["total_score"] / st["count"], 1)

            rec = {
                "id": f"rec_{cls._total_assessments}",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "language": lang,
                "target_text": assessment_data.get("target_text", ""),
                "spoken_text": assessment_data.get("spoken_text", ""),
                "score": score,
                "grade": assessment_data.get("grade", "GOOD")
            }
            cls._history.insert(0, rec)
            if len(cls._history) > 30:
                cls._history.pop()

            # Kiểm tra mở khóa thành tựu
            for ach in cls._achievements:
                if not ach["unlocked"]:
                    if ach["id"] == "FIRST_STEP" and cls._total_assessments >= 1:
                        ach["unlocked"] = True
                    elif ach["id"] == "SHARP_TONGUE" and score >= 95:
                        ach["unlocked"] = True
                    elif ach["id"] == "POLYGLOT_STUDENT":
                        active_langs = sum(1 for s in cls._language_stats.values() if s["count"] > 0)
                        if active_langs >= 3:
                            ach["unlocked"] = True
                    elif ach["id"] == "DILIGENT_LEARNER" and cls._total_assessments >= 10:
                        ach["unlocked"] = True

            return rec

    @classmethod
    def get_profile(cls) -> dict:
        with cls._lock:
            total_score = sum(s["total_score"] for s in cls._language_stats.values())
            overall_avg = round(total_score / cls._total_assessments, 1) if cls._total_assessments > 0 else 0.0

            active_langs = sum(1 for s in cls._language_stats.values() if s["count"] > 0)
            mastery_level = "Tập sự (Novice)"
            if cls._total_assessments >= 10 and overall_avg >= 85:
                mastery_level = "Chuyên gia đa ngữ (Polyglot Master)"
            elif cls._total_assessments >= 5:
                mastery_level = "Tiến bộ vượt bậc (Advanced Learner)"
            elif cls._total_assessments >= 1:
                mastery_level = "Đang rèn luyện (Active Practitioner)"

            return {
                "total_assessments": cls._total_assessments,
                "overall_average_score": overall_avg,
                "mastery_level": mastery_level,
                "active_languages_count": active_langs,
                "language_stats": copy.deepcopy(cls._language_stats),
                "achievements": copy.deepcopy(cls._achievements),
                "recent_history": copy.deepcopy(cls._history[:10])
            }

    @classmethod
    def reset_profile(cls):
        with cls._lock:
            cls._total_assessments = 0
            cls._history.clear()
            for k in cls._language_stats:
                cls._language_stats[k] = {"count": 0, "total_score": 0, "avg_score": 0.0}
            for ach in cls._achievements:
                ach["unlocked"] = False

