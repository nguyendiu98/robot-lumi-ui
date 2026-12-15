#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/translator_and_coach.py
Bộ Công cụ Dịch thuật 5 ngôn ngữ ngoại tuyến, Sửa lỗi Ngữ pháp Tiếng Anh thông minh
và Huấn luyện Phương pháp Học tập / Lập kế hoạch Ôn thi N ngày (Sprint 8).

Hoạt động 100% độc lập (không phụ thuộc Cloud LLM), không tạo chữ lặp nhàm chán,
có kiểm tra biên an toàn chống ReDoS / input khổng lồ.
"""
import re
from typing import Dict, List, Optional, Tuple

from lumi_os.ai.language import strip_accents


MAX_COACH_INPUT_LEN = 600


# ==============================================================================
# 1. TỪ ĐIỂN CỤM CÂU ĐA NGÔN NGỮ 5 THỨ TIẾNG (VI / EN / ZH / KO / JA)
# ==============================================================================
PHRASEBOOK_5LANG: List[Dict[str, object]] = [
    # --- Giao tiếp & Lịch sự ---
    {
        "category": "greeting",
        "vi": "Xin chào",
        "en": "Hello",
        "zh": "你好",
        "zh_p": "Nǐ hǎo",
        "ko": "안녕하세요",
        "ko_p": "Annyeonghaseyo",
        "ja": "こんにちは",
        "ja_p": "Konnichiwa",
        "aliases": ["xin chao", "chao ban", "hello", "hi", "你好", "안녕하세요", "こんにちは"],
    },
    {
        "category": "greeting",
        "vi": "Chào buổi sáng",
        "en": "Good morning",
        "zh": "早上好",
        "zh_p": "Zǎoshang hǎo",
        "ko": "좋은 아침이에요",
        "ko_p": "Joeun achim-ieyo",
        "ja": "おはようございます",
        "ja_p": "Ohayou gozaimasu",
        "aliases": ["chao buoi sang", "good morning", "早上好", "좋은 아침", "おはよう"],
    },
    {
        "category": "greeting",
        "vi": "Chúc ngủ ngon",
        "en": "Good night",
        "zh": "晚安",
        "zh_p": "Wǎn'ān",
        "ko": "안녕히 주무세요",
        "ko_p": "Annyeonghi jumuseyo",
        "ja": "おやすみなさい",
        "ja_p": "Oyasuminasai",
        "aliases": ["chuc ngu ngon", "ngu ngon", "good night", "晚安", "안녕히 주무세요", "잘 자요", "おやすみ"],
    },
    {
        "category": "greeting",
        "vi": "Cảm ơn rất nhiều",
        "en": "Thank you very much",
        "zh": "非常感谢",
        "zh_p": "Fēicháng gǎnxiè",
        "ko": "정말 감사합니다",
        "ko_p": "Jeongmal gamsahamnida",
        "ja": "本当にありがとうございます",
        "ja_p": "Hontou ni arigatou gozaimasu",
        "aliases": ["cam on rat nhieu", "cam on nhieu", "thank you very much", "thanks a lot", "非常感谢", "정말 감사합니다", "本当にありがとう"],
    },
    {
        "category": "greeting",
        "vi": "Cảm ơn",
        "en": "Thank you",
        "zh": "谢谢",
        "zh_p": "Xièxie",
        "ko": "감사합니다",
        "ko_p": "Gamsahamnida",
        "ja": "ありがとうございます",
        "ja_p": "Arigatou gozaimasu",
        "aliases": ["cam on", "thank you", "thanks", "谢谢", "감사합니다", "고마워요", "ありがとう"],
    },
    {
        "category": "greeting",
        "vi": "Xin lỗi",
        "en": "I am sorry",
        "zh": "对不起",
        "zh_p": "Duìbuqǐ",
        "ko": "죄송합니다",
        "ko_p": "Joesonghamnida",
        "ja": "すみません",
        "ja_p": "Sumimasen",
        "aliases": ["xin loi", "sorry", "excuse me", "i am sorry", "对不起", "不好意思", "죄송합니다", "미안해요", "すみません", "ごめんなさい"],
    },
    {
        "category": "greeting",
        "vi": "Không có gì",
        "en": "You are welcome",
        "zh": "不客气",
        "zh_p": "Bú kèqi",
        "ko": "천만에요",
        "ko_p": "Cheonmaneyo",
        "ja": "どういたしまして",
        "ja_p": "Dou itashimashite",
        "aliases": ["khong co gi", "you are welcome", "you're welcome", "no problem", "不客气", "천만에요", "どういたしまして"],
    },
    {
        "category": "greeting",
        "vi": "Hẹn gặp lại",
        "en": "See you again",
        "zh": "再见",
        "zh_p": "Zàijiàn",
        "ko": "또 만나요",
        "ko_p": "Tto mannayo",
        "ja": "また会いましょう",
        "ja_p": "Mata aimashou",
        "aliases": ["hen gap lai", "tam biet", "see you again", "see you later", "goodbye", "再见", "回头见", "또 만나요", "안녕히 가세요", "またね", "さようなら"],
    },
    {
        "category": "greeting",
        "vi": "Rất vui được gặp bạn",
        "en": "Nice to meet you",
        "zh": "很高兴认识你",
        "zh_p": "Hěn gāoxìng rènshi nǐ",
        "ko": "만나서 반갑습니다",
        "ko_p": "Mannaseo bangapseumnida",
        "ja": "はじめまして、よろしくお願いします",
        "ja_p": "Hajimemashite, yoroshiku onegaishimasu",
        "aliases": ["rat vui duoc gap ban", "nice to meet you", "pleased to meet you", "很高兴认识你", "만나서 반갑습니다", "はじめまして"],
    },
    {
        "category": "greeting",
        "vi": "Bạn có khỏe không",
        "en": "How are you?",
        "zh": "你好吗？",
        "zh_p": "Nǐ hǎo ma?",
        "ko": "잘 지내세요?",
        "ko_p": "Jal jinaeseyo?",
        "ja": "お元気ですか？",
        "ja_p": "Ogenki desu ka?",
        "aliases": ["ban co khoe khong", "khoe khong", "how are you", "你好吗", "잘 지내세요", "お元気ですか"],
    },
    # --- Học đường & Sinh viên ---
    {
        "category": "campus",
        "vi": "Tôi là sinh viên công nghệ thông tin",
        "en": "I am an information technology student",
        "zh": "我是信息技术专业的学生",
        "zh_p": "Wǒ shì xìnxī jìshù zhuānyè de xuésheng",
        "ko": "저는 정보기술 전공 학생입니다",
        "ko_p": "Jeoneun jeongbogisul jeongong haksaeng-imnida",
        "ja": "私は情報技術専攻の学生です",
        "ja_p": "Watashi wa jouhou gijutsu senkou no gakusei desu",
        "aliases": ["toi la sinh vien cntt", "toi la sinh vien cong nghe thong tin", "i am an it student", "i am a computer science student"],
    },
    {
        "category": "campus",
        "vi": "Tôi là sinh viên",
        "en": "I am a student",
        "zh": "我是学生",
        "zh_p": "Wǒ shì xuésheng",
        "ko": "저는 학생입니다",
        "ko_p": "Jeoneun haksaeng-imnida",
        "ja": "私は学生です",
        "ja_p": "Watashi wa gakusei desu",
        "aliases": ["toi la sinh vien", "minh la sinh vien", "i am a student", "我是学生", "저는 학생입니다", "私は学生です"],
    },
    {
        "category": "campus",
        "vi": "Thư viện ở đâu",
        "en": "Where is the library?",
        "zh": "图书馆在哪里？",
        "zh_p": "Túshūguǎn zài nǎlǐ?",
        "ko": "도서관이 어디에 있나요?",
        "ko_p": "Doseogwan-i eodie innayo?",
        "ja": "図書館はどこですか？",
        "ja_p": "Toshokan wa doko desu ka?",
        "aliases": ["thu vien o dau", "cho hoi thu vien o dau", "where is the library", "图书馆在哪里", "도서관이 어디", "図書館はどこ"],
    },
    {
        "category": "campus",
        "vi": "Phòng đào tạo ở đâu",
        "en": "Where is the Academic Affairs office?",
        "zh": "教务处在哪里？",
        "zh_p": "Jiàowùchù zài nǎlǐ?",
        "ko": "교무처가 어디에 있나요?",
        "ko_p": "Gyomucheo-ga eodie innayo?",
        "ja": "教務課はどこですか？",
        "ja_p": "Kyoumuka wa doko desu ka?",
        "aliases": ["phong dao tao o dau", "where is the academic affairs office", "where is academic affairs", "教务处在哪里", "교무처가 어디", "教務課はどこ"],
    },
    {
        "category": "campus",
        "vi": "Mật khẩu Wi-Fi là gì",
        "en": "What is the Wi-Fi password?",
        "zh": "Wi-Fi 密码是什么？",
        "zh_p": "Wi-Fi mìmǎ shì shénme?",
        "ko": "와이파이 비밀번호가 무엇인가요?",
        "ko_p": "Waipai bimilbeonho-ga mueosingayo?",
        "ja": "Wi-Fiのパスワードは何ですか？",
        "ja_p": "Waifai no pasuwaado wa nan desu ka?",
        "aliases": ["mat khau wifi la gi", "pass wifi la gi", "what is the wifi password", "what is the wi-fi password", "wifi密码是什么", "와이파이 비밀번호", "wifiのパスワード"],
    },
    {
        "category": "campus",
        "vi": "Chúc bạn thi tốt",
        "en": "Good luck on your exam!",
        "zh": "祝你考试顺利！",
        "zh_p": "Zhù nǐ kǎoshì shùnlì!",
        "ko": "시험 잘 보세요!",
        "ko_p": "Siheom jal boseyo!",
        "ja": "試験頑張ってください！",
        "ja_p": "Shiken ganbatte kudasai!",
        "aliases": ["chuc ban thi tot", "thi tot nhe", "good luck on your exam", "good luck", "祝你考试顺利", "시험 잘 보세요", "試験頑張って"],
    },
    {
        "category": "campus",
        "vi": "Bạn có thể nói chậm hơn không",
        "en": "Could you speak more slowly?",
        "zh": "请问能说慢一点吗？",
        "zh_p": "Qǐngwèn néng shuō màn yīdiǎn ma?",
        "ko": "조금 더 천천히 말씀해 주시겠어요?",
        "ko_p": "Jogeum deo cheoncheonhi malsseumhae jusigesseoyo?",
        "ja": "もう少しゆっくり話していただけますか？",
        "ja_p": "Mou sukoshi yukkuri hanashite itadakemasu ka?",
        "aliases": ["ban co the noi cham hon khong", "noi cham hon duoc khong", "could you speak more slowly", "speak more slowly", "能说慢一点吗", "천천히 말씀해", "ゆっくり話して"],
    },
    {
        "category": "campus",
        "vi": "Tôi chưa hiểu lắm",
        "en": "I don't quite understand",
        "zh": "我还不太明白",
        "zh_p": "Wǒ hái bú tài míngbai",
        "ko": "잘 이해가 안 돼요",
        "ko_p": "Jal ihaega an dwaeyo",
        "ja": "よく分かりませんでした",
        "ja_p": "Yoku wakarimasen deshita",
        "aliases": ["toi chua hieu lam", "toi khong hieu", "i don't understand", "i do not understand", "我不太明白", "이해가 안 돼요", "分かりません"],
    },
    # --- Ẩm thực, Quán cà phê & Mua sắm ---
    {
        "category": "dining",
        "vi": "Cái này bao nhiêu tiền",
        "en": "How much is this?",
        "zh": "这个多少钱？",
        "zh_p": "Zhège duōshao qián?",
        "ko": "이거 얼마예요?",
        "ko_p": "Igeo eolmayeyo?",
        "ja": "これはいくらですか？",
        "ja_p": "Kore wa ikura desu ka?",
        "aliases": ["cai nay bao nhieu tien", "bao nhieu tien", "how much is this", "how much does this cost", "这个多少钱", "이거 얼마예요", "これはいくらですか"],
    },
    {
        "category": "dining",
        "vi": "Cho tôi một ly cà phê sữa đá",
        "en": "One iced milk coffee, please",
        "zh": "请给我一杯冰炼乳咖啡",
        "zh_p": "Qǐng gěi wǒ yī bēi bīng liànrǔ kāfēi",
        "ko": "아이스 연유 커피 한 잔 주세요",
        "ko_p": "Aiseu yeonyu keopi han jan juseyo",
        "ja": "アイスミルクコーヒーを一つください",
        "ja_p": "Aisu miruku koohii o hitotsu kudasai",
        "aliases": ["cho toi mot ly ca phe sua da", "cho mot ca phe sua da", "one iced milk coffee please", "iced coffee please"],
    },
    {
        "category": "dining",
        "vi": "Cho tôi tính tiền",
        "en": "Check, please / May I have the bill?",
        "zh": "请买单",
        "zh_p": "Qǐng mǎidān",
        "ko": "계산해 주세요",
        "ko_p": "Gyesanhae juseyo",
        "ja": "お会計をお願いします",
        "ja_p": "Okaikei o onegaishimasu",
        "aliases": ["cho toi tinh tien", "tinh tien", "thanh toan", "check please", "may i have the bill", "买单", "계산해 주세요", "お会計"],
    },
    {
        "category": "dining",
        "vi": "Rất ngon",
        "en": "It is delicious!",
        "zh": "很好吃！",
        "zh_p": "Hěn hǎochī!",
        "ko": "정말 맛있어요!",
        "ko_p": "Jeongmal masisseoyo!",
        "ja": "とても美味しいです！",
        "ja_p": "Totemo oishii desu!",
        "aliases": ["rat ngon", "ngon qua", "it is delicious", "delicious", "很好吃", "맛있어요", "美味しい"],
    },
    {
        "category": "dining",
        "vi": "Cho tôi một cốc nước lọc",
        "en": "May I have a glass of water, please?",
        "zh": "请给我一杯白开水",
        "zh_p": "Qǐng gěi wǒ yī bēi báikāishuǐ",
        "ko": "물 한 잔 주세요",
        "ko_p": "Mul han jan juseyo",
        "ja": "お水をください",
        "ja_p": "Omizu o kudasai",
        "aliases": ["cho toi mot coc nuoc loc", "cho xin coc nuoc", "a glass of water please", "water please", "一杯水", "물 한 잔 주세요", "お水をください"],
    },
    # --- Du lịch, Hỏi đường & Khẩn cấp ---
    {
        "category": "travel",
        "vi": "Nhà vệ sinh ở đâu",
        "en": "Where is the restroom?",
        "zh": "洗手间在哪里？",
        "zh_p": "Xǐshǒujiān zài nǎlǐ?",
        "ko": "화장실이 어디에 있나요?",
        "ko_p": "Hwajangsil-i eodie innayo?",
        "ja": "お手洗いはどこですか？",
        "ja_p": "Otearai wa doko desu ka?",
        "aliases": ["nha ve sinh o dau", "toilet o dau", "where is the restroom", "where is the toilet", "洗手间在哪里", "화장실이 어디", "トイレはどこ", "お手洗いはどこ"],
    },
    {
        "category": "travel",
        "vi": "Bạn có thể giúp tôi được không",
        "en": "Could you help me, please?",
        "zh": "请问可以帮我一下吗？",
        "zh_p": "Qǐngwèn kěyǐ bāng wǒ yīxià ma?",
        "ko": "저 좀 도와주실 수 있나요?",
        "ko_p": "Jeo jom dowajusil su innayo?",
        "ja": "手伝っていただけますか？",
        "ja_p": "Tetsudatte itadakemasu ka?",
        "aliases": ["ban co the giup toi duoc khong", "giup toi voi", "could you help me", "can you help me", "help me", "可以帮我吗", "도와주세요", "手伝って"],
    },
    {
        "category": "travel",
        "vi": "Tôi bị lạc đường",
        "en": "I am lost",
        "zh": "我迷路了",
        "zh_p": "Wǒ mílù le",
        "ko": "길을 잃었어요",
        "ko_p": "Gir-eul ireosseoyo",
        "ja": "道に迷いました",
        "ja_p": "Michi ni mayoimashita",
        "aliases": ["toi bi lac duong", "bi lac", "i am lost", "我迷路了", "길을 잃었어요", "道に迷いました"],
    },
    {
        "category": "travel",
        "vi": "Gọi cấp cứu giúp tôi",
        "en": "Please call an ambulance!",
        "zh": "请帮我叫救护车！",
        "zh_p": "Qǐng bāng wǒ jiào jiùhùchē!",
        "ko": "구급차를 불러 주세요!",
        "ko_p": "Gugeupchareul bulleo juseyo!",
        "ja": "救急車を呼んでください！",
        "ja_p": "Kyuukyuusha o yonde kudasai!",
        "aliases": ["goi cap cuu", "call an ambulance", "call ambulance", "叫救护车", "구급차", "救急車"],
    },
    {
        "category": "travel",
        "vi": "Sân bay ở đâu",
        "en": "Where is the airport?",
        "zh": "机场在哪里？",
        "zh_p": "Jīchǎng zài nǎlǐ?",
        "ko": "공항이 어디에 있나요?",
        "ko_p": "Gonghang-i eodie innayo?",
        "ja": "空港はどこですか？",
        "ja_p": "Kuukou wa doko desu ka?",
        "aliases": ["san bay o dau", "duong ra san bay", "where is the airport", "机场在哪里", "공항이 어디", "空港はどこ"],
    },
    {
        "category": "travel",
        "vi": "Bây giờ là mấy giờ",
        "en": "What time is it now?",
        "zh": "现在几点了？",
        "zh_p": "Xiànzài jǐ diǎn le?",
        "ko": "지금 몇 시예요?",
        "ko_p": "Jigeum myeot siyeyo?",
        "ja": "今何時ですか？",
        "ja_p": "Ima nanji desu ka?",
        "aliases": ["bay gio la may gio", "what time is it", "现在几点", "지금 몇 시", "今何時"],
    },
    # --- Công nghệ, Cảm xúc & Động viên ---
    {
        "category": "tech",
        "vi": "Trí tuệ nhân tạo",
        "en": "Artificial Intelligence (AI)",
        "zh": "人工智能",
        "zh_p": "Réngōng zhìnéng",
        "ko": "인공지능",
        "ko_p": "Ingongjineung",
        "ja": "人工知能",
        "ja_p": "Jinkou chinou",
        "aliases": ["tri tue nhan tao", "artificial intelligence", "人工智能", "인공지능", "人工知能"],
    },
    {
        "category": "tech",
        "vi": "Robot tự hành",
        "en": "Autonomous Robot",
        "zh": "自主移动机器人",
        "zh_p": "Zìzhǔ yídòng jīqìrén",
        "ko": "자율주행 로봇",
        "ko_p": "Jayuljuhaeng robot",
        "ja": "自律移動ロボット",
        "ja_p": "Jiritsu idou robotto",
        "aliases": ["robot tu hanh", "autonomous robot", "自主机器人", "자율주행 로봇", "自律ロボット"],
    },
    {
        "category": "motivation",
        "vi": "Cố lên nhé",
        "en": "Keep it up! / You got this!",
        "zh": "加油！",
        "zh_p": "Jiāyóu!",
        "ko": "화이팅!",
        "ko_p": "Hwaiting!",
        "ja": "頑張って！",
        "ja_p": "Ganbatte!",
        "aliases": ["co len", "co len nhe", "you got this", "keep it up", "fighting", "加油", "화이팅", "頑張って"],
    },
    {
        "category": "motivation",
        "vi": "Chúc mừng sinh nhật",
        "en": "Happy Birthday!",
        "zh": "生日快乐！",
        "zh_p": "Shēngrì kuàilè!",
        "ko": "생일 축하합니다!",
        "ko_p": "Saengil chukhahamnida!",
        "ja": "お誕生日おめでとうございます！",
        "ja_p": "Otanjoubi omedetou gozaimasu!",
        "aliases": ["chuc mung sinh nhat", "happy birthday", "生日快乐", "생일 축하", "お誕生日おめでとう"],
    },
    {
        "category": "motivation",
        "vi": "Tôi thích học ngoại ngữ",
        "en": "I love learning foreign languages",
        "zh": "我喜欢学习外语",
        "zh_p": "Wǒ xǐhuan xuéxí wàiyǔ",
        "ko": "저는 외국어 배우는 것을 좋아해요",
        "ko_p": "Jeoneun oegugeo baeuneun geoseul joahaeyo",
        "ja": "外国語を勉強するのが好きです",
        "ja_p": "Gaikokugo o benkyou suru no ga suki desu",
        "aliases": ["toi thich hoc ngoai ngu", "i love learning languages", "i like learning foreign languages"],
    },
    {
        "category": "motivation",
        "vi": "Tôi yêu Việt Nam",
        "en": "I love Vietnam",
        "zh": "我爱越南",
        "zh_p": "Wǒ ài Yuènán",
        "ko": "저는 베트남을 사랑해요",
        "ko_p": "Jeoneun Beteunam-eul saranghaeyo",
        "ja": "私はベトナムが大好きです",
        "ja_p": "Watashi wa Betonamu ga daisuki desu",
        "aliases": ["toi yeu viet nam", "i love vietnam", "我爱越南", "베트남을 사랑해요", "ベトナムが大好き"],
    },
]

_LANG_LABELS = {
    "vi": "Tiếng Việt",
    "en": "Tiếng Anh",
    "zh": "Tiếng Trung",
    "ko": "Tiếng Hàn",
    "ja": "Tiếng Nhật",
}


# ==============================================================================
# 2. BỘ SỬA LỖI NGỮ PHÁP TIẾNG ANH NGOẠI TUYẾN (20+ QUY TẮC LỖI PHỔ BIẾN)
# ==============================================================================
ENGLISH_GRAMMAR_RULES: List[Tuple[re.Pattern, str, str, str]] = [
    (
        re.compile(r"\bI\s+very\s+(like|love|enjoy|hate|want)\b", re.IGNORECASE),
        r"I really \1",
        "Không dùng 'very' đứng trực tiếp trước động từ thường như like/love/enjoy; hãy dùng 'really' hoặc thêm 'very much' ở cuối câu.",
        "Do not place 'very' directly before action verbs like 'like/love'; use 'really' or put 'very much' at the end.",
    ),
    (
        re.compile(r"\b(I\s+am|I'm|he\s+is|she\s+is|they\s+are|we\s+are|you\s+are)\s+(agree|disagree)\b", re.IGNORECASE),
        lambda m: f"{'I' if m.group(1).lower().startswith('i') else m.group(1).split()[0]} {m.group(2).lower()}",
        "'agree / disagree' là động từ thường, KHÔNG đi kèm động từ to-be (am/is/are). Đúng: 'I agree'.",
        "'agree / disagree' is a main verb, not an adjective, so omit 'am/is/are' (use 'I agree').",
    ),
    (
        re.compile(r"\blisten\s+(music|radio|podcast|me|him|her|them|us|the\s+teacher)\b", re.IGNORECASE),
        r"listen to \1",
        "Động từ 'listen' luôn cần giới từ 'to' trước tân ngữ: 'listen to music / listen to me'.",
        "The verb 'listen' requires the preposition 'to' before an object: 'listen to music'.",
    ),
    (
        re.compile(r"\bdepend(s|ed|ing)?\s+(?:of|in)\b", re.IGNORECASE),
        r"depend\1 on",
        "Cụm chuẩn là 'depend on' (phụ thuộc vào), không dùng 'depend of' hay 'depend in'.",
        "Use 'depend on', not 'depend of' or 'depend in'.",
    ),
    (
        re.compile(r"\bdiscuss(ed|es|ing)?\s+about\b", re.IGNORECASE),
        r"discuss\1",
        "'discuss' là ngoại động từ (đã mang nghĩa 'thảo luận về'), không thêm 'about' ngay sau nó.",
        "'discuss' is transitive and does not take 'about' directly after it.",
    ),
    (
        re.compile(r"\b(go|went|going|goes|come|came)\s+to\s+home\b", re.IGNORECASE),
        r"\1 home",
        "Trước trạng từ 'home' khi đi với go/come KHÔNG dùng giới từ 'to' -> 'go home'.",
        "Omit 'to' before the adverb 'home' after go/come -> 'go home'.",
    ),
    (
        re.compile(r"\bmore\s+(better|worse|faster|easier|bigger|smaller|cheaper|harder)\b", re.IGNORECASE),
        r"much \1",
        "Tránh so sánh hơn kép ('more better'); dùng 'much better' hoặc bỏ 'more'.",
        "Avoid double comparatives ('more better'); use 'much better' or just 'better'.",
    ),
    (
        re.compile(r"\b(informations|advices|equipments|furnitures|homeworks|knowledges)\b", re.IGNORECASE),
        lambda m: m.group(1)[:-1],
        "Danh từ không đếm được trong tiếng Anh (information, advice, equipment, furniture, homework, knowledge) không thêm '-s'.",
        "Uncountable nouns like information, advice, equipment, and homework do not take a plural '-s'.",
    ),
    (
        re.compile(r"\b(he|she|it)\s+don['’]t\b", re.IGNORECASE),
        r"\1 doesn't",
        "Chủ ngữ ngôi thứ ba số ít (he/she/it) phải chia trợ động từ 'doesn't', không dùng 'don't'.",
        "Third-person singular subjects (he/she/it) require 'doesn't', not 'don't'.",
    ),
    (
        re.compile(r"\b(he|she|it)\s+have\b", re.IGNORECASE),
        r"\1 has",
        "Chủ ngữ ngôi thứ ba số ít (he/she/it) ở hiện tại đơn chia là 'has', không dùng 'have'.",
        "Third-person singular subjects (he/she/it) take 'has' in the present simple.",
    ),
    (
        re.compile(r"\bI\s+is\b", re.IGNORECASE),
        "I am",
        "Chủ ngữ 'I' đi với 'am', không dùng 'is'.",
        "The subject 'I' pairs with 'am', not 'is'.",
    ),
    (
        re.compile(r"\b(they|we|you)\s+is\b", re.IGNORECASE),
        r"\1 are",
        "Chủ ngữ số nhiều (they/we/you) đi với 'are', không dùng 'is'.",
        "Plural subjects (they/we/you) require 'are', not 'is'.",
    ),
    (
        re.compile(r"\blook(ing)?\s+forward\s+to\s+(see|hear|meet|work|visit|receive)\b", re.IGNORECASE),
        lambda m: f"look{m.group(1) or ''} forward to " + {
            "see": "seeing", "hear": "hearing", "meet": "meeting",
            "work": "working", "visit": "visiting", "receive": "receiving",
        }.get(m.group(2).lower(), m.group(2) + "ing"),
        "Cấu trúc chuẩn là 'look forward to + V-ing' (vì 'to' ở đây là giới từ).",
        "Use 'look forward to + V-ing' because 'to' is a preposition here.",
    ),
    (
        re.compile(r"\b(can|could|must|should|will|would|may|might)\s+to\s+([a-z]+)\b", re.IGNORECASE),
        r"\1 \2",
        "Sau động từ khuyết thiếu (can/must/should/will...) dùng động từ nguyên mẫu KHÔNG 'to'.",
        "Modal verbs (can/must/should/will) are followed by a bare infinitive without 'to'.",
    ),
    (
        re.compile(r"\bdespite\s+of\b", re.IGNORECASE),
        "despite",
        "Dùng 'despite' (KHÔNG có 'of') hoặc 'in spite of'.",
        "Use either 'despite' (without 'of') or 'in spite of'.",
    ),
    (
        re.compile(r"\bexplain\s+(me|him|her|us|them)\b", re.IGNORECASE),
        r"explain to \1",
        "Cấu trúc chuẩn: 'explain something to someone' hoặc 'explain to me' (cần giới từ 'to').",
        "Use 'explain to me' rather than 'explain me'.",
    ),
    (
        re.compile(r"\bmarry\s+with\b", re.IGNORECASE),
        "marry",
        "Dùng 'marry someone' (hoặc 'be married to someone'), không dùng 'marry with'.",
        "Use 'marry someone' (or 'be married to'), not 'marry with'.",
    ),
    (
        re.compile(r"\breturn\s+back\b", re.IGNORECASE),
        "return",
        "'return' đã mang nghĩa quay trở lại, bỏ từ thừa 'back'.",
        "'return' already means 'go/come back'; remove redundant 'back'.",
    ),
    (
        re.compile(r"\b(every|each)\s+(students|people|days|books|teachers|friends)\b", re.IGNORECASE),
        lambda m: f"{m.group(1)} " + {
            "students": "student", "people": "person", "days": "day",
            "books": "book", "teachers": "teacher", "friends": "friend",
        }.get(m.group(2).lower(), m.group(2)[:-1]),
        "Sau 'every / each' luôn dùng danh từ đếm được số ít (ví dụ: 'every student').",
        "'every' and 'each' are followed by a singular countable noun (e.g. 'every student').",
    ),
    (
        re.compile(r"\ba\s+(apple|orange|umbrella|hour|honest|idea|exam|engineer|algorithm)\b", re.IGNORECASE),
        r"an \1",
        "Trước từ bắt đầu bằng âm nguyên âm (apple, hour, exam, engineer...) phải dùng mạo từ 'an'.",
        "Use 'an' before words starting with a vowel sound (an apple, an hour, an exam).",
    ),
]


# ==============================================================================
# 3. PHƯƠNG PHÁP HỌC TẬP KHOA HỌC & LẬP KẾ HOẠCH ÔN THI N NGÀY
# ==============================================================================
STUDY_METHODS_KB: Dict[str, Dict[str, str]] = {
    "feynman": {
        "title": "Kỹ thuật Feynman (Feynman Technique)",
        "vi": (
            "Kỹ thuật Feynman giúp hiểu sâu bản chất trong 4 bước: "
            "(1) Chọn 1 khái niệm cụ thể và viết tên lên đầu trang; "
            "(2) Giảng giải lại bằng ngôn từ đơn giản nhất như đang dạy học sinh lớp 6; "
            "(3) Phát hiện chỗ mình ngập ngừng hoặc giải thích mơ hồ rồi quay lại tài liệu lấp lỗ hổng; "
            "(4) Tối giản hóa bằng ví dụ đời thường hoặc sơ đồ. Rất hiệu quả cho Giải tích, Vật lý, Thuật toán và ROS 2!"
        ),
        "en": (
            "The Feynman Technique builds deep mastery in 4 steps: "
            "(1) Pick one concept; (2) Explain it simply as if teaching a 12-year-old; "
            "(3) Spot every gap where you hesitate and review the source; "
            "(4) Refine your explanation with concrete analogies."
        ),
    },
    "pomodoro": {
        "title": "Kỹ thuật Pomodoro (25/5)",
        "vi": (
            "Kỹ thuật Pomodoro chia thời gian học thành phiên tập trung sâu: "
            "25 phút học tuyệt đối không chạm điện thoại -> 5 phút nghỉ đứng dậy uống nước/nhìn xa. "
            "Sau 4 chu kỳ Pomodoro (khoảng 2 tiếng), nghỉ dài 15–25 phút để não củng cố trí nhớ. "
            "Bạn có thể nói ngay 'Hẹn giờ 25 phút học bài' để mình đếm ngược giúp bạn!"
        ),
        "en": (
            "The Pomodoro Technique alternates 25 minutes of single-task deep focus with a 5-minute break. "
            "After 4 cycles, take a longer 15–25 minute break to consolidate memory."
        ),
    },
    "spaced_repetition": {
        "title": "Lặp lại Ngắt quãng (Spaced Repetition & Hệ Leitner)",
        "vi": (
            "Lặp lại ngắt quãng đánh bại Đường cong Quên lãng Ebbinghaus bằng cách ôn ngay trước lúc sắp quên: "
            "Hộp 1 (ôn sau 1 ngày) -> Hộp 2 (3 ngày) -> Hộp 3 (7 ngày) -> Hộp 4 (14 ngày) -> Hộp 5 (30 ngày). "
            "Bạn có thể lưu thẻ trực tiếp trên Lumi bằng lệnh 'Tạo thẻ học: thuật ngữ - nghĩa' rồi nói 'Ôn thẻ học' mỗi ngày!"
        ),
        "en": (
            "Spaced Repetition beats the Ebbinghaus forgetting curve by reviewing right before you forget: "
            "Leitner Box 1 (1d) -> Box 2 (3d) -> Box 3 (7d) -> Box 4 (14d) -> Box 5 (30d). "
            "Try Lumi's built-in Leitner flashcards anytime!"
        ),
    },
    "active_recall": {
        "title": "Gợi nhớ Chủ động (Active Recall)",
        "vi": (
            "Gợi nhớ Chủ động hiệu quả gấp 2–3 lần so với đọc lướt hay tô highlight: "
            "Sau khi đọc xong 1 mục, hãy GẤP SÁCH LẠI và tự viết ra 3 ý cốt lõi hoặc tự trả lời câu hỏi không nhìn tài liệu. "
            "Chính nỗ lực lục tìm thông tin trong não giúp đường dẫn thần kinh bền chặt lâu dài."
        ),
        "en": (
            "Active Recall outperforms passive rereading: close your notes after each section and retrieve key ideas from memory, "
            "using self-quizzing or flashcards to strengthen neural pathways."
        ),
    },
    "cornell": {
        "title": "Ghi chép Cornell (Cornell Note-Taking)",
        "vi": (
            "Phương pháp ghi chép Cornell chia trang vở thành 3 vùng: "
            "(1) Cột phải lớn (70%): ghi ý chính bài giảng gọn gàng; "
            "(2) Cột trái (30%): viết từ khóa & câu hỏi tự kiểm tra sau giờ học; "
            "(3) Phần đáy (5–6 dòng): tự tóm tắt toàn trang bằng lời của chính bạn. Khi ôn thi chỉ cần che cột phải để tự hỏi đáp!"
        ),
        "en": (
            "Cornell Notes split a page into 3 zones: main notes (right 70%), cue questions/keywords (left 30%), "
            "and a 3-sentence summary at the bottom for rapid Active Recall review."
        ),
    },
    "eisenhower": {
        "title": "Ma trận Ưu tiên Eisenhower",
        "vi": (
            "Ma trận Eisenhower phân loại công việc theo 4 ô để hết quá tải: "
            "(1) Quan trọng & Khẩn cấp -> Làm ngay (deadline sát nút); "
            "(2) Quan trọng nhưng Chưa khẩn cấp -> Lên lịch làm đều mỗi ngày (ôn thi sớm, dự án cốt lõi); "
            "(3) Khẩn cấp nhưng Ít quan trọng -> Ủy quyền hoặc xử lý nhanh gọn; "
            "(4) Không quan trọng & Không khẩn cấp -> Loại bỏ (lướt mạng vô định)."
        ),
        "en": (
            "The Eisenhower Matrix prioritizes tasks into 4 quadrants: "
            "(1) Urgent & Important -> Do now; (2) Important & Not Urgent -> Schedule; "
            "(3) Urgent & Less Important -> Delegate/batch; (4) Neither -> Drop."
        ),
    },
}


class SmartTranslatorAndCoachEngine:
    """Bộ dịch nhanh 5 ngôn ngữ ngoại tuyến, kiểm tra ngữ pháp tiếng Anh và huấn luyện học tập."""

    @staticmethod
    def _detect_target_lang_from_prompt(text: str) -> Optional[str]:
        low = strip_accents((text or "").lower())
        checks = [
            ("ja", ("tieng nhat", "nhat ban", "japanese", "to japanese", "into japanese", "in japanese", "日语", "일본어", "日本語")),
            ("ko", ("tieng han", "han quoc", "korean", "to korean", "into korean", "in korean", "韩语", "한국어", "韓国語")),
            ("zh", ("tieng trung", "trung quoc", "tieng hoa", "chinese", "mandarin", "to chinese", "into chinese", "中文", "중국어", "中国語")),
            ("en", ("tieng anh", "english", "to english", "into english", "in english", "英语", "영어", "英語")),
            ("vi", ("tieng viet", "vietnamese", "to vietnamese", "into vietnamese", "in vietnamese", "越南语", "베트남어", "ベトナム語")),
        ]
        for code, cues in checks:
            if any(c in low or c in (text or "").lower() for c in cues):
                return code
        return None

    @classmethod
    def lookup_phrase(cls, query_text: str, dest_lang: str = "en") -> Optional[dict]:
        """Tra cứu cụm câu 5 ngôn ngữ trong PHRASEBOOK_5LANG (exact hoặc token-normalized match)."""
        raw = str(query_text or "").strip()[:MAX_COACH_INPUT_LEN]
        if not raw:
            return None
        q_low = raw.lower().strip(" ?!.,\"'‘’“”「」『』")
        q_no = strip_accents(q_low)
        q_no = re.sub(r"[^\w\s]", " ", q_no)
        q_no = re.sub(r"\s+", " ", q_no).strip()
        if not q_no and not q_low:
            return None

        best_entry = None
        best_score = 0
        for entry in PHRASEBOOK_5LANG:
            aliases = entry.get("aliases") or []
            for al in aliases:
                al_low = str(al).lower().strip()
                al_no = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", strip_accents(al_low))).strip()
                if q_low == al_low or (q_no and al_no and q_no == al_no):
                    best_entry = entry
                    best_score = 100
                    break
                if len(al_no) >= 5 and al_no in q_no:
                    score = 60 + min(35, len(al_no))
                    if score > best_score:
                        best_score = score
                        best_entry = entry
                elif len(al_low) >= 2 and any(ord(c) > 127 for c in al_low) and al_low in q_low:
                    score = 70 + min(25, len(al_low) * 4)
                    if score > best_score:
                        best_score = score
                        best_entry = entry
            if best_score == 100:
                break

        if not best_entry:
            return None
        d_lang = (dest_lang or "en")[:2].lower()
        if d_lang not in ("vi", "en", "zh", "ko", "ja"):
            d_lang = "en"
        translated = str(best_entry.get(d_lang) or best_entry.get("en") or "")
        phonetic = str(best_entry.get(f"{d_lang}_p") or "")
        return {
            "entry": best_entry,
            "dest_lang": d_lang,
            "translated": translated,
            "phonetic": phonetic,
            "source_vi": str(best_entry.get("vi") or ""),
            "source_en": str(best_entry.get("en") or ""),
        }

    @classmethod
    def _extract_translate_request(cls, user_text: str) -> Optional[Tuple[str, str]]:
        raw = str(user_text or "").strip()[:MAX_COACH_INPUT_LEN]
        if not raw:
            return None
        low_no = strip_accents(raw.lower())

        has_cue = (
            re.search(r"\b(dich|translate)\b", low_no) is not None
            and any(k in low_no or k in raw.lower() for k in (
                "sang tieng", "ra tieng", "to english", "to korean", "to japanese",
                "to chinese", "to vietnamese", "into english", "into korean",
                "into japanese", "into chinese", "into vietnamese",
                "tieng anh", "tieng nhat", "tieng han", "tieng trung", "tieng viet",
            ))
        )
        if not has_cue:
            return None

        dest_lang = cls._detect_target_lang_from_prompt(raw)
        if not dest_lang:
            return None

        # 1) Prefer quoted content: dịch "cảm ơn rất nhiều" sang tiếng Nhật
        m_q = re.search(r"['\"“‘「『]([^'\"”’」』]{2,180})['\"”’」』]", raw)
        if m_q:
            return m_q.group(1).strip(), dest_lang

        # 2) Pattern: dịch sang tiếng X: <phrase>
        m_colon = re.search(r"[:：]\s*(.+)$", raw)
        if m_colon and len(m_colon.group(1).strip()) >= 2:
            return m_colon.group(1).strip(), dest_lang

        # 3) Pattern: dịch <phrase> sang tiếng X / translate <phrase> to/into <lang>
        m_vi = re.search(
            r"(?:hãy\s+|giúp\s+mình\s+)?dịch\s+(?:câu\s+|từ\s+|cụm\s+)?(.+?)\s+(?:sang|ra)\s+tiếng\s+\S+",
            raw,
            re.IGNORECASE,
        )
        if m_vi and len(m_vi.group(1).strip()) >= 2:
            return m_vi.group(1).strip(), dest_lang

        m_en = re.search(
            r"translate\s+(.+?)\s+(?:to|into)\s+(?:english|vietnamese|korean|japanese|chinese|mandarin)",
            raw,
            re.IGNORECASE,
        )
        if m_en and len(m_en.group(1).strip()) >= 2:
            return m_en.group(1).strip(), dest_lang

        return None

    @classmethod
    def _extract_grammar_request(cls, user_text: str) -> Optional[str]:
        raw = str(user_text or "").strip()[:MAX_COACH_INPUT_LEN]
        if not raw:
            return None
        low_no = strip_accents(raw.lower())
        cues = (
            "sua loi ngu phap", "sua ngu phap", "kiem tra ngu phap", "check ngu phap",
            "check grammar", "fix grammar", "correct grammar", "grammar check",
            "cau nay dung ngu phap khong", "dung ngu phap khong", "correct this sentence",
        )
        if not any(c in low_no for c in cues):
            return None

        m_q = re.search(r"['\"“‘]([^'\"”’]{3,300})['\"”’]", raw)
        if m_q:
            return m_q.group(1).strip()

        m_colon = re.search(r"[:：]\s*(.+)$", raw)
        if m_colon and len(m_colon.group(1).strip()) >= 3:
            return m_colon.group(1).strip()

        # Strip prefix cue if no colon/quotes
        cleaned = re.sub(
            r"^(?:hãy\s+|giúp\s+mình\s+|lumi\s+)?(?:sửa\s+lỗi\s+ngữ\s+pháp|sửa\s+ngữ\s+pháp|kiểm\s+tra\s+ngữ\s+pháp|check\s+grammar|fix\s+grammar|correct\s+grammar|correct\s+this\s+sentence)\s*(?:câu|tiếng\s+anh)?\s*",
            "",
            raw,
            flags=re.IGNORECASE,
        ).strip(" :.-?!")
        return cleaned if len(cleaned) >= 3 else None

    @classmethod
    def check_english_grammar(cls, sentence: str, target_lang: str = "vi") -> dict:
        """Phân tích & sửa lỗi ngữ pháp tiếng Anh ngoại tuyến, giải thích rõ quy tắc."""
        original = str(sentence or "").strip()[:MAX_COACH_INPUT_LEN]
        corrected = original
        findings: List[dict] = []
        t_lang = (target_lang or "vi")[:2].lower()

        # Compound connector rules: although...but / because...so
        if re.search(r"\balthough\b.+\bbut\b", corrected, re.IGNORECASE):
            corrected = re.sub(r",?\s*\bbut\b\s+", ", ", corrected, count=1, flags=re.IGNORECASE)
            findings.append({
                "rule": "although_but",
                "vi": "Không dùng đồng thời 'although' và 'but' trong cùng một câu; chỉ giữ 'although' và dấu phẩy.",
                "en": "Do not use both 'although' and 'but' in the same sentence; drop 'but'.",
            })
        if re.search(r"\bbecause\b.+\bso\b", corrected, re.IGNORECASE):
            corrected = re.sub(r",?\s*\bso\b\s+", ", ", corrected, count=1, flags=re.IGNORECASE)
            findings.append({
                "rule": "because_so",
                "vi": "Không dùng đồng thời 'because' và 'so' trong cùng một câu; chỉ giữ 1 liên từ.",
                "en": "Do not combine 'because' and 'so' in the same sentence; keep only one.",
            })

        for pat, repl, exp_vi, exp_en in ENGLISH_GRAMMAR_RULES:
            if pat.search(corrected):
                corrected = pat.sub(repl, corrected)
                findings.append({"rule": pat.pattern[:32], "vi": exp_vi, "en": exp_en})

        # Normalize stray spaces
        corrected = re.sub(r"\s{2,}", " ", corrected).strip()
        if corrected and corrected[0].islower() and corrected[0].isascii():
            corrected = corrected[0].upper() + corrected[1:]

        if findings:
            notes = "; ".join(f["en"] if t_lang == "en" else f["vi"] for f in findings[:4])
            if t_lang == "en":
                reply = (
                    f"Grammar Check — Found {len(findings)} issue(s):\n"
                    f"Original: \"{original}\"\n"
                    f"Corrected: \"{corrected}\"\n"
                    f"Why: {notes}"
                )
            else:
                reply = (
                    f"Kiểm tra ngữ pháp Tiếng Anh — Phát hiện {len(findings)} lỗi:\n"
                    f"Câu gốc: \"{original}\"\n"
                    f"Câu chuẩn: \"{corrected}\"\n"
                    f"Giải thích: {notes}"
                )
        else:
            if t_lang == "en":
                reply = (
                    f"Your sentence \"{original}\" looks grammatically clean across my core rules! "
                    "Tip: double-check verb tense consistency and punctuation if it is part of a longer paragraph."
                )
            else:
                reply = (
                    f"Câu \"{original}\" đã đúng chuẩn các quy tắc ngữ pháp tiếng Anh cốt lõi! "
                    "Mẹo nhỏ: nếu đặt trong đoạn văn dài, bạn nhớ kiểm tra thêm sự đồng nhất thì động từ và dấu câu nhé."
                )

        return {
            "text": reply,
            "expression": "PRAISING" if not findings else "SPEAKING",
            "intent": "english_grammar_check",
            "source": "translator_coach_engine",
            "action": {
                "type": "GRAMMAR_CHECK_CARD",
                "tool": "english_grammar_checker",
                "source": "translator_coach_engine",
                "original": original,
                "corrected": corrected,
                "error_count": len(findings),
                "findings": findings,
            },
        }

    @classmethod
    def _match_study_coach(cls, user_text: str, target_lang: str = "vi") -> Optional[dict]:
        raw = str(user_text or "").strip()[:MAX_COACH_INPUT_LEN]
        if not raw:
            return None
        low_no = strip_accents(raw.lower())
        t_lang = (target_lang or "vi")[:2].lower()

        # 1) Dynamic N-day Exam Revision Plan
        m_plan = re.search(
            r"(?:lap\s+ke\s+hoach|ke\s+hoach|lo\s+trinh|lich)\s+(?:on\s+thi|hoc\s+tap|on\s+tap)\s+(\d{1,2})\s+ngay(?:\s+(?:mon|cho|ve)?\s*(.+))?$",
            low_no,
        ) or re.search(
            r"(?:study|exam|revision)\s+plan\s+(?:for\s+)?(\d{1,2})\s+days?(?:\s+(?:for|on)?\s*(.+))?$",
            low_no,
        )
        if m_plan:
            days = max(2, min(30, int(m_plan.group(1))))
            subj_raw = (m_plan.group(2) or "").strip(" ?.!,-")
            # Try extracting accented subject from original text
            m_acc = re.search(r"(?:ng[àa]y|days?)\s+(?:m[ôo]n\s+|cho\s+|v[ềe]\s+|for\s+|on\s+)?(.+)$", raw, re.IGNORECASE)
            subject = (m_acc.group(1).strip(" ?.!,-") if m_acc and m_acc.group(1).strip(" ?.!,-") else subj_raw) or ("môn thi của bạn" if t_lang != "en" else "your exam")

            p1 = max(1, round(days * 0.35))
            p2 = max(1, round(days * 0.35))
            p3 = max(1, days - p1 - p2)
            d2_start = p1 + 1
            d2_end = min(days, p1 + p2)
            d3_start = min(days, d2_end + 1)

            if t_lang == "en":
                reply = (
                    f"{days}-Day Exam Study Plan for {subject}:\n"
                    f"- Days 1–{p1}: Map core syllabus concepts (Feynman + Cornell Notes), 2–3 Pomodoro blocks/day.\n"
                    f"- Days {d2_start}–{d2_end}: Deep problem solving & past exam papers; log every mistake into Leitner flashcards.\n"
                    f"- Days {d3_start}–{days}: Timed mock exam, review error log via Active Recall, and sleep 7.5h before test day!"
                )
            else:
                reply = (
                    f"Lộ trình ôn thi {days} ngày cho {subject}:\n"
                    f"- Ngày 1–{p1}: Hệ thống hóa kiến thức nền bằng sơ đồ tư duy + Kỹ thuật Feynman (2–3 phiên Pomodoro 25/5 mỗi ngày).\n"
                    f"- Ngày {d2_start}–{d2_end}: Luyện đề các năm trước & giải bài tập trọng tâm; ghi lại toàn bộ câu sai vào thẻ nhớ Leitner.\n"
                    f"- Ngày {d3_start}–{days}: Thi thử bấm giờ thật, tổng rà soát sổ lỗi sai bằng Gợi nhớ chủ động và ngủ đủ 7.5 tiếng trước ngày thi!"
                )
            return {
                "text": reply,
                "expression": "PRAISING",
                "intent": "study_plan_generated",
                "source": "translator_coach_engine",
                "action": {
                    "type": "STUDY_COACH_CARD",
                    "tool": "exam_planner",
                    "source": "translator_coach_engine",
                    "days": days,
                    "subject": subject,
                },
            }

        # 2) Scientific Study Methods Knowledge Base
        method_triggers = [
            ("feynman", ("feynman", "ky thuat feynman", "phuong phap feynman")),
            ("pomodoro", ("pomodoro", "ky thuat pomodoro", "phuong phap pomodoro")),
            ("spaced_repetition", ("spaced repetition", "lap lai ngat quang", "duong cong quen lang", "ebbinghaus", "he leitner")),
            ("active_recall", ("active recall", "goi nho chu dong", "nho chu dong")),
            ("cornell", ("cornell", "ghi chep cornell", "phuong phap cornell")),
            ("eisenhower", ("eisenhower", "ma tran eisenhower", "ma tran uu tien")),
        ]
        # Only intercept informational/study questions, not reminder commands like "hẹn giờ pomodoro 25 phút"
        if any(k in low_no for k in ("hen gio", "dem nguoc", "nhac toi", "set timer")):
            return None
        for key, cues in method_triggers:
            if any(c in low_no for c in cues):
                info = STUDY_METHODS_KB[key]
                body = info["en"] if t_lang == "en" else info["vi"]
                return {
                    "text": body,
                    "expression": "PRAISING",
                    "intent": f"study_method_{key}",
                    "source": "translator_coach_engine",
                    "action": {
                        "type": "STUDY_COACH_CARD",
                        "tool": "study_methodology",
                        "source": "translator_coach_engine",
                        "method": key,
                        "title": info["title"],
                    },
                }
        return None

    @classmethod
    def can_handle(cls, user_text: str) -> bool:
        if not user_text:
            return False
        if cls._extract_grammar_request(user_text):
            return True
        if cls._match_study_coach(user_text) is not None:
            return True
        tr = cls._extract_translate_request(user_text)
        if tr is not None:
            phrase, dest_lang = tr
            if cls.lookup_phrase(phrase, dest_lang) is not None:
                return True
        return False

    @classmethod
    def resolve(cls, user_text: str, target_lang: str = "vi") -> Optional[dict]:
        # 1) English Grammar Checker
        gram_sentence = cls._extract_grammar_request(user_text)
        if gram_sentence:
            return cls.check_english_grammar(gram_sentence, target_lang=target_lang)

        # 2) Study Method & Exam Planner Coach
        study_res = cls._match_study_coach(user_text, target_lang=target_lang)
        if study_res is not None:
            return study_res

        # 3) Offline 5-Language Phrasebook Translator
        tr = cls._extract_translate_request(user_text)
        if tr is not None:
            phrase, dest_lang = tr
            hit = cls.lookup_phrase(phrase, dest_lang)
            if hit is not None:
                t_lang = (target_lang or "vi")[:2].lower()
                lang_name = _LANG_LABELS.get(dest_lang, dest_lang.upper())
                phon = f" (Phát âm: {hit['phonetic']})" if hit["phonetic"] else ""
                if t_lang == "en":
                    reply = (
                        f"Translation to {dest_lang.upper()}: \"{hit['translated']}\"{phon}. "
                        f"(Vietnamese: {hit['source_vi']} | English: {hit['source_en']})"
                    )
                else:
                    reply = (
                        f"Dịch sang {lang_name}: \"{hit['translated']}\"{phon}. "
                        f"(Tiếng Việt: {hit['source_vi']} | Tiếng Anh: {hit['source_en']})"
                    )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": f"offline_translate_{dest_lang}",
                    "source": "translator_coach_engine",
                    "action": {
                        "type": "TRANSLATE_CARD",
                        "tool": "offline_5lang_phrasebook",
                        "source": "translator_coach_engine",
                        "source_text": phrase,
                        "dest_lang": dest_lang,
                        "translated": hit["translated"],
                        "phonetic": hit["phonetic"],
                    },
                }

        return None
