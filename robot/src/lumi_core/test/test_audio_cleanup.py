import os
import tempfile
import time
import unittest

from lumi_core.common.audio_utils import cleanup_audio_files


class AudioCleanupTest(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix='lumi_test_audio_')

    def tearDown(self):
        for root, dirs, files in os.walk(self.test_dir, topdown=False):
            for name in files:
                os.remove(os.path.join(root, name))
            for name in dirs:
                os.rmdir(os.path.join(root, name))
        os.rmdir(self.test_dir)

    def test_cleanup_audio_files_max_count(self):
        base_time = 100000.0
        # Tạo 8 file với thời gian mtime tăng dần
        file_paths = []
        for i in range(8):
            fpath = os.path.join(self.test_dir, f'turn_{i:03d}_in.wav')
            with open(fpath, 'wb') as f:
                f.write(b'RIFF test data')
            # Đặt mtime cách nhau 10 giây
            os.utime(fpath, (base_time + i * 10, base_time + i * 10))
            file_paths.append(fpath)

        # Giữ lại tối đa 3 file, max_age_s = 0 (tắt xóa theo tuổi)
        deleted = cleanup_audio_files(
            self.test_dir,
            pattern='*_in.wav',
            max_files=3,
            max_age_s=0,
            now=base_time + 100
        )
        self.assertEqual(deleted, 5)

        # 5 file cũ nhất phải bị xóa
        for p in file_paths[:5]:
            self.assertFalse(os.path.exists(p), f'File {p} nên bị xóa')

        # 3 file mới nhất (5, 6, 7) phải còn
        for p in file_paths[5:]:
            self.assertTrue(os.path.exists(p), f'File {p} nên còn')

    def test_cleanup_audio_files_max_age(self):
        now = 200000.0
        # File 1: cũ hơn 2000s
        p1 = os.path.join(self.test_dir, 'turn_001_out.wav')
        with open(p1, 'wb') as f:
            f.write(b'data')
        os.utime(p1, (now - 2000, now - 2000))

        # File 2: cũ hơn 1000s
        p2 = os.path.join(self.test_dir, 'turn_002_out.wav')
        with open(p2, 'wb') as f:
            f.write(b'data')
        os.utime(p2, (now - 1000, now - 1000))

        # File 3: mới tạo cách đây 100s
        p3 = os.path.join(self.test_dir, 'turn_003_out.wav')
        with open(p3, 'wb') as f:
            f.write(b'data')
        os.utime(p3, (now - 100, now - 100))

        # max_age_s = 500s -> p1 và p2 phải bị xóa, p3 còn
        deleted = cleanup_audio_files(
            self.test_dir,
            pattern='*_out.wav',
            max_files=10,
            max_age_s=500.0,
            now=now
        )
        self.assertEqual(deleted, 2)
        self.assertFalse(os.path.exists(p1))
        self.assertFalse(os.path.exists(p2))
        self.assertTrue(os.path.exists(p3))

    def test_pattern_isolation(self):
        now = 100000.0
        # Tạo file _in.wav, _out.wav, và generic_vi.wav
        p_in = os.path.join(self.test_dir, 'turn_001_in.wav')
        p_out = os.path.join(self.test_dir, 'turn_001_out.wav')
        p_fixed = os.path.join(self.test_dir, 'generic_vi.wav')

        for p in [p_in, p_out, p_fixed]:
            with open(p, 'wb') as f:
                f.write(b'audio')
            os.utime(p, (now - 5000, now - 5000))

        # Chỉ dọn dẹp *_in.wav với max_files=0 (xóa hết do tuổi)
        deleted = cleanup_audio_files(
            self.test_dir,
            pattern='*_in.wav',
            max_files=0,
            max_age_s=100.0,
            now=now
        )
        self.assertEqual(deleted, 1)
        self.assertFalse(os.path.exists(p_in))
        self.assertTrue(os.path.exists(p_out))
        self.assertTrue(os.path.exists(p_fixed))

    def test_invalid_directory(self):
        deleted = cleanup_audio_files('/duong_dan_khong_ton_tai_12345')
        self.assertEqual(deleted, 0)


if __name__ == '__main__':
    unittest.main()

