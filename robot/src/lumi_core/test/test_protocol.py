import unittest

from lumi_core.common import protocol as p


class ProtocolTest(unittest.TestCase):
    def test_roundtrip_tieng_viet(self):
        d = p.make_stt_result('t-1', 'Thư viện mở cửa lúc mấy giờ?', 'vi', 0.93, 'x')
        back = p.loads(p.dumps(d))
        self.assertEqual(back['text'], 'Thư viện mở cửa lúc mấy giờ?')
        self.assertIn('Thư viện', p.dumps(d))  # không bị escape \uXXXX

    def test_loads_sai(self):
        for bad in ('', 'không phải json', '[1,2]', '"x"'):
            with self.assertRaises(p.ProtocolError):
                p.loads(bad)

    def test_validate_dung(self):
        p.validate('utterance', p.make_utterance('t-1', '/dev/shm/a.wav', 1.0, 3.5))
        p.validate('player_status', p.make_player_status('t-1', 'started'))
        p.validate('cmd_mode', {'v': 1, 'mode': 'translate'})

    def test_validate_thieu_truong(self):
        with self.assertRaises(p.ProtocolError):
            p.validate('utterance', {'v': 1, 'id': 't-1'})

    def test_validate_gia_tri_la(self):
        with self.assertRaises(p.ProtocolError):
            p.validate('player_status', {'v': 1, 'id': 't', 'status': 'dancing'})
        with self.assertRaises(p.ProtocolError):
            p.validate('cmd_mode', {'v': 1, 'mode': 'khong-co'})

    def test_phien_ban(self):
        with self.assertRaises(p.ProtocolError):
            p.validate('state', {'v': 2, 'state': 'IDLE'})

    def test_loai_la(self):
        with self.assertRaises(p.ProtocolError):
            p.validate('abc', {'v': 1})

    def test_turn_id(self):
        tid = p.new_turn_id(7, now=1761120192.0)
        self.assertRegex(tid, r'^t-\d{8}-\d{6}-0007$')

    def test_dur_mac_dinh(self):
        self.assertEqual(p.make_utterance('t', 'x', 1.0, 3.5)['dur_s'], 2.5)


if __name__ == '__main__':
    unittest.main()
