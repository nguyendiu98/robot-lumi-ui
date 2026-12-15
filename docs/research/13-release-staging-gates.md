# TAI LIEU NGHIEP VU 13: CONG KIEM SOAT PHAT HANH VA TRIEN KHAI (RELEASE & STAGING GATES)

## 1. He thong Cong kiem soat 5 Cap do (5-Stage Quality Gates)
Moi phien ban phan mem Robot Lumi truoc khi duoc dong goi va dua len robot that phai vuot qua 5 cong kiem soat bat buoc (G0 den G4):

```
[Ma Nguon] -> [Gate G0: Static Lint & Syntax]
                 |
                 +-> [Gate G1: Unit & Component Tests]
                       |
                       +-> [Gate G2: 70 Benchmark Scenarios]
                             |
                             +-> [Gate G3: 10 Fault Injection Cases]
                                   |
                                   +-> [Gate G4: Physical HAL & E2E Acceptance]
                                         |
                                         V
                                   [Phat Hanh Chinh Thuc]
```

## 2. Tieu chi chi tiet cho tung Cong kiem soat

### Cong G0: Kiem tra Tinh va Cu phap (Static Integrity)
- Cu phap Python 3.10+: Khong co loi SyntaxError hoac IndentationError.
- Cu phap JSON / YAML: 100% tep cau hinh phai thoa man bo phan tich chuan.
- Tieu chuan ky tu: Khong duoc phep chua emoji hoac icon do hoa trong toan bo ma nguon va tai lieu.

### Cong G1: Kiem thu Don vi va Hoi quy (Automated Regression Suite)
- Ty le vuot: 15/15 bai test hoi quy dat 100% trong `tests/test_automated_suite.py`.
- Thoi gian chay: Tong thoi gian thuc thi bo test G1 duoi 0.5 giay.
- Pham vi bao phu: Multi-tier Intent Classifier, Slew Rate Limiting, Soft Limits Clamping, API Handlers.

### Cong G2: Bo 70 Kich ban Chuan hoa (70-Case Scenario Bank)
- Ty le vuot: 70/70 kich ban dat 100% trong `tests/test_scenario_bank.py`.
- Nhom A (STT Variation): 10/10 dat chuan.
- Nhom B (Intent Recognition): 10/10 dat chuan.
- Nhom C (Natural Dialogue): 10/10 dat chuan.
- Nhom D (Multilingual Code-Switching): 10/10 dat chuan.
- Nhom E (Latency Budget): 10/10 dat chuan voi NLU < 50ms.
- Nhom F (Durability & Memory): 10/10 dat chuan voi LRU cap 256.
- Nhom G (Hardware Guardrail & Security): 10/10 dat chuan.

### Cong G3: Kiem thu Tiem loi va Kha nang Phuc hoi (Fault Injection Suite)
- Ty le vuot: 10/10 kich ban dat 100% trong `tests/test_fault_injection.py`.
- Kha nang chong DoS: Chan thanh cong payload vuot qua 64KB (HTTP 413).
- Bao ve cau hinh: Chan thanh cong sua YAML sai luoc do hoac thieu token (HTTP 400 / 401).
- An toan phan cung: Tu dong kep goc servo ve dai an toan [15, 165] va [30, 120].

### Cong G4: Nghiem thu Tich hop Phan cung (Hardware-in-the-loop Acceptance)
- Do tre P95 toan chu trinh: Duoi 1500ms trong dieu kien mang wifi thuc te.
- Quyen phat am thanh: Ty le trung am thanh giua loa robot va trinh duyet bang 0% (Single Audio Sink Authority).
- Nhat ky van hanh: 100% cac luot phai duoc ghi nhat ky trace_id vao `logs/session_metrics.jsonl`.
