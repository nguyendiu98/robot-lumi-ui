# TAI LIEU NGHIEP VU 11: HE THONG QUAN SAT, TRUY VET OPEN-TELEMETRY VA DO LUONG (OBSERVABILITY & TELEMETRY)

## 1. Kien truc cay truy vet (Distributed Span Tree)
He thong quan sat duoc xay dung theo tieu chuan OpenTelemetry (OTel Semantic Conventions), gan ma trace_id doc nhat cho tung luot hoi thoai de truy vet tu dau den cuoi luong xu ly:

```
[Trace: trace_1792290000_abc123]
  |
  +-- [Span: Web_Input_Capture] (Browser Web Speech / Form Input)
  |     |-- attributes: client.tab_id, input.method ("mic" | "text")
  |     |-- duration: 120ms
  |
  +-- [Span: Transport_Dispatch] (rosbridge WebSocket / HTTP API Fallback)
  |     |-- attributes: transport.type ("rosbridge" | "http"), queue.delay_ms
  |     |-- duration: 15ms
  |
  +-- [Span: AI_Turn_Processing] (ConversationEngine in ROS 2 / Server)
  |     |-- [Sub-Span: Intent_Classification] (MultiTierIntentClassifier)
  |     |     |-- attributes: intent.tier, intent.name, intent.confidence
  |     |     |-- duration: 8.5ms
  |     |-- [Sub-Span: Phonetic_Diagnostic] (Phonetic Analyzer)
  |     |     |-- attributes: diag.detected, diag.error_type
  |     |     |-- duration: 4.2ms
  |     |-- [Sub-Span: Curriculum_KB_Resolution] (Campus Knowledge Graph)
  |     |     |-- attributes: kb.matched_entity, kb.pedagogical_mode
  |     |     |-- duration: 6.8ms
  |     |-- duration_total: 19.5ms
  |
  +-- [Span: TTS_Synthesis] (Neural Speech Engine)
  |     |-- attributes: tts.provider ("edge" | "tiktok" | "fpt"), tts.voice_code, cache.hit
  |     |-- duration: 450ms
  |
  +-- [Span: Audio_Playback_Delivery] (Browser Audio Sink / Robot Speaker)
        |-- attributes: audio.sink_authority ("web" | "robot"), playback.interrupted (barge_in)
        |-- duration: 1800ms
```

## 2. Dinh dang nhat ky co cau truc (Structured JSON Log Schema)
Moi ban ghi nhat ky phien tai `logs/session_metrics.jsonl` tuan thu kieu JSON dong goi:

```json
{
  "timestamp": "2026-10-18T02:26:00Z",
  "trace_id": "trace_1792290000_abc123",
  "turn_id": "turn_1792290000_xyz789",
  "session_id": "sess_student_01",
  "language": "vi",
  "input_text": "Thư viện trường ở đâu?",
  "intent_tier": "TASK_CONTENT",
  "intent": "campus_directions",
  "meta_action": "NONE",
  "latency_ms": 32.4,
  "status": "SUCCESS"
}
```

## 3. Bo chi so van hanh va nguong canh bao (SLIs & SLO Alert Thresholds)

| Ten Chi So | Mo Ta Chi So | Nguong Dat Chuan (SLO) | Nguong Canh Bao (Alert) |
|---|---|---|---|
| End-to-End Latency P50 | Do tre trung vi phan hoi | < 800 ms | >= 1200 ms |
| End-to-End Latency P95 | Do tre 95% luot hoi thoai | < 1500 ms | >= 1800 ms |
| NLU Processing Latency | Thoi gian phan loai y dinh va KB | < 50 ms | >= 100 ms |
| TTS Synthesis Delay | Thoi gian tong hop am thanh | < 600 ms | >= 1000 ms |
| Turn Success Rate | Ty le luot hoi thoai thanh cong | >= 99.0% | < 97.0% |
| Single Audio Exclusivity | Ty le khong trung am thanh loa/web | 100.0% | < 100.0% |
| Memory Usage (RAM) | Dung luong RAM tien trinh UI | < 250 MB | >= 450 MB |
| Active Sessions Cap | So luong phien dong thoi toi da | <= 256 phien | > 256 phien (kich hoat LRU) |
