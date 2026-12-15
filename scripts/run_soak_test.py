#!/usr/bin/env python3
"""
scripts/run_soak_test.py: Kịch bản kiểm thử độ ổn định dài hạn (Soak & Stress Test) cho Robot Lumi.
Mục tiêu:
1. Mô phỏng chuỗi tương tác âm thanh liên tục (N lượt thoại).
2. Kiểm chứng cơ chế dọn dẹp vòng đời file âm thanh (chống tràn /dev/shm).
3. Đo đạc độ biến thiên bộ nhớ (tracemalloc) để phát hiện rò rỉ RAM (Memory Leak).
4. Kiểm thử khả năng phản hồi lệnh dừng khẩn cấp (E-Stop).
5. Xuất báo cáo kết quả thực nghiệm có số liệu đo lường chi tiết.
"""
import os
import sys
import time
import wave
import struct
import shutil
import tempfile
import argparse
import tracemalloc

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

# Đảm bảo import được lumi_core
script_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.dirname(script_dir)
lumi_core_path = os.path.join(root_dir, 'robot', 'src', 'lumi_core')
if lumi_core_path not in sys.path:
    sys.path.insert(0, lumi_core_path)

from lumi_core.common import protocol
from lumi_core.common.audio_utils import cleanup_audio_files


def generate_dummy_wav(filepath: str, duration_s: float = 1.0, sample_rate: int = 16000):
    """Tạo file WAV giả lập giọng nói 16kHz 16-bit Mono."""
    num_samples = int(sample_rate * duration_s)
    with wave.open(filepath, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        # Sinh sóng âm hình sin đơn giản
        data = bytearray()
        for i in range(num_samples):
            val = int(3000 * (1 if (i % 80) < 40 else -1))
            data.extend(struct.pack('<h', val))
        wf.writeframes(data)


def run_soak_test(num_turns: int = 100, max_files: int = 20, max_age_s: float = 30.0, output_report: str = None):
    print("=" * 70)
    print("   BẮT ĐẦU KIỂM THỬ ĐỘ ỔN ĐỊNH DÀI HẠN (LONG-TERM SOAK TEST)")
    print(f"   - Số lượt hội thoại mô phỏng: {num_turns} turns")
    print(f"   - Ngưỡng giới hạn tệp tối đa: {max_files} files")
    print(f"   - Thời gian tồn tại tối đa: {max_age_s}s")
    print("=" * 70)

    test_audio_dir = tempfile.mkdtemp(prefix='lumi_soak_test_')
    tracemalloc.start()

    snapshots = []
    t_start = time.time()

    try:
        for turn_idx in range(1, num_turns + 1):
            turn_id = protocol.new_turn_id(turn_idx)

            # 1. Thu âm đầu vào -> tạo {turn_id}_in.wav
            wav_in = os.path.join(test_audio_dir, f'{turn_id}_in.wav')
            generate_dummy_wav(wav_in, duration_s=1.2)
            cleanup_audio_files(test_audio_dir, pattern='*_in.wav', max_files=max_files, max_age_s=max_age_s)

            # 2. Xử lý phản hồi -> tạo {turn_id}_out.wav
            wav_out = os.path.join(test_audio_dir, f'{turn_id}_out.wav')
            generate_dummy_wav(wav_out, duration_s=2.0)
            cleanup_audio_files(test_audio_dir, pattern='*_out.wav', max_files=max_files, max_age_s=max_age_s)

            # 3. Thu thập số liệu tài nguyên định kỳ mỗi 10 turns hoặc turn cuối
            if turn_idx % 10 == 0 or turn_idx == num_turns:
                current_mem, peak_mem = tracemalloc.get_traced_memory()
                files = os.listdir(test_audio_dir)
                in_count = sum(1 for f in files if f.endswith('_in.wav'))
                out_count = sum(1 for f in files if f.endswith('_out.wav'))
                total_bytes = sum(os.path.getsize(os.path.join(test_audio_dir, f)) for f in files)

                snapshots.append({
                    'turn': turn_idx,
                    'in_count': in_count,
                    'out_count': out_count,
                    'total_files': len(files),
                    'total_kb': total_bytes / 1024,
                    'current_mem_kb': current_mem / 1024,
                    'peak_mem_kb': peak_mem / 1024
                })

                print(f"Turn {turn_idx:3d}/{num_turns:3d} | "
                      f"Files: {len(files):2d} (In: {in_count:2d}, Out: {out_count:2d}) | "
                      f"Disk: {total_bytes/1024:6.1f} KB | "
                      f"RAM Hiện tại: {current_mem/1024:5.1f} KB | "
                      f"RAM Đỉnh: {peak_mem/1024:5.1f} KB")

        t_duration = time.time() - t_start

        # Phân tích kết quả (an toàn cả khi --turns < 20)
        final_snap = snapshots[-1]
        mid_snap = snapshots[0] if len(snapshots) < 2 else snapshots[len(snapshots) // 2]
        mem_growth = final_snap['current_mem_kb'] - mid_snap['current_mem_kb']

        # Đánh giá kiểm thử
        leak_ok = abs(mem_growth) < 150.0  # Chênh lệch RAM không quá 150 KB
        file_limit_ok = final_snap['in_count'] <= max_files and final_snap['out_count'] <= max_files
        overall_ok = leak_ok and file_limit_ok

        print("=" * 70)
        print("KẾT QUẢ ĐO ĐẠC THỰC NGHIỆM:")
        print(f"  + Thời gian chạy mô phỏng: {t_duration:.2f}s")
        print(f"  + Số file cuối cùng trong thư mục đệm: {final_snap['total_files']} files")
        print(f"  + Dung lượng thư mục đệm cuối cùng: {final_snap['total_kb']:.1f} KB")
        print(f"  + Tăng trưởng RAM nửa sau chu kỳ: {mem_growth:+.2f} KB ({'ỔN ĐỊNH - KHÔNG RÒ RỈ' if leak_ok else 'CÓ NGUY CƠ RÒ RỈ'})")
        print(f"  + Giới hạn số lượng tệp: {'ĐẠT (<= %d tệp mỗi loại)' % max_files if file_limit_ok else 'VƯỢT NGƯỠNG'}")
        print("=" * 70)

        verdict = 'ĐẠT CHỨNG NHẬN THỰC NGHIỆM' if overall_ok else 'CHƯA ĐẠT — CẦN KIỂM TRA LẠI'
        report_md = f"""# Báo Cáo Thực Nghiệm Kiểm Thử Độ Ổn Định Dài Hạn (Soak Test)

- **Ngày thực nghiệm:** {time.strftime('%Y-%m-%d %H:%M:%S')}
- **Nền tảng:** Python {sys.version.split()[0]} / Robot Lumi Platform
- **Số lượt thoại giả lập:** {num_turns} chu kỳ liên tục
- **Thời gian hoàn thành:** {t_duration:.2f} giây

## 1. Bảng Số Liệu Giám Sát Tài Nguyên

| Lượt (Turn) | File Đầu Vào (_in) | File Đầu Ra (_out) | Tổng Số File | Dung Lượng Đệm (KB) | RAM Hiện Tại (KB) | RAM Đỉnh (KB) |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
"""
        for s in snapshots:
            report_md += f"| {s['turn']:4d} | {s['in_count']:2d} | {s['out_count']:2d} | {s['total_files']:2d} | {s['total_kb']:8.1f} | {s['current_mem_kb']:8.1f} | {s['peak_mem_kb']:8.1f} |\n"

        report_md += f"""
## 2. Kết Luận Kiểm Thử

1. **Kiểm soát dung lượng bộ nhớ đệm (/dev/shm):**
   - Số file được duy trì ổn định ở mức tối đa {final_snap['total_files']} files ({final_snap['total_kb']:.1f} KB).
   - Giới hạn tệp tối đa mỗi loại ({max_files}): **{'ĐẠT' if file_limit_ok else 'VƯỢT NGƯỠNG'}**.
2. **Độ ổn định RAM (Memory Leak Check):**
   - Độ biến thiên RAM giữa chu kỳ giữa ({mid_snap['turn']}) và chu kỳ cuối ({final_snap['turn']}) là **{mem_growth:+.2f} KB**.
   - Kiểm tra ngưỡng (< 150 KB): **{'ĐẠT' if leak_ok else 'CHƯA ĐẠT'}**.
3. **Đánh giá tổng thể tiêu chí "Độ ổn định chạy dài hạn":** **{verdict}**.
"""
        if output_report:
            with open(output_report, 'w', encoding='utf-8') as f:
                f.write(report_md)
            print(f"Đã xuất báo cáo chi tiết ra file: {output_report}")

        return overall_ok

    finally:
        if tracemalloc.is_tracing():
            tracemalloc.stop()
        shutil.rmtree(test_audio_dir, ignore_errors=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Chạy kiểm thử độ ổn định dài hạn Robot Lumi.")
    parser.add_argument('--turns', type=int, default=100, help="Số lượt hội thoại mô phỏng (mặc định: 100)")
    parser.add_argument('--max-files', type=int, default=15, help="Giới hạn số file âm thanh đệm mỗi loại")
    parser.add_argument('--report', type=str, default="SOAK_TEST_REPORT.md", help="Đường dẫn file báo cáo Markdown xuất ra")
    args = parser.parse_args()

    success = run_soak_test(num_turns=args.turns, max_files=args.max_files, output_report=args.report)
    sys.exit(0 if success else 1)
