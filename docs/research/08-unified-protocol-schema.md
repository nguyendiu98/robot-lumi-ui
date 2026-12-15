# TAI LIEU NGHIEP VU 08: GIAO THUC HOI THOAI CHUAN HOA SCHEMA V1.0 (UNIFIED CONVERSATION PROTOCOL)

## 1. Tong quan kien truc
Giao thuc Hoi thoai Chuan hoa v1.0 thiet lap hop dong truyen thong thong nhat giua Web UI, Node AI Brain tren ROS 2 va HTTP API Server du phong. Giao thuc ngan ngua tinh trang lech pha du lieu, bat dong bo trang thai phien va mat dau vet luot hoi thoai.

## 2. Dinh nghia goi tin yeu cau hoi thoai (ConversationRequest v1.0)
Moi luot hoi thoai duoc khoi tao tu Web UI phai tuan thu Schema sau:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "ConversationRequest",
  "type": "object",
  "required": ["protocol_version", "turn_id", "session_id", "text", "language_target", "language_support"],
  "properties": {
    "protocol_version": { "type": "string", "enum": ["1.0"] },
    "turn_id": { "type": "string", "pattern": "^turn_[0-9]+_[a-z0-9]+$" },
    "session_id": { "type": "string" },
    "timestamp": { "type": "number" },
    "text": { "type": "string", "maxLength": 1000 },
    "language_ui": { "type": "string", "enum": ["vi", "en", "zh", "ko", "ja"] },
    "language_target": { "type": "string", "enum": ["vi", "en", "zh", "ko", "ja"] },
    "language_support": { "type": "string", "enum": ["vi", "en", "zh", "ko", "ja"] },
    "audio_sink": { "type": "string", "enum": ["web", "robot"] },
    "mode": { "type": "string", "enum": ["free_talk", "pronunciation_drill", "roleplay", "admission"] },
    "speed": { "type": "number", "minimum": 0.5, "maximum": 2.0 },
    "pitch": { "type": "integer", "minimum": -20, "maximum": 20 }
  }
}
```

## 3. Dinh nghia goi tin ket qua hoi thoai (ConversationResult v1.0)
Phan hoi tra ve tu AI Brain hoac API Server:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "ConversationResult",
  "type": "object",
  "required": ["protocol_version", "turn_id", "session_id", "status", "text", "language_response"],
  "properties": {
    "protocol_version": { "type": "string", "enum": ["1.0"] },
    "turn_id": { "type": "string" },
    "session_id": { "type": "string" },
    "status": { "type": "string", "enum": ["SUCCESS", "FALLBACK", "ERROR"] },
    "text": { "type": "string" },
    "language_detected": { "type": "string" },
    "language_response": { "type": "string" },
    "target_language": { "type": "string" },
    "support_language": { "type": "string" },
    "expression": { "type": "string", "enum": ["IDLE", "LISTENING", "THINKING", "SPEAKING", "PRAISING", "CONFUSED"] },
    "intent_tier": { "type": "string", "enum": ["META_CONTROL", "DISCOURSE_MARKER", "TASK_CONTENT"] },
    "intent": { "type": "string" },
    "meta_action": { "type": "string" },
    "confidence": { "type": "number", "minimum": 0.0, "maximum": 1.0 },
    "suggested_speed": { "type": "number" },
    "suggested_pitch": { "type": "integer" },
    "diagnostic": {
      "type": "object",
      "properties": {
        "detected": { "type": "boolean" },
        "error_type": { "type": "string" },
        "score": { "type": "string" },
        "guide": { "type": "string" },
        "robot_feedback": { "type": ["string", "null"] }
      }
    },
    "timings_ms": {
      "type": "object",
      "properties": {
        "nlu_ms": { "type": "number" },
        "total_ms": { "type": "number" }
      }
    },
    "error": {
      "type": ["object", "null"],
      "properties": {
        "code": { "type": "string" },
        "message": { "type": "string" }
      }
    }
  }
}
```

## 4. He thong ma loi tieu chuan (Standard Error Taxonomy)
Tat ca loi phat sinh trong he thong duoc quy chuan ve 10 ma dinh danh doc quyen:

| Ma Loi | Y Nghia | Nguyen Nhan Phat Sinh | Huong Xu Ly Phu Huc |
|---|---|---|---|
| E_INPUT_EMPTY | Dau vao rong | STT thu am khoang lang hoac nguoi dung bam gui o nhap trong | Yeu cau nguoi dung phat am lai |
| E_AUDIO_PERMISSION | Tu choi quyen micro | Trinh duyet chan API Audio Recording | Thong bao mo quyen qua UI |
| E_STT_UNAVAILABLE | Nhan dang tieng noi loi | Mat mang hoac SpeechRecognition trinh duyet ngat ket noi | Chuyen sang che do nhap van ban |
| E_LANGUAGE_UNSUPPORTED | Ngon ngu khong ho tro | Yeu cau ngon ngu ngoai 5 thu tieng (vi, en, zh, ko, ja) | Mac dinh ve ngon ngu ho tro (vi) |
| E_DIALOGUE_TIMEOUT | Qua han xu ly hoi thoai | AI Node hoac mang tre qua 4.5 giay | Watchdog cat luot, bao he thong ban |
| E_TTS_UNAVAILABLE | Tong hop giong noi loi | Edge-TTS khong phan hoi, DNS loi | Chuyen sang Web Speech API du phong |
| E_ROS_DISCONNECTED | Mat ket noi ROS 2 | rosbridge_websocket (cong 9090) bi dung | Tu dong chuyen huong sang HTTP API |
| E_CONFIG_INVALID | Cau hinh sai luoc do | JSON/YAML sai cu phap hoac thieu truong bat buoc | Tu choi ghi tep, giu nguyen ban .bak |
| E_PAYLOAD_TOO_LARGE | Du lieu vuot 64KB | Nguoi dung gui tep hoac chuoi vuot qua 65536 bytes | Tu choi ngay lap tuc voi HTTP 413 |
| E_HARDWARE_LIMIT_EXCEEDED | Toa do servo vuot muc | Lenh servo vuot [15, 165] hoac [30, 120] | Tu dong ghim (Clamp) ve Soft Limits |
