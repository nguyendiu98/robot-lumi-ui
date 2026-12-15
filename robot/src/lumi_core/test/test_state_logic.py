import unittest

from lumi_core.common import state_logic as s


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class StateTest(unittest.TestCase):
    def setUp(self):
        self.clk = FakeClock()
        self.sm = s.StateMachine(thinking_timeout_s=20, listening_timeout_s=20, error_hold_s=6, clock=self.clk)

    def test_vong_binh_thuong(self):
        chain = [('vad_start', s.LISTENING, True), ('utterance', s.THINKING, False),
                 ('player_started', s.SPEAKING, False), ('player_finished', s.IDLE, True)]
        for ev, expect, mic in chain:
            self.assertTrue(self.sm.handle(ev))
            self.assertEqual(self.sm.state, expect)
            self.assertEqual(self.sm.mic_enabled, mic)

    def test_mic_tat_khi_thinking_va_speaking(self):
        self.sm.handle('utterance')
        self.assertFalse(self.sm.mic_enabled)
        self.sm.handle('player_started')
        self.assertFalse(self.sm.mic_enabled)

    def test_cau_nhieu_bi_bo(self):
        self.sm.handle('vad_start')
        self.sm.handle('vad_discard')
        self.assertEqual(self.sm.state, s.IDLE)

    def test_su_kien_khong_hop_le_bi_bo_qua(self):
        self.assertFalse(self.sm.handle('player_finished'))
        self.assertEqual(self.sm.state, s.IDLE)
        self.assertFalse(self.sm.handle('khong-biet'))

    def test_loi_roi_ve_idle_sau_khi_noi_cau_bao_loi(self):
        self.sm.handle('utterance')
        self.sm.handle('error')
        self.assertEqual(self.sm.state, s.ERROR)
        self.sm.handle('player_started')
        self.assertEqual(self.sm.state, s.SPEAKING)
        self.sm.handle('player_finished')
        self.assertEqual(self.sm.state, s.IDLE)

    def test_estop_tu_moi_trang_thai(self):
        for ev in ('utterance', 'player_started'):
            self.sm.handle(ev)
        self.assertTrue(self.sm.handle('estop'))
        self.assertEqual(self.sm.state, s.IDLE)

    def test_timeout_thinking_sang_error_roi_idle(self):
        self.sm.handle('utterance')
        self.clk.t = 19.9
        self.assertFalse(self.sm.check_timeout())
        self.clk.t = 20.0
        self.assertTrue(self.sm.check_timeout())
        self.assertEqual(self.sm.state, s.ERROR)
        self.clk.t = 25.9
        self.assertFalse(self.sm.check_timeout())
        self.clk.t = 26.0
        self.assertTrue(self.sm.check_timeout())
        self.assertEqual(self.sm.state, s.IDLE)

    def test_timeout_listening(self):
        self.sm.handle('vad_start')
        self.clk.t = 20.0
        self.assertTrue(self.sm.check_timeout())
        self.assertEqual(self.sm.state, s.IDLE)


if __name__ == '__main__':
    unittest.main()
