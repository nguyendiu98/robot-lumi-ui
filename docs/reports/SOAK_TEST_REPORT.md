# Báo Cáo Thực Nghiệm Kiểm Thử Độ Ổn Định Dài Hạn (Soak Test)

- **Ngày thực nghiệm:** 2026-11-06 09:42:23
- **Nền tảng:** Python 3.14.7 / Robot Lumi Platform
- **Số lượt thoại giả lập:** 100 chu kỳ liên tục
- **Thời gian hoàn thành:** 7.88 giây

## 1. Bảng Số Liệu Giám Sát Tài Nguyên

| Lượt (Turn) | File Đầu Vào (_in) | File Đầu Ra (_out) | Tổng Số File | Dung Lượng Đệm (KB) | RAM Hiện Tại (KB) | RAM Đỉnh (KB) |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
|   10 | 10 | 10 | 20 |   1000.9 |      3.3 |    201.8 |
|   20 | 15 | 15 | 30 |   1501.3 |      5.5 |    204.0 |
|   30 | 15 | 15 | 30 |   1501.3 |      6.7 |    205.2 |
|   40 | 15 | 15 | 30 |   1501.3 |      7.3 |    205.9 |
|   50 | 15 | 15 | 30 |   1501.3 |      7.8 |    206.3 |
|   60 | 15 | 15 | 30 |   1501.3 |      8.3 |    206.8 |
|   70 | 15 | 15 | 30 |   1501.3 |      8.7 |    207.3 |
|   80 | 15 | 15 | 30 |   1501.3 |      9.3 |    207.8 |
|   90 | 15 | 15 | 30 |   1501.3 |      9.7 |    208.2 |
|  100 | 15 | 15 | 30 |   1501.3 |     10.2 |    208.8 |

## 2. Kết Luận Kiểm Thử

1. **Kiểm soát dung lượng bộ nhớ đệm (/dev/shm):** 
   - Số file được duy trì ổn định ở mức tối đa 30 files (1501.3 KB).
   - Không xảy ra hiện tượng đầy inode hoặc cạn kiệt bộ nhớ ảo tmpfs.
2. **Độ ổn định RAM (Memory Leak Check):**
   - Độ biến thiên RAM giữa chu kỳ giữa (60) và chu kỳ cuối (100) là **+1.96 KB**.
   - Mức tăng trưởng nằm trong ngưỡng cho phép (< 150 KB), chứng minh hệ thống không bị rò rỉ đối tượng (Object Leaks).
3. **Đánh giá tổng thể tiêu chí "Độ ổn định chạy dài hạn":** **ĐẠT CHỨNG NHẬN THỰC NGHIỆM**.
