# TAI LIEU NGHIEP VU 09: MA TRAN CHINH SACH DA NGON NGU VA CHUYEN MA (MULTILINGUAL POLICY MATRIX)

## 1. Dinh nghia 5 Chieu kich Ngon ngu (5 Language Dimensions)
Trong kien truc Robot Lumi (ROBOT-COMM-AI-V2), ngon ngu khong phai la mot bien don le ma duoc tach bach thanh 5 chieu kich doc lap:

1. language_ui: Ngon ngu hien thi cua giao dien Web Dashboard (nut bam, tieu de, menu).
2. language_target: Ngon ngu ngoai ngu ma nguoi dung dang tap luyen hoac tim hieu (en, zh, ko, ja, vi).
3. language_support: Ngon ngu me de dung de giai thich, dan dat va tro giang su pham (mac dinh la vi).
4. language_input: Ngon ngu thuc te duoc phat hien tu chuoi ky tu nguoi dung vua noi/nhap.
5. language_response: Ngon ngu duoc bo nao AI quyet dinh tra loi dua tren muc tieu su pham.

## 2. Ma tran quyet dinh ngon ngu phan hoi (Decision Matrix)

| language_target | language_input | Loai Cau Hoi / Y Dinh | Chinh Sach language_response | Co Che Phan Hoi Su Pham |
|---|---|---|---|---|
| en, zh, ko, ja | vi (support) | Hoi cach dich, phat am, cau chao | vi (support) + Tu vung target | Giai thich y nghia bang tieng Viet, phat am mau tu vung ngoai ngu |
| en, zh, ko, ja | en, zh, ko, ja (target) | Thuc hanh cau, doc theo mau | target | Danh gia phat am, khen ngoi hoac phan hoi loi am vi bang ngon ngu dich |
| en, zh, ko, ja | vi (support) | Hoi thu tuc hoc vu, tuyen sinh | vi (support) | Cung cap huong dan hanh chinh ro rang bang tieng Viet |
| en | en | Giao tiep tu do (Free Talk) | en | Tra loi hoan toan bang tieng Anh chuan ban ngu |
| zh | zh | Giao tiep tu do (Free Talk) | zh | Tra loi bang tieng Trung pho thong |
| ko | ko | Giao tiep tu do (Free Talk) | ko | Tra loi bang tieng Han chuan Seoul |
| ja | ja | Giao tiep tu do (Free Talk) | ja | Tra loi bang tieng Nhat chuan Tokyo |
| Bat ky | Khong xac dinh / Ngoai le | Rong hoac loi ky tu | support (vi) | Dat cau hoi mo lam ro yeu cau bang ngon ngu ho tro |

## 3. Quy tac xu ly Chuyen ma (Code-Switching Rules)
1. Quy tac Tu vung noi kem: Khi nguoi dung hoi "Tu nay trong tieng Han noi sao?", he thong giai thich bang ngon ngu ho tro (vi) va truyen giong doc target (ko) de phat am tu vung mau, tranh doc sai ngu am.
2. Quy tac Bao toan am hoc: Khi tra loi cau chua hai ngon ngu (vi du tieng Viet chua tu tieng Anh), tien xu ly SSML chen dau ngat cau de dong co TTS chia phan doan chinh xac.
3. Quy tac Thich ung trinh do: Neu nguoi dung thu nhan "chua biet gi", robot chuyen 100% loi dan ve tieng Viet va chi yeu cau doc tung am tiet ngan trong ngon ngu dich.
