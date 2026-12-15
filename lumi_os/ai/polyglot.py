#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/polyglot.py
5-Language Independent Polyglot Tutor, Contextual Previous-Turn Explainer &
Dynamic Live-LLM Polyglot Prompt Builder (LUMI OS v10.0).

Supports all 20 directed language pairs across:
  vi (Vietnamese), en (English), zh (Chinese), ko (Korean), ja (Japanese).
Key guarantees:
- Always detects the language the USER is asking in (`explain_lang`) and explains
  in that exact language.
- Keeps taught foreign sentences cleanly quoted in native script so Dual-Voice TTS
  reads the foreign sentence in native pronunciation and the explanation in the
  user's language.
- Remembers `session.last_taught_item` & `session.last_robot_utterance` so follow-up
  questions ("câu vừa rồi là gì vậy?", "what did you just say?", "방금 한 말이 무슨 뜻?")
  always get an exact, natural explanation in the user's language.
"""
import re

from lumi_os.ai.language import detect_language, detect_requested_study_language, strip_accents


class PolyglotIntelligenceEngine:
    """5-language independent teaching, follow-up explanation, and LLM guidance."""

    LANG_LABELS = {
        "vi": {"vi": "tiếng Việt", "en": "tiếng Anh", "zh": "tiếng Trung", "ko": "tiếng Hàn", "ja": "tiếng Nhật"},
        "en": {"vi": "Vietnamese", "en": "English", "zh": "Chinese", "ko": "Korean", "ja": "Japanese"},
        "zh": {"vi": "越南语", "en": "英语", "zh": "中文", "ko": "韩语", "ja": "日语"},
        "ko": {"vi": "베트남어", "en": "영어", "zh": "중국어", "ko": "한국어", "ja": "일본어"},
        "ja": {"vi": "ベトナム語", "en": "英語", "zh": "中国語", "ko": "韓国語", "ja": "日本語"},
    }

    # Direct concept dictionary for "how do you say X in <lang>?" across all 5 languages (#10)
    CONCEPT_EXPRESSIONS = [
        (["toi yeu ban", "anh yeu em", "em yeu anh", "i love you", "사랑해", "愛してる", "我爱你"], {
            "vi": ("Tôi yêu bạn", "Toi yeu ban"),
            "en": ("I love you", "Ai lơv diu"),
            "ko": ("사랑해요", "Sa-rang-hae-yo"),
            "ja": ("愛しています", "A-i-shi-te i-ma-su"),
            "zh": ("我爱你", "Wǒ ài nǐ"),
        }),
        (["chuc ngu ngon", "ngu ngon", "good night", "잘 자요", "おやすみなさい", "晚安"], {
            "vi": ("Chúc bạn ngủ ngon nhé", "Chuc ban ngu ngon nhe"),
            "en": ("Good night, sleep well!", "Gút nai, x-líp queo"),
            "ko": ("잘 자요", "Jal ja-yo"),
            "ja": ("おやすみなさい", "O-ya-su-mi-na-sa-i"),
            "zh": ("晚安，好梦", "Wǎn'ān, hǎo mèng"),
        }),
        (["chao buoi sang", "good morning", "좋은 아침", "おはよう", "早上好"], {
            "vi": ("Chào buổi sáng tốt lành!", "Chao buoi sang tot lanh"),
            "en": ("Good morning!", "Gút mo-ning"),
            "ko": ("좋은 아침이에요", "Jo-eun a-chim-i-e-yo"),
            "ja": ("おはようございます", "O-ha-you go-za-i-ma-su"),
            "zh": ("早上好", "Zǎoshang hǎo"),
        }),
        (["chuc mung sinh nhat", "happy birthday", "생일 축하해요", "お誕生日おめでとう", "生日快乐"], {
            "vi": ("Chúc mừng sinh nhật bạn!", "Chuc mung sinh nhat ban"),
            "en": ("Happy birthday!", "Hép-pi bớt-đây"),
            "ko": ("생일 축하해요", "Saeng-il chuk-ha-hae-yo"),
            "ja": ("お誕生日おめでとうございます", "O-tan-jou-bi o-me-de-tou go-za-i-ma-su"),
            "zh": ("生日快乐", "Shēngrì kuàilè"),
        }),
        (["ngon qua", "rat ngon", "delicious", "맛있어요", "美味しい", "很好吃"], {
            "vi": ("Món này ngon quá!", "Mon nay ngon qua"),
            "en": ("This is delicious!", "Đít-x i-z đi-li-sớt-x"),
            "ko": ("정말 맛있어요", "Jeong-mal ma-sit-seo-yo"),
            "ja": ("とても美味しいです", "To-te-mo o-i-shii de-su"),
            "zh": ("太好吃了", "Tài hǎochī le"),
        }),
        (["co len", "fighting", "good luck", "화이팅", "頑張って", "加油"], {
            "vi": ("Cố lên nhé!", "Co len nhe"),
            "en": ("You got this! Keep it up!", "Diu gót đít-x"),
            "ko": ("화이팅!", "Hwa-i-ting"),
            "ja": ("頑張ってください", "Gan-bat-te ku-da-sa-i"),
            "zh": ("加油！", "Jiāyóu"),
        }),
        (["xin loi", "sorry", "죄송합니다", "すみません", "对不起"], {
            "vi": ("Xin lỗi bạn nhiều nhé", "Xin loi ban nhieu nhe"),
            "en": ("I'm really sorry", "Am ria-li xo-ri"),
            "ko": ("죄송합니다", "Joe-song-ham-ni-da"),
            "ja": ("申し訳ありません", "Mou-shi-wa-ke a-ri-ma-sen"),
            "zh": ("非常抱歉", "Fēicháng bàoqiàn"),
        }),
        (["cam on", "thank you", "감사합니다", "ありがとう", "谢谢"], {
            "vi": ("Cảm ơn bạn rất nhiều", "Cam on ban rat nhieu"),
            "en": ("Thank you so much!", "Thénk diu sâu mắt-ch"),
            "ko": ("정말 감사합니다", "Jeong-mal gam-sa-ham-ni-da"),
            "ja": ("本当にありがとうございます", "Hon-tou ni a-ri-ga-tou go-za-i-ma-su"),
            "zh": ("非常感谢", "Fēicháng gǎnxiè"),
        }),
        (["tam biet", "goodbye", "안녕히 계세요", "さようなら", "再见"], {
            "vi": ("Tạm biệt và hẹn gặp lại!", "Tam biet va hen gap lai"),
            "en": ("Goodbye, see you soon!", "Gút-bai, xi diu xun"),
            "ko": ("안녕히 가세요", "An-nyeong-hi ga-se-yo"),
            "ja": ("また会いましょう", "Ma-ta a-i-ma-shou"),
            "zh": ("再见，回头见", "Zàijiàn, huítóu jiàn"),
        }),
        (["bao nhieu tien", "how much", "얼마예요", "いくらですか", "多少钱"], {
            "vi": ("Cái này bao nhiêu tiền ạ?", "Cai nay bao nhieu tien a"),
            "en": ("How much is this?", "Hao mắt-ch i-z đít-x"),
            "ko": ("이거 얼마예요?", "I-geo eol-ma-ye-yo"),
            "ja": ("これはいくらですか？", "Ko-re wa i-ku-ra de-su ka"),
            "zh": ("这个多少钱？", "Zhège duōshǎo qián"),
        }),
        (["giup toi voi", "help me", "도와주세요", "助けて", "帮帮我"], {
            "vi": ("Làm ơn giúp tôi với!", "Lam on giup toi voi"),
            "en": ("Please help me!", "Pli-z heo-p mi"),
            "ko": ("도와주세요!", "Do-wa-ju-se-yo"),
            "ja": ("助けてください！", "Ta-su-ke-te ku-da-sa-i"),
            "zh": ("请帮帮我！", "Qǐng bāngbang wǒ"),
        }),
        (["chuc mung", "congratulations", "축하해요", "おめでとう", "恭喜"], {
            "vi": ("Chúc mừng bạn nhé!", "Chuc mung ban nhe"),
            "en": ("Congratulations!", "Cơn-grát-chu-lây-sần-z"),
            "ko": ("진심으로 축하해요!", "Jin-si-meu-ro chuk-ha-hae-yo"),
            "ja": ("おめでとうございます！", "O-me-de-tou go-za-i-ma-su"),
            "zh": ("恭喜你！", "Gōngxǐ nǐ"),
        }),
        (["chao buoi sang", "good morning", "좋은 아침", "おはよう", "早上好"], {
            "vi": ("Chào buổi sáng tốt lành!", "Chao buoi sang tot lanh"),
            "en": ("Good morning!", "Gút mo-ning"),
            "ko": ("좋은 아침이에요!", "Jo-eun a-chi-mi-e-yo"),
            "ja": ("おはようございます！", "O-ha-you go-za-i-ma-su"),
            "zh": ("早上好！", "Zǎoshang hǎo"),
        }),
        (["hen gap lai ngay mai", "see you tomorrow", "내일 봐요", "また明日", "明天见"], {
            "vi": ("Hẹn gặp lại ngày mai nhé!", "Hen gap lai ngay mai nhe"),
            "en": ("See you tomorrow!", "Xi diu tu-mo-râu"),
            "ko": ("내일 또 봐요!", "Nae-il tto bwa-yo"),
            "ja": ("また明日会いましょう！", "Ma-ta a-shi-ta a-i-ma-shou"),
            "zh": ("明天见！", "Míngtiān jiàn"),
        }),
        (["nha ve sinh o dau", "where is the restroom", "화장실 어디", "トイレはどこ", "洗手间在哪"], {
            "vi": ("Cho hỏi nhà vệ sinh ở đâu ạ?", "Cho hoi nha ve sinh o dau a"),
            "en": ("Excuse me, where is the restroom?", "Ích-x-kiu-z mi, que i-z đơ rét-x-rum"),
            "ko": ("화장실이 어디예요?", "Hwa-jang-si-ri eo-di-ye-yo"),
            "ja": ("トイレはどこですか？", "To-i-re wa do-ko de-su ka"),
            "zh": ("请问洗手间在哪里？", "Qǐngwèn xǐshǒujiān zài nǎlǐ"),
        }),
    ]

    REGISTER_COMPARISONS = {
        "thank_you": {
            "cues": ("cam on", "thank", "감사", "ありがとう", "谢谢"),
            "ko": {"polite": "감사합니다 (Gam-sa-ham-ni-da)", "casual": "고마워 (Go-ma-wo)", "note_vi": "Dùng '감사합니다' với người lớn/cấp trên/người lạ; dùng '고마워' với bạn thân cùng tuổi hoặc nhỏ hơn."},
            "ja": {"polite": "ありがとうございます (A-ri-ga-tou go-za-i-ma-su)", "casual": "ありがとう (A-ri-ga-tou)", "note_vi": "Thêm 'ございます' để thể hiện sự kính trọng; bỏ đi khi nói với bạn thân hoặc người nhà."},
            "zh": {"polite": "非常感谢您 (Fēicháng gǎnxiè nín)", "casual": "谢谢你 / 谢啦 (Xièxie nǐ / Xiè la)", "note_vi": "Dùng đại từ '您 (nín)' thay cho '你 (nǐ)' khi cần trang trọng."},
            "en": {"polite": "I truly appreciate your assistance.", "casual": "Thanks a bunch!", "note_vi": "'Appreciate' phù hợp email/công việc; 'Thanks a bunch' thân mật hằng ngày."},
            "vi": {"polite": "Em/Tôi xin chân thành cảm ơn ạ.", "casual": "Cảm ơn cậu/bạn nhiều nhé!", "note_vi": "Dùng 'xin chân thành cảm ơn + ạ' với thầy cô/người lớn; thêm 'nhé' với bạn bè."},
        },
        "sorry": {
            "cues": ("xin loi", "sorry", "죄송", "すみません", "对不起"),
            "ko": {"polite": "죄송합니다 (Joe-song-ham-ni-da)", "casual": "미안해 (Mi-an-hae)", "note_vi": "'죄송합니다' là xin lỗi trang trọng nhất; '미안해' chỉ dùng với bạn rất thân hoặc em nhỏ."},
            "ja": {"polite": "申し訳ありません (Mou-shi-wa-ke a-ri-ma-sen)", "casual": "ごめんね (Go-men ne)", "note_vi": "'申し訳ありません' dùng trong công việc/lỗi nghiêm trọng; 'ごめんね' thân mật giữa bạn bè."},
            "zh": {"polite": "非常抱歉 (Fēicháng bàoqiàn)", "casual": "不好意思 / 对不起 (Bù hǎoyìsi)", "note_vi": "'不好意思' nhẹ nhàng cho việc nhỏ; '非常抱歉' trang trọng khi nhận lỗi lớn."},
            "en": {"polite": "I sincerely apologize for the inconvenience.", "casual": "My bad, sorry about that!", "note_vi": "'Sincerely apologize' chuẩn chuyên nghiệp; 'My bad' dùng với bạn bè thân."},
            "vi": {"polite": "Em/Tôi thành thật xin lỗi ạ.", "casual": "Xin lỗi cậu nhé!", "note_vi": "Thêm 'thành thật' và 'ạ' thể hiện sự tôn trọng rõ rệt."},
        },
        "hello": {
            "cues": ("xin chao", "hello", "안녕", "こんにちは", "你好"),
            "ko": {"polite": "안녕하세요 (An-nyeong-ha-se-yo)", "casual": "안녕 (An-nyeong)", "note_vi": "'안녕하세요' dùng lịch sự phổ biến; '안녕' chỉ dùng với bạn cùng tuổi/nhỏ hơn."},
            "ja": {"polite": "はじめまして / こんにちは (Kon-ni-chi-wa)", "casual": "やあ / おっす (Yaa)", "note_vi": "'こんにちは' lịch sự trung tính; 'やあ' thân mật với bạn thân."},
            "zh": {"polite": "您好 (Nín hǎo)", "casual": "嗨 / 你好呀 (Hāi / Nǐ hǎo ya)", "note_vi": "'您好' kính trọng; thêm '呀' tạo cảm giác vui vẻ thân thiện."},
            "en": {"polite": "Good afternoon, it is a pleasure to meet you.", "casual": "Hey there! How's it going?", "note_vi": "Dùng 'Good morning/afternoon' khi gặp đối tác; 'Hey' với bạn bè."},
            "vi": {"polite": "Em/Tôi xin kính chào quý thầy cô/anh chị ạ.", "casual": "Chào cậu, khỏe không?", "note_vi": "Hệ thống đại từ xưng hô tiếng Việt quy định sắc thái trang trọng."},
        },
    }

    PHRASE_BANK = {
        "ko": [
            {
                "id": "ko_1",
                "native": "오늘 하루도 수고했어요",
                "reading": "O-neul ha-ru-do su-go-haess-eo-yo",
                "meanings": {
                    "vi": "Hôm nay bạn đã vất vả rồi (lời động viên rất ấm áp của người Hàn cuối ngày).",
                    "en": "You worked hard today too (a warm Korean phrase to appreciate someone's effort).",
                    "zh": "今天一天也辛苦了（韩国人常用来安慰和鼓励他人的暖心话）。",
                    "ko": "오늘 하루 동안 애썼다는 따뜻한 격려 표현이에요.",
                    "ja": "今日も一日お疲れ様でした（労いの温かい表現です）。",
                },
                "breakdown": {
                    "vi": "오늘 (o-neul) là hôm nay, 하루도 (ha-ru-do) là một ngày nữa, 수고했어요 (su-go-haess-eo-yo) là đã vất vả/nỗ lực rồi.",
                    "en": "오늘 = today, 하루도 = this day too, 수고했어요 = you worked hard.",
                    "zh": "오늘 是今天，하루도 是一天也，수고했어요 是辛苦了。",
                    "ko": "오늘(금일) + 하루도(하루 역시) + 수고했어요(애썼어요).",
                    "ja": "오늘＝今日、하루도＝一日も、수고했어요＝お疲れ様でした。",
                },
            },
            {
                "id": "ko_2",
                "native": "만나서 정말 반가워요",
                "reading": "Man-na-seo jeong-mal ban-ga-wo-yo",
                "meanings": {
                    "vi": "Rất vui được gặp bạn!",
                    "en": "I am really glad to meet you!",
                    "zh": "见到你真的很高兴！",
                    "ko": "처음 만나거나 반가운 사람을 만났을 때 쓰는 인사예요.",
                    "ja": "お会いできて本当に嬉しいです！",
                },
                "breakdown": {
                    "vi": "만나서 là vì được gặp, 정말 là thật sự, 반가워요 là rất vui mừng.",
                    "en": "만나서 = meeting you, 정말 = really, 반가워요 = glad/pleased.",
                    "zh": "만나서 是见面，정말 是真的，반가워요 是高兴。",
                    "ko": "만나서(만나게 되어) + 정말(매우) + 반가워요(기뻐요).",
                    "ja": "만나서＝会えて、정말＝本当に、반가워요＝嬉しいです。",
                },
            },
            {
                "id": "ko_3",
                "native": "오늘 날씨가 정말 좋네요",
                "reading": "O-neul nal-ssi-ga jeong-mal joh-ne-yo",
                "meanings": {
                    "vi": "Thời tiết hôm nay thật sự đẹp quá nhỉ!",
                    "en": "The weather is really nice today!",
                    "zh": "今天天气真好呀！",
                    "ko": "맑고 기분 좋은 날에 자연스럽게 건네는 스몰토크 문장이에요.",
                    "ja": "今日は本当にいい天気ですね！",
                },
                "breakdown": {
                    "vi": "오늘 là hôm nay, 날씨가 là thời tiết, 정말 là thật sự, 좋네요 là đẹp/tốt quá nhỉ.",
                    "en": "오늘 = today, 날씨가 = weather, 정말 = really, 좋네요 = is lovely/nice.",
                    "zh": "오늘 今天，날씨가 天气，정말 真的，좋네요 真好呀。",
                    "ko": "오늘 + 날씨(기후) + 정말 + 좋네요(감탄).",
                    "ja": "오늘＝今日、날씨가＝天気が、정말＝本当に、좋네요＝いいですね。",
                },
            },
            {
                "id": "ko_4",
                "native": "도와주셔서 정말 감사합니다",
                "reading": "Do-wa-ju-syeo-seo jeong-mal gam-sa-ham-ni-da",
                "meanings": {
                    "vi": "Cảm ơn bạn rất nhiều vì đã giúp đỡ tôi.",
                    "en": "Thank you very much for helping me.",
                    "zh": "非常感谢您的帮助。",
                    "ko": "도움을 받았을 때 정중하게 고마움을 전하는 표현이에요.",
                    "ja": "助けてくださって本当にありがとうございます。",
                },
                "breakdown": {
                    "vi": "도와주셔서 là vì đã giúp đỡ, 정말 là thật sự, 감사합니다 là cảm ơn (trang trọng).",
                    "en": "도와주셔서 = for helping, 정말 = truly, 감사합니다 = thank you (formal).",
                    "zh": "도와주셔서 因为帮忙，정말 非常，감사합니다 谢谢。",
                    "ko": "도와주셔서(도움을 주셔서) + 정말 + 감사합니다.",
                    "ja": "도와주셔서＝助けてくれて、정말＝本当に、감사합니다＝ありがとうございます。",
                },
            },
            {
                "id": "ko_5",
                "native": "맛있게 드세요",
                "reading": "Ma-sit-ge deu-se-yo",
                "meanings": {
                    "vi": "Chúc bạn ăn ngon miệng nhé!",
                    "en": "Enjoy your meal!",
                    "zh": "请慢用，祝您用餐愉快！",
                    "ko": "식사 전에 상대방에게 건네는 정중한 인사말이에요.",
                    "ja": "美味しく召し上がってください！",
                },
                "breakdown": {
                    "vi": "맛있게 là một cách ngon miệng, 드세요 là kính ngữ của từ ăn/dùng bữa.",
                    "en": "맛있게 = deliciously, 드세요 = please eat (polite).",
                    "zh": "맛있게 美味地，드세요 请吃（敬语）。",
                    "ko": "맛있게(맛나게) + 드세요(먹으세요의 높임말).",
                    "ja": "맛있게＝美味しく、드세요＝召し上がってください。",
                },
            },
            {
                "id": "ko_6",
                "native": "천천히 말해 주실 수 있나요",
                "reading": "Cheon-cheon-hi mal-hae ju-sil su in-na-yo",
                "meanings": {
                    "vi": "Bạn có thể nói chậm hơn một chút được không?",
                    "en": "Could you please speak a little more slowly?",
                    "zh": "请问您能说慢一点吗？",
                    "ko": "상대방에게 천천히 말해 달라고 정중히 부탁할 때 써요.",
                    "ja": "もう少しゆっくり話していただけますか？",
                },
                "breakdown": {
                    "vi": "천천히 là chậm rãi, 말해 주실 수 있나요 là bạn có thể nói giúp tôi được không.",
                    "en": "천천히 = slowly, 말해 주실 수 있나요 = could you please speak.",
                    "zh": "천천히 慢慢地，말해 주실 수 있나요 可以说一下吗。",
                    "ko": "천천히(느리게) + 말해 주실 수 있나요(부탁 표현).",
                    "ja": "천천히＝ゆっくり、말해 주실 수 있나요＝話していただけますか。",
                },
            },
        ],
        "ja": [
            {
                "id": "ja_1",
                "native": "お疲れ様でした",
                "reading": "O-tsu-ka-re-sa-ma de-shi-ta",
                "meanings": {
                    "vi": "Bạn đã vất vả rồi / Cảm ơn vì sự nỗ lực của bạn hôm nay!",
                    "en": "Good work today / Thank you for your hard work!",
                    "zh": "您辛苦了！",
                    "ko": "수고하셨습니다!",
                    "ja": "仕事や勉強を終えた相手を労う定番の挨拶です。",
                },
                "breakdown": {
                    "vi": "お疲れ様 (Otsukaresama) chỉ sự nỗ lực/mệt mỏi được trân trọng, でした (deshita) là thì quá khứ lịch sự.",
                    "en": "お疲れ様 = appreciation for effort, でした = polite past copula.",
                    "zh": "お疲れ様 表示辛苦了，でした 是礼貌过去式。",
                    "ko": "お疲れ様(수고) + でした(정중한 과거형).",
                    "ja": "お＋疲れ＋様＋でした の丁寧な表現です。",
                },
            },
            {
                "id": "ja_2",
                "native": "はじめまして、よろしくお願いします",
                "reading": "Ha-ji-me-ma-shi-te, yo-ro-shi-ku o-ne-ga-i shi-ma-su",
                "meanings": {
                    "vi": "Rất hân hạnh được làm quen, mong bạn giúp đỡ mình nhé!",
                    "en": "Nice to meet you, I look forward to working with you!",
                    "zh": "初次见面，请多多关照！",
                    "ko": "처음 뵙겠습니다, 잘 부탁드립니다!",
                    "ja": "初対面のときに必ず使う丁寧な自己紹介フレーズです。",
                },
                "breakdown": {
                    "vi": "はじめまして là lần đầu gặp mặt, よろしくお願いします là rất mong nhận được sự chiếu cố/hợp tác.",
                    "en": "はじめまして = nice to meet you (first time), よろしくお願いします = please treat me kindly.",
                    "zh": "はじめまして 初次见面，よろしくお願いします 请多关照。",
                    "ko": "はじめまして(처음 뵙겠습니다) + よろしくお願いします(잘 부탁합니다).",
                    "ja": "初対面の挨拶と今後の良い関係を願う定型句です。",
                },
            },
            {
                "id": "ja_3",
                "native": "もう少しゆっくり話していただけますか",
                "reading": "Mou su-ko-shi yuk-ku-ri ha-na-shi-te i-ta-da-ke-ma-su ka",
                "meanings": {
                    "vi": "Bạn có thể nói chậm hơn một chút được không ạ?",
                    "en": "Could you please speak a little more slowly?",
                    "zh": "您能再说慢一点吗？",
                    "ko": "조금만 더 천천히 말씀해 주시겠어요?",
                    "ja": "相手にゆっくり話してほしいときの丁寧な依頼表現です。",
                },
                "breakdown": {
                    "vi": "もう少し là thêm một chút, ゆっくり là chậm rãi, 話していただけますか là có thể nói giúp tôi được không (rất lịch sự).",
                    "en": "もう少し = a little more, ゆっくり = slowly, 話していただけますか = could you speak.",
                    "zh": "もう少し 再一点，ゆっくり 慢慢地，話していただけますか 可以说吗。",
                    "ko": "もう少し(조금 더) + ゆっくり(천천히) + 話していただけますか.",
                    "ja": "もう少し＋ゆっくり＋話していただけますか（丁寧な依頼）。",
                },
            },
            {
                "id": "ja_4",
                "native": "本当にありがとうございます",
                "reading": "Hon-tou ni a-ri-ga-tou go-za-i-ma-su",
                "meanings": {
                    "vi": "Chân thành cảm ơn bạn rất nhiều!",
                    "en": "Thank you so very much!",
                    "zh": "真的非常感谢！",
                    "ko": "정말 감사합니다!",
                    "ja": "深い感謝を伝える丁寧な表現です。",
                },
                "breakdown": {
                    "vi": "本当に là thật sự, ありがとうございます là cảm ơn trang trọng.",
                    "en": "本当に = truly/really, ありがとうございます = polite thank you.",
                    "zh": "本当に 真的，ありがとうございます 非常感谢。",
                    "ko": "本当に(정말) + ありがとうございます(감사합니다).",
                    "ja": "本当に（心から）＋ありがとうございます。",
                },
            },
        ],
        "zh": [
            {
                "id": "zh_1",
                "native": "今天过得怎么样",
                "reading": "Jīntiān guò de zěnmeyàng",
                "meanings": {
                    "vi": "Hôm nay của bạn trôi qua thế nào?",
                    "en": "How has your day been going?",
                    "zh": "用来自然关心朋友今天状态如何的日常问候。",
                    "ko": "오늘 하루 어떻게 보내셨어요?",
                    "ja": "今日はどんな一日でしたか？",
                },
                "breakdown": {
                    "vi": "今天 (jīntiān) là hôm nay, 过得 (guò de) là trải qua, 怎么样 (zěnmeyàng) là như thế nào.",
                    "en": "今天 = today, 过得 = spent/passed, 怎么样 = how.",
                    "zh": "今天 + 过得（度过）+ 怎么样（如何）。",
                    "ko": "今天(오늘) + 过得(보내다) + 怎么样(어때요).",
                    "ja": "今天＝今日、过得＝過ごす、怎么样＝どうですか。",
                },
            },
            {
                "id": "zh_2",
                "native": "不好意思，请问这个怎么读",
                "reading": "Bù hǎoyìsi, qǐngwèn zhège zěnme dú",
                "meanings": {
                    "vi": "Xin lỗi cho mình hỏi, từ này đọc như thế nào vậy?",
                    "en": "Excuse me, how do you pronounce this?",
                    "zh": "向别人礼貌请教发音时非常实用的句子。",
                    "ko": "실례지만 이거 어떻게 읽나요?",
                    "ja": "すみません、これはどう読みますか？",
                },
                "breakdown": {
                    "vi": "不好意思 là ngại quá/xin lỗi, 请问 là xin hỏi, 这个 là cái này, 怎么读 là đọc thế nào.",
                    "en": "不好意思 = excuse me, 请问 = may I ask, 这个 = this, 怎么读 = how to read.",
                    "zh": "不好意思（打扰一下）+ 请问 + 这个 + 怎么读。",
                    "ko": "不好意思(실례지만) + 请问(여쭤볼게요) + 这个(이것) + 怎么读(어떻게 읽나요).",
                    "ja": "不好意思＝すみません、请问＝お尋ねします、怎么读＝どう読むか。",
                },
            },
            {
                "id": "zh_3",
                "native": "谢谢你的耐心帮忙",
                "reading": "Xièxie nǐ de nàixīn bāngmáng",
                "meanings": {
                    "vi": "Cảm ơn bạn đã kiên nhẫn giúp đỡ mình nhé!",
                    "en": "Thank you for your patient help!",
                    "zh": "感谢他人耐心协助的真诚表达。",
                    "ko": "친절하고 끈기 있게 도와주셔서 고마워요!",
                    "ja": "根気よく手伝ってくれてありがとうございます！",
                },
                "breakdown": {
                    "vi": "谢谢 là cảm ơn, 你的 là của bạn, 耐心 là kiên nhẫn, 帮忙 là giúp đỡ.",
                    "en": "谢谢 = thank, 你的 = your, 耐心 = patient, 帮忙 = help.",
                    "zh": "谢谢 + 你的 + 耐心（细致）+ 帮忙（帮助）。",
                    "ko": "谢谢(감사) + 你的(당신의) + 耐心(인내심) + 帮忙(도움).",
                    "ja": "谢谢＝ありがとう、耐心＝根気強さ、帮忙＝手助け。",
                },
            },
            {
                "id": "zh_4",
                "native": "加油，你一定可以的",
                "reading": "Jiāyóu, nǐ yīdìng kěyǐ de",
                "meanings": {
                    "vi": "Cố lên nhé, bạn nhất định làm được mà!",
                    "en": "Keep it up, you can definitely do it!",
                    "zh": "鼓励朋友充满信心的暖心加油句。",
                    "ko": "힘내요, 분명히 해낼 수 있어요!",
                    "ja": "頑張って、あなたならきっとできますよ！",
                },
                "breakdown": {
                    "vi": "加油 (jiāyóu) là cố lên, 你 là bạn, 一定 là nhất định, 可以的 là có thể làm được.",
                    "en": "加油 = go for it/keep going, 你 = you, 一定 = definitely, 可以的 = can do it.",
                    "zh": "加油（鼓劲）+ 你一定可以的（肯定能行）。",
                    "ko": "加油(파이팅) + 你(너는) + 一定(꼭) + 可以的(할 수 있어).",
                    "ja": "加油＝頑張って、一定＝きっと、可以的＝できる。",
                },
            },
        ],
        "en": [
            {
                "id": "en_1",
                "native": "How has your day been going so far?",
                "reading": "Hao hez yo dây bin gâu-ing sâu pha",
                "meanings": {
                    "vi": "Từ đầu ngày tới giờ của bạn trôi qua thế nào rồi? (tự nhiên hơn hẳn 'How are you?')",
                    "en": "A warm, natural alternative to 'How are you?' in everyday conversation.",
                    "zh": "到目前为止你今天过得怎么样？（比 How are you 更地道自然）",
                    "ko": "오늘 하루 지금까지 어떻게 보내고 있어요? (How are you보다 훨씬 자연스러운 표현이에요)",
                    "ja": "今日はここまでどう過ごしていますか？（How are you より自然な表現です）",
                },
                "breakdown": {
                    "vi": "'How has your day been going' hỏi diễn tiến trong ngày, 'so far' nghĩa là tính tới lúc này.",
                    "en": "'so far' means up to this point in the day.",
                    "zh": "so far 表示到目前为止，整句听起来非常亲切自然。",
                    "ko": "so far는 '지금까지'라는 뜻으로 아주 자연스러운 안부 표현이에요.",
                    "ja": "so far は「これまでのところ」という意味です。",
                },
            },
            {
                "id": "en_2",
                "native": "Could you break that down a bit more simply?",
                "reading": "Cút diu bờ-rếch dát đao ơ bít mo xim-pli",
                "meanings": {
                    "vi": "Bạn có thể phân tích điều đó đơn giản hơn một chút được không?",
                    "en": "A polite, smart way to ask someone to simplify a complex explanation.",
                    "zh": "你能把那个讲得更通俗简单一点吗？",
                    "ko": "조금 더 쉽게 풀어서 설명해 주실 수 있나요?",
                    "ja": "もう少し分かりやすく噛み砕いて説明していただけますか？",
                },
                "breakdown": {
                    "vi": "'break down' là tách nhỏ ra giải thích từng phần, 'a bit more simply' là đơn giản hơn một chút.",
                    "en": "'break down' = divide into smaller, easier parts.",
                    "zh": "break down 指把复杂问题拆解开来解释。",
                    "ko": "break down은 복잡한 내용을 알기 쉽게 나누어 설명한다는 뜻이에요.",
                    "ja": "break down は分かりやすく分解して説明する意味です。",
                },
            },
            {
                "id": "en_3",
                "native": "I really appreciate your help with this!",
                "reading": "Ai ria-li ơ-pri-si-ết yo heo-p quýt đít-x",
                "meanings": {
                    "vi": "Mình thật sự rất trân trọng sự giúp đỡ của bạn trong việc này!",
                    "en": "A warmer, more sincere way to say 'thank you'.",
                    "zh": "我非常感激你在这件事上的帮助！",
                    "ko": "이 일 도와주셔서 진심으로 감사해요!",
                    "ja": "この件で助けていただき本当に感謝しています！",
                },
                "breakdown": {
                    "vi": "'appreciate' nghĩa là trân trọng/cảm kích, nghe tinh tế và chân thành hơn 'thanks' thông thường.",
                    "en": "'appreciate' expresses sincere gratitude and respect.",
                    "zh": "appreciate 表示由衷的感激与珍视。",
                    "ko": "appreciate는 단순한 thanks보다 훨씬 정중하고 진심 어린 감사 표현이에요.",
                    "ja": "appreciate は心から感謝しありがたく思う表現です。",
                },
            },
            {
                "id": "en_4",
                "native": "Let's take it one step at a time.",
                "reading": "Lét-x tếch ít oăn x-tép ớt ơ tham",
                "meanings": {
                    "vi": "Cứ làm từng bước một thôi, đừng vội nhé!",
                    "en": "An encouraging phrase meaning focus on one manageable step first.",
                    "zh": "咱们一步一步慢慢来。",
                    "ko": "서두르지 말고 한 단계씩 차근차근 해 봐요.",
                    "ja": "焦らず一歩ずつ進めていきましょう。",
                },
                "breakdown": {
                    "vi": "'one step at a time' nghĩa là mỗi lúc một bước, rất hay dùng để động viên khi gặp việc khó.",
                    "en": "'one step at a time' = steadily without feeling overwhelmed.",
                    "zh": "one step at a time 意思是循序渐进、一次做好一步。",
                    "ko": "one step at a time은 한 번에 한 걸음씩 차근차근이라는 관용구예요.",
                    "ja": "one step at a time は「一歩ずつ着実に」という定番表現です。",
                },
            },
        ],
        "vi": [
            {
                "id": "vi_1",
                "native": "Hôm nay của bạn thế nào rồi?",
                "reading": "Hom nay cua ban the nao roi",
                "meanings": {
                    "vi": "Câu hỏi thăm gần gũi và tự nhiên trong giao tiếp hằng ngày.",
                    "en": "How is your day going today? (a warm, natural Vietnamese greeting).",
                    "zh": "你今天过得怎么样？（非常自然亲切的越南语问候）",
                    "ko": "오늘 하루 어때요? (일상에서 아주 친근하게 쓰는 베트남어 인사예요)",
                    "ja": "今日はどう過ごしていますか？（親しみやすいベトナム語の挨拶です）",
                },
                "breakdown": {
                    "vi": "Hôm nay = ngày hiện tại, của bạn = của người nghe, thế nào rồi = diễn ra ra sao.",
                    "en": "Hôm nay = today, của bạn = yours, thế nào rồi = how is it going.",
                    "zh": "Hôm nay 今天，của bạn 你的，thế nào rồi 怎么样了。",
                    "ko": "Hôm nay(오늘) + của bạn(당신의) + thế nào rồi(어때요).",
                    "ja": "Hôm nay＝今日、của bạn＝あなたの、thế nào rồi＝どうですか。",
                },
            },
            {
                "id": "vi_2",
                "native": "Cảm ơn bạn rất nhiều nhé!",
                "reading": "Cam on ban rat nhieu nhe",
                "meanings": {
                    "vi": "Lời cảm ơn thân thiện và ấm áp.",
                    "en": "Thank you very much! (adding 'nhé' makes it warm and friendly).",
                    "zh": "非常感谢你呀！（句尾加 nhé 语气更亲切温暖）",
                    "ko": "정말 고마워요! (끝에 nhé를 붙이면 훨씬 다정하고 자연스러워요)",
                    "ja": "本当にありがとうございます！（語尾の nhé で親しみやすくなります）",
                },
                "breakdown": {
                    "vi": "Cảm ơn = biết ơn, rất nhiều = rất lớn, nhé = tiểu từ thân mật.",
                    "en": "Cảm ơn = thank, bạn = you, rất nhiều = very much, nhé = friendly particle.",
                    "zh": "Cảm ơn 谢谢，rất nhiều 非常，nhé 亲切语气词。",
                    "ko": "Cảm ơn(감사) + bạn(당신) + rất nhiều(매우 많이) + nhé(부드러운 어미).",
                    "ja": "Cảm ơn＝ありがとう、rất nhiều＝とても、nhé＝親しい終助詞。",
                },
            },
            {
                "id": "vi_3",
                "native": "Rất vui được làm quen với bạn!",
                "reading": "Rat vui duoc lam quen voi ban",
                "meanings": {
                    "vi": "Câu làm quen lịch sự và cởi mở khi gặp bạn mới.",
                    "en": "Nice to get to know you!",
                    "zh": "很高兴认识你！",
                    "ko": "알게 되어서 정말 반가워요!",
                    "ja": "お知り合いになれて嬉しいです！",
                },
                "breakdown": {
                    "vi": "Rất vui = rất hân hạnh, được làm quen = được kết bạn/làm quen, với bạn = cùng bạn.",
                    "en": "Rất vui = very glad, làm quen = get acquainted, với bạn = with you.",
                    "zh": "Rất vui 很高兴，làm quen 认识/结识，với bạn 和你。",
                    "ko": "Rất vui(매우 기쁘다) + làm quen(친해지다/알게 되다) + với bạn(당신과).",
                    "ja": "Rất vui＝とても嬉しい、làm quen＝知り合う、với bạn＝あなたと。",
                },
            },
        ],
    }

    CULTURAL_PROVERBS = {
        "ko": [
            {"id": "prov_ko_1", "native": "시작이 반이다", "reading": "Si-ja-gi ba-ni-da", "vi": "Vạn sự khởi đầu nan — Bắt đầu được là đã xong một nửa chặng đường rồi!", "en": "Well begun is half done."},
            {"id": "prov_ko_2", "native": "티끌 모아 태산", "reading": "Ti-kkeul mo-a tae-san", "vi": "Tích tiểu thành đại — Góp từng hạt bụi nhỏ thành núi Thái Sơn.", "en": "Many a little makes a mickle."},
            {"id": "prov_ko_3", "native": "고생 끝에 낙이 온다", "reading": "Go-saeng kkeu-te na-gi on-da", "vi": "Hết cơn bĩ cực đến hồi thái lai — Sau vất vả sẽ tới niềm vui ngọt ngào.", "en": "At the end of hardship comes happiness."},
        ],
        "ja": [
            {"id": "prov_ja_1", "native": "七転び八起き", "reading": "Na-na-ko-ro-bi ya-o-ki", "vi": "Bảy lần vấp ngã, tám lần đứng dậy — Tinh thần kiên cường không bỏ cuộc.", "en": "Fall seven times, stand up eight."},
            {"id": "prov_ja_2", "native": "継続は力なり", "reading": "Kei-zo-ku wa chi-ka-ra na-ri", "vi": "Kiên trì tạo nên sức mạnh — Duy trì bền bỉ mỗi ngày sẽ làm nên kỳ tích.", "en": "Persistence is power."},
            {"id": "prov_ja_3", "native": "一期一会", "reading": "I-chi-go i-chi-e", "vi": "Nhất kỳ nhất hội — Trân trọng từng khoảnh khắc gặp gỡ vì nó không lặp lại lần hai.", "en": "Treasure every encounter, for it will never recur."},
        ],
        "zh": [
            {"id": "prov_zh_1", "native": "千里之行，始于足下", "reading": "Qiānlǐ zhī xíng, shǐ yú zúxià", "vi": "Hành trình vạn dặm bắt đầu từ một bước chân đầu tiên (Lão Tử).", "en": "A journey of a thousand miles begins with a single step."},
            {"id": "prov_zh_2", "native": "学无止境", "reading": "Xué wú zhǐjìng", "vi": "Học vấn không có điểm dừng — Càng học càng mở rộng chân trời.", "en": "There is no limit to learning."},
            {"id": "prov_zh_3", "native": "百闻不如一见", "reading": "Bǎi wén bùrú yī jiàn", "vi": "Trăm nghe không bằng một thấy.", "en": "Seeing once is better than hearing a hundred times."},
        ],
        "en": [
            {"id": "prov_en_1", "native": "Every cloud has a silver lining", "reading": "Ép-v-ri c-lao-đ hez ơ xiu-vơ lai-ning", "vi": "Trong cái rủi luôn có cái may — Sau mỗi khó khăn đều ẩn chứa tia hy vọng.", "en": "Every difficult situation has a hopeful side."},
            {"id": "prov_en_2", "native": "Actions speak louder than words", "reading": "Ác-sần-z x-píc lao-đơ đan guốt-z", "vi": "Hành động nói lên nhiều hơn lời nói.", "en": "What you do matters more than what you merely promise."},
            {"id": "prov_en_3", "native": "Practice makes perfect", "reading": "P-rác-tít-x mấyc-x pơ-phếch-t", "vi": "Có công mài sắt có ngày nên kim — Luyện tập bền bỉ tạo nên sự xuất sắc.", "en": "Consistent practice leads to mastery."},
        ],
        "vi": [
            {"id": "prov_vi_1", "native": "Có công mài sắt, có ngày nên kim", "reading": "Co cong mai sat, co ngay nen kim", "vi": "Kiên trì bền bỉ vượt qua thử thách nhất định sẽ đạt thành quả lớn.", "en": "With perseverance, even an iron bar can be ground into a needle."},
            {"id": "prov_vi_2", "native": "Đi một ngày đàng, học một sàng khôn", "reading": "Di mot ngay dang, hoc mot sang khon", "vi": "Mỗi trải nghiệm thực tế đều mang lại bài học quý giá.", "en": "Travel a day's road, gain a basket of wisdom."},
            {"id": "prov_vi_3", "native": "Học thầy không tày học bạn", "reading": "Hoc thay khong tay hoc ban", "vi": "Trao đổi, học hỏi cùng bạn bè giúp mở mang tư duy cực nhanh.", "en": "Learning from peers complements learning from teachers."},
        ],
    }

    _PREV_EXPLAIN_CUES = (
        # Vietnamese
        "cau vua roi la gi", "cau vua roi nghia la gi", "cau vua roi co nghia", "cau do la gi",
        "cau do nghia la gi", "cau nay la gi", "cau nay nghia la gi", "vua roi la gi",
        "vua roi noi gi", "vua roi ban noi gi", "vua nay noi gi", "giai thich cau vua roi",
        "giai thich cau do", "dich cau vua roi", "nghia la gi vay", "cau vua roi no la gi",
        "doc sao vay", "doc nhu the nao", "tach tung tu",
        # English
        "what did you just say", "what does that mean", "what was that sentence", "explain that sentence",
        "explain what you just said", "what is the meaning of that", "break that down",
        # Korean
        "방금 한 말", "무슨 뜻", "방금 뭐라고", "설명해 줘", "뜻이 뭐예요",
        # Japanese
        "さっきの文", "どういう意味", "さっき何て", "意味を教えて",
        # Chinese
        "刚才那句", "什么意思", "解释一下刚才", "刚才说的",
    )

    _TEACH_VERBS = (
        "day toi", "day minh", "day em", "cho toi 1 cau", "cho toi mot cau", "cho minh 1 cau",
        "cho minh mot cau", "hoc 1 cau", "hoc mot cau", "noi 1 cau", "noi mot cau",
        "vi du 1 cau", "vi du mot cau", "goi y 1 cau", "goi y mot cau", "doc 1 cau", "doc mot cau",
        "teach me", "give me a sentence", "give me a phrase", "how do you say", "say a sentence in",
        "알려줘", "가르쳐", "한 문장", "教えて", "フレーズ", "教我", "说一句",
    )

    @classmethod
    def is_previous_turn_explanation_query(cls, user_text: str) -> bool:
        if not user_text or not isinstance(user_text, str):
            return False
        low = user_text.lower().strip()
        low_no = strip_accents(low)
        if any(c in low or c in low_no for c in cls._PREV_EXPLAIN_CUES):
            return True
        if ("vua roi" in low_no or "vua nay" in low_no) and any(
            k in low_no for k in ("la gi", "nghia", "dich", "giai thich", "tieng", "doc")
        ):
            return True
        return False

    @classmethod
    def is_language_teach_request(cls, user_text: str, session=None) -> tuple:
        if not user_text or not isinstance(user_text, str):
            return False, ""
        low = user_text.lower().strip()
        low_no = strip_accents(low)
        study_lang = detect_requested_study_language(user_text)

        if study_lang and any(v in low or v in low_no for v in cls._TEACH_VERBS):
            return True, study_lang
        # Follow-up "câu khác đi" / "another phrase" right after a taught phrase
        last_item = getattr(session, "last_taught_item", None) if session is not None else None
        if last_item and any(k in low_no or k in low for k in (
            "cau khac", "them cau nua", "cau tiep theo", "another phrase", "another sentence",
            "one more", "다른 문장", "もう一つ", "再来一句",
        )):
            return True, study_lang or last_item.get("lang", "en")
        return False, ""

    @classmethod
    def teach_phrase(cls, study_lang: str, explain_lang: str, session=None, user_text: str = "") -> dict:
        s_lang = study_lang if study_lang in cls.PHRASE_BANK else "en"
        e_lang = explain_lang if explain_lang in ("vi", "en", "zh", "ko", "ja") else "vi"
        bank = cls.PHRASE_BANK[s_lang]

        used_ids = list(getattr(session, "taught_phrase_ids", []) or []) if session is not None else []
        candidates = [p for p in bank if p["id"] not in used_ids]
        if not candidates:
            used_ids = []
            candidates = list(bank)

        seed = (getattr(session, "turn_count", 0) if session is not None else 0) + sum(ord(c) for c in (user_text or "")[:20])
        chosen = candidates[seed % len(candidates)]

        if session is not None:
            if not hasattr(session, "taught_phrase_ids") or not isinstance(session.taught_phrase_ids, list):
                session.taught_phrase_ids = []
            session.taught_phrase_ids = (used_ids + [chosen["id"]])[-24:]
            session.last_taught_item = {"lang": s_lang, **chosen}

        lang_name = cls.LANG_LABELS.get(e_lang, cls.LANG_LABELS["vi"]).get(s_lang, s_lang)
        meaning = chosen["meanings"].get(e_lang, chosen["meanings"]["en"])
        reading = chosen["reading"]
        native = chosen["native"]

        if e_lang == "vi":
            templates = [
                f"Thử ngay một câu {lang_name} cực hay nhé: \"{native}\" (đọc là: {reading}). Nghĩa là: {meaning} Bạn muốn mình phân tích từng từ hay đổi sang câu khác không?",
                f"Mình gợi ý câu {lang_name} rất hay dùng ngoài đời này: \"{native}\" (phiên âm: {reading}). Câu này mang nghĩa: {meaning}",
                f"Trong {lang_name}, có một câu nghe rất tự nhiên là: \"{native}\" (đọc gần đúng: {reading}) — nghĩa là: {meaning}",
            ]
            reply = templates[seed % len(templates)]
        elif e_lang == "en":
            templates = [
                f"Here is a very natural {lang_name} phrase: \"{native}\" (pronounced: {reading}). It means: {meaning}",
                f"Try this useful {lang_name} sentence: \"{native}\" ({reading}) — meaning: {meaning}",
            ]
            reply = templates[seed % len(templates)]
        elif e_lang == "ko":
            reply = f"자주 쓰이는 {lang_name} 문장을 하나 알려드릴게요: \"{native}\" (발음: {reading}). 뜻은 '{meaning}'이에요."
        elif e_lang == "ja":
            reply = f"自然な{lang_name}フレーズを一つご紹介しますね：「{native}」（発音: {reading}）。意味は「{meaning}」です。"
        else:
            reply = f"教你一句很地道的{lang_name}：“{native}”（读音：{reading}）。意思是：{meaning}"

        return {
            "text": reply,
            "expression": "PRAISING",
            "intent": "polyglot_teach_phrase",
            "source": "polyglot_tutor_engine",
            "language": e_lang,
            "action": {
                "type": "POLYGLOT_LESSON_CARD",
                "tool": "polyglot_tutor",
                "study_lang": s_lang,
                "explain_lang": e_lang,
                "native_phrase": native,
                "reading": reading,
                "meaning": meaning,
            },
        }

    @classmethod
    def explain_previous_utterance(cls, user_text: str, session, explain_lang: str = "vi") -> dict:
        e_lang = explain_lang if explain_lang in ("vi", "en", "zh", "ko", "ja") else detect_language(user_text)
        last_item = getattr(session, "last_taught_item", None) if session is not None else None
        last_bot = (getattr(session, "last_robot_utterance", "") or "").strip() if session is not None else ""

        if not last_bot and session is not None:
            for t in reversed(getattr(session, "history", None) or []):
                if t.get("role") in ("robot", "assistant") and t.get("text"):
                    last_bot = str(t["text"]).strip()
                    break

        if last_item and (not last_bot or last_item["native"] in last_bot):
            native = last_item["native"]
            reading = last_item["reading"]
            s_lang = last_item["lang"]
            lang_name = cls.LANG_LABELS.get(e_lang, cls.LANG_LABELS["vi"]).get(s_lang, s_lang)
            meaning = last_item["meanings"].get(e_lang, last_item["meanings"]["en"])
            breakdown = last_item["breakdown"].get(e_lang, last_item["breakdown"]["en"])
            if e_lang == "vi":
                reply = (
                    f"Câu {lang_name} vừa rồi là \"{native}\" (đọc là: {reading}). "
                    f"Nghĩa đầy đủ là: {meaning} Chi tiết từng phần: {breakdown}"
                )
            elif e_lang == "en":
                reply = (
                    f"The {lang_name} sentence I just shared was \"{native}\" ({reading}). "
                    f"It means: {meaning} Breakdown: {breakdown}"
                )
            elif e_lang == "ko":
                reply = f"방금 말씀드린 {lang_name} 문장은 \"{native}\" ({reading})이에요. 뜻: {meaning} 풀이: {breakdown}"
            elif e_lang == "ja":
                reply = f"さっきの{lang_name}の文は「{native}」（{reading}）です。意味：{meaning} 解説：{breakdown}"
            else:
                reply = f"刚才那句{lang_name}是“{native}”（{reading}）。意思是：{meaning} 拆解：{breakdown}"

            return {
                "text": reply,
                "expression": "SPEAKING",
                "intent": "polyglot_explain_previous",
                "source": "polyglot_tutor_engine",
                "language": e_lang,
                "action": {
                    "type": "POLYGLOT_EXPLAIN_CARD",
                    "tool": "polyglot_tutor",
                    "explain_lang": e_lang,
                    "native_phrase": native,
                },
            }

        if last_bot:
            # Extract any foreign phrase quoted or in Hangul/Kana/Hanzi inside last_bot
            excerpt = last_bot[:220]
            if e_lang == "vi":
                reply = f"Ở lượt vừa rồi mình vừa nói: \"{excerpt}\". Nếu bạn muốn mình dịch hoặc phân tích kỹ hơn cụm nào trong câu đó, cứ chỉ rõ từ đó nhé!"
            elif e_lang == "en":
                reply = f"In my previous turn I said: \"{excerpt}\". Let me know which specific phrase you'd like me to translate or break down!"
            elif e_lang == "ko":
                reply = f"방금 전 제가 드린 말씀은 \"{excerpt}\"였어요. 이 중에서 더 자세히 풀이해 드릴 부분이 있을까요?"
            elif e_lang == "ja":
                reply = f"先ほどお伝えした内容は「{excerpt}」です。どの表現を詳しく解説しましょうか？"
            else:
                reply = f"刚才我说的是：“{excerpt}”。你想让我详细解释其中的哪一部分呢？"
            return {
                "text": reply,
                "expression": "SPEAKING",
                "intent": "context_explain_previous",
                "source": "polyglot_tutor_engine",
                "language": e_lang,
            }

        no_ctx = {
            "vi": "Chúng ta mới bắt đầu cuộc trò chuyện nên chưa có câu trước đó. Bạn muốn mình dạy một câu tiếng Hàn, Nhật, Trung, Anh hay giải đáp chủ đề nào ngay bây giờ?",
            "en": "We just started chatting so there isn't a previous sentence yet. Would you like to learn a phrase in Korean, Japanese, Chinese, or Vietnamese?",
            "ko": "방금 대화를 시작해서 이전 문장이 아직 없어요. 어떤 언어나 주제를 알려드릴까요?",
            "ja": "まだ会話を始めたばかりで前の文がありません。どの言語や話題をお話ししましょうか？",
            "zh": "我们刚开始聊天，还没有上一句话呢。你想学哪门语言或者聊什么话题？",
        }
        return {
            "text": no_ctx.get(e_lang, no_ctx["vi"]),
            "expression": "HAPPY",
            "intent": "context_no_previous",
            "source": "polyglot_tutor_engine",
            "language": e_lang,
        }

    @classmethod
    def resolve_cross_lingual_followup(cls, user_text: str, session, explain_lang: str = "vi") -> dict:
        """
        Xử lý thông minh 3 tình huống xuyên ngôn ngữ (#08, #09, #10):
        - #08: 'dịch câu vừa rồi sang tiếng Anh/Nhật/Hàn/Trung/Việt'
        - #09: 'đọc lại câu tiếng Hàn vừa rồi chậm hơn' (chỉ đọc cụm ngoại ngữ + giảm tốc độ!)
        - #10: 'tiếng Hàn nói tôi yêu bạn thế nào?' / 'how do you say good night in Japanese?'
        """
        if not user_text or not isinstance(user_text, str):
            return None
        low = user_text.lower().strip()
        low_no = strip_accents(low)
        e_lang = explain_lang if explain_lang in ("vi", "en", "zh", "ko", "ja") else detect_language(user_text)
        target_study = detect_requested_study_language(user_text)
        last_item = getattr(session, "last_taught_item", None) if session is not None else None

        # #09: Slow foreign-only repeat of last taught phrase
        if last_item and any(k in low_no for k in ("cham hon", "cham lai", "doc lai cham", "say that slower", "read slower", "천천히 다시", "ゆっくりもう一度")):
            native = last_item["native"]
            s_lang = last_item["lang"]
            if session is not None:
                session.preferred_speed = 0.80
            return {
                "text": f"\"{native}\"",
                "expression": "SPEAKING",
                "intent": "polyglot_slow_repeat",
                "source": "polyglot_tutor_engine",
                "language": s_lang,
                "suggested_speed": 0.80,
                "action": {
                    "type": "POLYGLOT_SLOW_REPEAT",
                    "tool": "polyglot_tutor",
                    "native_phrase": native,
                    "study_lang": s_lang,
                },
            }

        # #08: Translate previous turn / taught phrase into another requested language
        if target_study and any(k in low_no or k in low for k in (
            "dich cau vua roi", "dich cau do", "noi cau do bang", "chuyen cau do sang",
            "translate that", "translate the last", "say that in",
        )):
            if last_item:
                meaning_in_dst = last_item["meanings"].get(target_study)
                if meaning_in_dst:
                    dst_lbl = cls.LANG_LABELS.get(e_lang, cls.LANG_LABELS["vi"]).get(target_study, target_study)
                    reply = (
                        f"Dịch câu vừa rồi sang {dst_lbl}: \"{meaning_in_dst}\""
                        if e_lang == "vi" else
                        f"In {dst_lbl}, that sentence is: \"{meaning_in_dst}\""
                    )
                    return {
                        "text": reply,
                        "expression": "PRAISING",
                        "intent": "polyglot_translate_previous",
                        "source": "polyglot_tutor_engine",
                        "language": e_lang,
                        "action": {"type": "POLYGLOT_TRANSLATE_PREV", "target_lang": target_study},
                    }

        # #10: Direct "how do you say <concept> in <target_study>?"
        if target_study and any(k in low_no or k in low for k in (
            "noi the nao", "noi sao", "noi la gi", "la gi trong tieng", "tieng han noi",
            "tieng nhat noi", "tieng trung noi", "tieng anh noi", "tieng viet noi",
            "how do you say", "how to say", "어떻게 말해요", "何と言いますか", "怎么说",
        )):
            for keys, trans_map in cls.CONCEPT_EXPRESSIONS:
                if any(k in low or k in low_no for k in keys):
                    native, reading = trans_map.get(target_study, trans_map["en"])
                    dst_lbl = cls.LANG_LABELS.get(e_lang, cls.LANG_LABELS["vi"]).get(target_study, target_study)
                    if session is not None:
                        session.last_taught_item = {
                            "id": f"concept_{target_study}",
                            "lang": target_study,
                            "native": native,
                            "reading": reading,
                            "meanings": {lg: trans_map[lg][0] for lg in trans_map},
                            "breakdown": {lg: f"{native} ({reading}) = {trans_map[lg][0]}" for lg in trans_map},
                        }
                    if e_lang == "vi":
                        reply = f"Trong {dst_lbl}, bạn nói là: \"{native}\" (đọc gần đúng: {reading})."
                    elif e_lang == "en":
                        reply = f"In {dst_lbl}, you say: \"{native}\" (pronounced: {reading})."
                    elif e_lang == "ko":
                        reply = f"{dst_lbl}로는 \"{native}\" (발음: {reading})라고 말해요."
                    elif e_lang == "ja":
                        reply = f"{dst_lbl}では「{native}」（発音: {reading}）と言います。"
                    else:
                        reply = f"用{dst_lbl}可以这样说：“{native}”（读音：{reading}）。"
                    return {
                        "text": reply,
                        "expression": "PRAISING",
                        "intent": "polyglot_concept_expression",
                        "source": "polyglot_tutor_engine",
                        "language": e_lang,
                        "action": {
                            "type": "POLYGLOT_LESSON_CARD",
                            "tool": "polyglot_tutor",
                            "study_lang": target_study,
                            "explain_lang": e_lang,
                            "native_phrase": native,
                            "reading": reading,
                        },
                    }

        # #280: 5-Language Cultural Proverbs & Idioms Explorer ("thành ngữ tiếng Nhật", "tục ngữ tiếng Hàn", "Japanese proverb")
        if any(k in low_no or k in low for k in (
            "thanh ngu", "tuc ngu", "cham ngon", "proverb", "idiom", "속담", "ことわざ", "成语",
        )):
            p_lang = target_study or e_lang
            bank = cls.CULTURAL_PROVERBS.get(p_lang, cls.CULTURAL_PROVERBS["vi"])
            used_ids = getattr(session, "taught_phrase_ids", []) if session is not None else []
            chosen = next((item for item in bank if item["id"] not in used_ids), bank[len(used_ids) % len(bank)])
            if session is not None:
                if not hasattr(session, "taught_phrase_ids"):
                    session.taught_phrase_ids = []
                session.taught_phrase_ids.append(chosen["id"])
                session.last_taught_item = {
                    "id": chosen["id"],
                    "lang": p_lang,
                    "native": chosen["native"],
                    "reading": chosen["reading"],
                    "meanings": {"vi": chosen["vi"], "en": chosen["en"]},
                    "breakdown": {"vi": f"{chosen['native']} ({chosen['reading']}) — {chosen['vi']}", "en": chosen["en"]},
                }
            dst_lbl = cls.LANG_LABELS.get(e_lang, cls.LANG_LABELS["vi"]).get(p_lang, p_lang)
            reply = (
                f"Proverb in {dst_lbl}: \"{chosen['native']}\" (reading: {chosen['reading']}). Meaning: {chosen['en']}"
                if e_lang == "en"
                else f"Thành ngữ / Tục ngữ hay trong {dst_lbl}: \"{chosen['native']}\" (đọc: {chosen['reading']}). Ý nghĩa: {chosen['vi']}"
            )
            return {
                "text": reply,
                "expression": "PRAISING",
                "intent": "polyglot_cultural_proverb",
                "source": "polyglot_tutor_engine",
                "language": e_lang,
                "action": {
                    "type": "POLYGLOT_LESSON_CARD",
                    "tool": "polyglot_proverb",
                    "study_lang": p_lang,
                    "native_phrase": chosen["native"],
                    "reading": chosen["reading"],
                },
            }

        # #139: Polite vs Casual register comparison ("so sánh cách nói cảm ơn trang trọng và thân mật tiếng Hàn")
        if target_study and any(k in low_no or k in low for k in (
            "trang trong va than mat", "lich su va than mat", "polite vs casual",
            "formal and casual", "formal vs informal", "so sanh cach noi",
        )):
            for concept_id, reg_map in cls.REGISTER_COMPARISONS.items():
                if any(c in low or c in low_no for c in reg_map["cues"]):
                    info = reg_map.get(target_study)
                    if info:
                        dst_lbl = cls.LANG_LABELS.get(e_lang, cls.LANG_LABELS["vi"]).get(target_study, target_study)
                        reply = (
                            f"So sánh sắc thái trong {dst_lbl}: Trang trọng/Lịch sự: \"{info['polite']}\" | Thân mật: \"{info['casual']}\". {info['note_vi']}"
                            if e_lang == "vi" else
                            f"Register comparison in {dst_lbl}: Polite/Formal: \"{info['polite']}\" | Casual: \"{info['casual']}\"."
                        )
                        return {
                            "text": reply,
                            "expression": "PRAISING",
                            "intent": "polyglot_register_compare",
                            "source": "polyglot_tutor_engine",
                            "language": e_lang,
                            "action": {"type": "POLYGLOT_REGISTER_CARD", "study_lang": target_study, "concept": concept_id, **info},
                        }

        # #138: Reverse-lookup 5-language dictionary ("감사합니다 nghĩa là gì", "ありがとう là gì", "what does 谢谢 mean")
        if any(k in low_no or k in low for k in ("nghia la gi", "la gi vay", "co nghia la gi", "what does", "mean in")):
            # Search PHRASE_BANK and CONCEPT_EXPRESSIONS for any matching native substring
            for lang_code, items in cls.PHRASE_BANK.items():
                for item in items:
                    nat = item["native"].lower()
                    if len(nat) >= 2 and nat in low:
                        meaning = item["meanings"].get(e_lang, item["meanings"]["vi"])
                        bd = item["breakdown"].get(e_lang, item["breakdown"]["vi"])
                        reply = (
                            f"Cụm \"{item['native']}\" (đọc: {item['reading']}) có nghĩa là: {meaning} Phân tích: {bd}"
                            if e_lang == "vi" else
                            f"\"{item['native']}\" (pronounced: {item['reading']}) means: {meaning} Breakdown: {bd}"
                        )
                        return {
                            "text": reply,
                            "expression": "PRAISING",
                            "intent": "polyglot_reverse_lookup",
                            "source": "polyglot_tutor_engine",
                            "language": e_lang,
                            "action": {"type": "POLYGLOT_EXPLAIN_CARD", "native_phrase": item["native"], "study_lang": lang_code},
                        }
            for _keys, trans_map in cls.CONCEPT_EXPRESSIONS:
                for lg_k, (nat_phrase, reading) in trans_map.items():
                    clean_nat = nat_phrase.strip("?!.！。").lower()
                    if lg_k != e_lang and len(clean_nat) >= 2 and (clean_nat in low or any(k in low for k in _keys if not k.isascii() and len(k) >= 2)):
                        dst_meaning = trans_map.get(e_lang, trans_map["vi"])[0]
                        src_lbl = cls.LANG_LABELS.get(e_lang, cls.LANG_LABELS["vi"]).get(lg_k, lg_k)
                        reply = (
                            f"Trong {src_lbl}, \"{nat_phrase}\" (đọc: {reading}) có nghĩa là: \"{dst_meaning}\" bạn nhé!"
                            if e_lang == "vi" else
                            f"In {src_lbl}, \"{nat_phrase}\" (pronounced: {reading}) means: \"{dst_meaning}\"."
                        )
                        return {
                            "text": reply,
                            "expression": "PRAISING",
                            "intent": "polyglot_reverse_lookup",
                            "source": "polyglot_tutor_engine",
                            "language": e_lang,
                            "action": {"type": "POLYGLOT_EXPLAIN_CARD", "native_phrase": nat_phrase, "study_lang": lg_k},
                        }
        return None

    @classmethod
    def build_live_llm_polyglot_guidance(cls, user_lang: str) -> str:
        """Compact, universal 5-language autonomous intelligence rules for Live LLM system prompt."""
        lang_names = {
            "vi": "Tiếng Việt",
            "en": "English",
            "zh": "中文",
            "ko": "한국어",
            "ja": "日本語",
        }
        u_name = lang_names.get((user_lang or "vi")[:2], "Tiếng Việt")
        return (
            f"Năng lực Đa ngôn ngữ Độc lập (5 ngôn ngữ: Việt, Anh, Trung, Hàn, Nhật) & Tư duy Tổng quát:\n"
            f"- NGÔN NGỮ GIẢI THÍCH BẮT BUỘC: Người dùng vừa hỏi bằng {u_name}. Hãy giải thích, phân tích và giao tiếp hoàn toàn bằng {u_name} (chỉ đổi ngôn ngữ giải thích nếu người dùng yêu cầu rõ ràng).\n"
            f"- KHI DẠY NGOẠI NGỮ BẤT KỲ (vd: người dùng hỏi bằng tiếng Việt 'dạy tôi 1 câu tiếng Hàn' hoặc hỏi bằng tiếng Hàn về tiếng Việt/Anh/Nhật/Trung): "
            f"hãy chủ động sáng tạo một câu thực tế mới mẻ (không lặp đi lặp lại mãi câu 'Xin chào'), đặt câu ngoại ngữ bằng chữ bản xứ trong dấu ngoặc kép (vd: \"오늘 하루도 수고했어요\") để hệ thống Dual-Voice TTS đọc đúng giọng bản xứ, rồi kèm phiên âm dễ đọc, nghĩa chính xác và cách dùng bằng {u_name}.\n"
            f"- KHI NGƯỜI DÙNG HỎI LẠI VỀ CÂU VỪA RỒI ('câu vừa rồi là gì vậy?', 'nghĩa là gì?', 'tách từng từ'): "
            f"hãy dựa trực tiếp vào chính lượt nói liền trước của bạn trong lịch sử hội thoại để giải nghĩa tường tận từng từ và sắc thái bằng {u_name}.\n"
            f"- TRÍ TUỆ ĐỘC LẬP TOÀN DIỆN: Khi người dùng hỏi bất kỳ lĩnh vực nào (lập trình, khoa học, đời sống, nấu ăn, lịch sử, tâm lý, kinh doanh, sáng tác...), hãy suy luận trực tiếp và trả lời sâu sắc, cụ thể, tự nhiên — TUYỆT ĐỐI không đẩy sang mẫu câu lập trình sẵn hay né tránh câu hỏi.\n"
        )
