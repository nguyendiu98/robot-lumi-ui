import unittest

from lumi_core.common.segmenter import Segmenter

V = b'\x01' * 4   # khung "có tiếng"
S = b'\x00' * 4   # khung "im lặng"


def make(**kw):
    return Segmenter(is_speech=lambda f: f[0] == 1, frame_ms=30, **kw)


def run(seg, frames):
    out = []
    for f in frames:
        out.extend(seg.feed(f))
    return out


class SegmenterTest(unittest.TestCase):
    def test_im_lang_khong_co_su_kien(self):
        self.assertEqual(run(make(), [S] * 200), [])

    def test_tieng_ngan_bi_bo(self):
        ev = run(make(), [S] * 10 + [V] * 4 + [S] * 40)
        self.assertEqual([e[0] for e in ev], ['start', 'discard'])

    def test_mot_cau_hop_le(self):
        ev = run(make(), [S] * 10 + [V] * 40 + [S] * 40)
        self.assertEqual([e[0] for e in ev], ['start', 'utterance'])
        _, pcm, dur = ev[1]
        self.assertGreater(dur, 1.2)
        self.assertTrue(pcm.startswith(S))     # có đệm đầu (pre-roll)
        self.assertEqual(len(pcm), 4 * round(dur * 1000 / 30))

    def test_hai_cau_lien_tiep(self):
        ev = run(make(), ([S] * 5 + [V] * 40 + [S] * 40) * 2)
        self.assertEqual([e[0] for e in ev], ['start', 'utterance', 'start', 'utterance'])

    def test_ngat_quang_ngan_khong_cat_cau(self):
        ev = run(make(), [V] * 20 + [S] * 10 + [V] * 20 + [S] * 40)   # 300 ms im lặng < 800 ms
        self.assertEqual([e[0] for e in ev], ['start', 'utterance'])

    def test_do_dai_toi_da(self):
        ev = run(make(max_ms=1500), [V] * 200)
        kinds = [e[0] for e in ev]
        self.assertEqual(kinds[0], 'start')
        self.assertIn('utterance', kinds)
        self.assertLessEqual(ev[kinds.index('utterance')][2], 1.55)


if __name__ == '__main__':
    unittest.main()
