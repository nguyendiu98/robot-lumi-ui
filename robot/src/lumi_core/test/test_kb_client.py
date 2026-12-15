"""Test đơn vị cho KbClient (logic tra cứu kiến thức trường) (tài liệu 08, 10)."""
import os
import unittest
from lumi_core.adapters.kb_client import KbClient


class KbClientTest(unittest.TestCase):
    def setUp(self):
        # Đường dẫn tệp kb_seed.csv từ gốc dự án
        self.csv_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', 'data', 'kb_seed.csv'))
        self.client = KbClient(api_url='', token='', local_csv_path=self.csv_path)

    def test_tim_thong_tin_thu_vien(self):
        results = self.client.search('thư viện mở cửa lúc mấy giờ', lang='vi')
        self.assertTrue(len(results) > 0)
        top = results[0]
        self.assertIn('thư viện', top['title'].lower())

    def test_tim_thong_tin_phong_dao_tao(self):
        results = self.client.search('phòng đào tạo ở đâu', lang='vi')
        self.assertTrue(len(results) > 0)
        self.assertTrue(any('đào tạo' in r['title'].lower() for r in results))

    def test_cau_rong_tra_ve_danh_sach_rong(self):
        self.assertEqual(self.client.search(''), [])
        self.assertEqual(self.client.search('   '), [])

    def test_tim_kiem_tieng_anh(self):
        results = self.client.search('what time does the library open', lang='en')
        self.assertTrue(len(results) > 0)
        self.assertIn('library', results[0]['title'].lower())


if __name__ == '__main__':
    unittest.main()
