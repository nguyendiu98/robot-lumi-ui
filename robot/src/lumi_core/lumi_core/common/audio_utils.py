"""Tiện ích quản lý vòng đời tệp âm thanh đệm (audio buffer lifecycle)."""
import os
import time
import fnmatch
from typing import List, Tuple, Optional


def cleanup_audio_files(
    audio_dir: str,
    pattern: str = '*.wav',
    max_files: int = 50,
    max_age_s: float = 1800.0,
    now: Optional[float] = None
) -> int:
    """Dọn dẹp các tệp âm thanh cũ trong thư mục tạm/bộ nhớ đệm để tránh đầy bộ nhớ.

    Args:
        audio_dir: Thư mục chứa tệp âm thanh (ví dụ: /dev/shm/lumi hoặc tempfile)
        pattern: Mẫu tên tệp cần dọn dẹp (ví dụ: '*_in.wav' hoặc '*_out.wav')
        max_files: Số lượng tệp tối đa được giữ lại. Nếu <= 0 thì không giới hạn số lượng.
        max_age_s: Thời gian lưu trữ tối đa tính bằng giây. Nếu <= 0 thì không xóa theo tuổi.
        now: Mốc thời gian hiện tại (mặc định time.time()).

    Returns:
        Số lượng tệp đã được xóa thành công.
    """
    if not audio_dir or not os.path.isdir(audio_dir):
        return 0

    if now is None:
        now = time.time()

    deleted_count = 0
    files: List[Tuple[str, float]] = []

    try:
        for fname in os.listdir(audio_dir):
            if fnmatch.fnmatch(fname, pattern):
                fpath = os.path.join(audio_dir, fname)
                if os.path.isfile(fpath):
                    try:
                        mtime = os.path.getmtime(fpath)
                        files.append((fpath, mtime))
                    except OSError:
                        pass
    except OSError:
        return 0

    # 1. Xóa các tệp vượt quá thời gian lưu trữ tối đa (max_age_s)
    if max_age_s > 0:
        remaining: List[Tuple[str, float]] = []
        for fpath, mtime in files:
            if (now - mtime) > max_age_s:
                try:
                    os.remove(fpath)
                    deleted_count += 1
                except OSError:
                    pass
            else:
                remaining.append((fpath, mtime))
        files = remaining

    # 2. Xóa các tệp cũ nhất nếu số lượng vượt quá max_files
    if max_files > 0 and len(files) > max_files:
        files.sort(key=lambda x: x[1])  # Tệp cũ nhất lên đầu
        excess = len(files) - max_files
        for fpath, _ in files[:excess]:
            try:
                os.remove(fpath)
                deleted_count += 1
            except OSError:
                pass

    return deleted_count

