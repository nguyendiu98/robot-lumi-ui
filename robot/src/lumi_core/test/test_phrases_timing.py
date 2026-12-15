import unittest

from lumi_core.common import phrases, timing


class PhrasesTest(unittest.TestCase):
    def test_normalize(self):
        cases = {'vi-VN': 'vi', 'en_US': 'en', 'JA': 'ja', 'kor': 'ko', 'zh-CN': 'zh', None: 'vi', '': 'vi'}
        for src, expect in cases.items():
            self.assertEqual(phrases.normalize_lang(src), expect, src)

    def test_du_cau_cho_4_ngon_ngu(self):
        for kind in phrases.PHRASES:
            for lang in phrases.SUPPORTED:
                self.assertTrue(phrases.phrase(kind, lang).strip(), (kind, lang))

    def test_ngon_ngu_la_dung_tieng_viet(self):
        self.assertEqual(phrases.phrase('generic', 'xx'), phrases.PHRASES['generic']['vi'])


class TimingTest(unittest.TestCase):
    def test_cac_chang(self):
        m = {'t0': 100.0, 't1': 103.2, 't2': 104.49, 't3': 106.09, 't4': 106.99, 't5': 107.19}
        b = timing.latency_breakdown(m)
        self.assertEqual(b['capture'], 3200)
        self.assertEqual(b['stt'], 1290)
        self.assertEqual(b['llm'], 1600)
        self.assertEqual(b['tts'], 900)
        self.assertEqual(b['to_play'], 200)
        self.assertEqual(b['total'], 3990)

    def test_thieu_moc(self):
        b = timing.latency_breakdown({'t1': 1.0, 't2': 2.0})
        self.assertEqual(b['stt'], 1000)
        self.assertIsNone(b['llm'])
        self.assertIsNone(b['total'])


if __name__ == '__main__':
    unittest.main()
