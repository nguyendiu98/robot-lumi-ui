"""Tính độ trễ từng chặng từ các mốc T0..T5 (giây, chuẩn Unix)."""


def _ms(later, earlier):
    if later is None or earlier is None:
        return None
    return int(round((later - earlier) * 1000))


def latency_breakdown(marks: dict) -> dict:
    """marks có các khóa 't0'..'t5'. Thiếu mốc thì chặng tương ứng là None.

    capture = T1 - T0  (thời gian nói + im lặng kết thúc)
    total   = T5 - T1  (độ trễ người dùng cảm nhận, AC-04)
    """
    g = marks.get
    return {
        'capture': _ms(g('t1'), g('t0')),
        'stt': _ms(g('t2'), g('t1')),
        'llm': _ms(g('t3'), g('t2')),
        'tts': _ms(g('t4'), g('t3')),
        'to_play': _ms(g('t5'), g('t4')),
        'total': _ms(g('t5'), g('t1')),
    }
