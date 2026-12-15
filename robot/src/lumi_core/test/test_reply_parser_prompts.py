import unittest

from lumi_core.common import prompts
from lumi_core.common.reply_parser import ReplyParseError, extract_json_object, parse_reply, shorten

GOOD = '{"reply_text":"Thư viện mở cửa từ 7 giờ 30.","reply_lang":"vi-VN","intent":"campus_info","kb_ids":[12],"needs_clarification":false}'


class ParserTest(unittest.TestCase):
    def test_json_dung(self):
        r = parse_reply(GOOD)
        self.assertEqual(r['reply_lang'], 'vi')
        self.assertEqual(r['kb_ids'], [12])
        self.assertEqual(r['intent'], 'campus_info')

    def test_co_rao_markdown_va_loi_dan(self):
        r = parse_reply('Đây là kết quả:\n```json\n' + GOOD + '\n```\nHết.')
        self.assertEqual(r['reply_text'], 'Thư viện mở cửa từ 7 giờ 30.')

    def test_ngoac_trong_chuoi(self):
        raw = '{"reply_text":"Dấu } trong chuỗi { vẫn ổn","reply_lang":"vi"}'
        self.assertEqual(parse_reply(raw)['reply_text'], 'Dấu } trong chuỗi { vẫn ổn')

    def test_thieu_reply_text(self):
        with self.assertRaises(ReplyParseError):
            parse_reply('{"reply_lang":"vi"}')

    def test_khong_co_json(self):
        for bad in ('xin chào', '', '{"a":', '{"reply_text":"x"'):
            with self.assertRaises(ReplyParseError):
                parse_reply(bad)

    def test_intent_la_va_kb_ids_ban(self):
        r = parse_reply('{"reply_text":"ok","intent":"hack","kb_ids":[1,"2",true,3]}')
        self.assertEqual(r['intent'], 'unknown')
        self.assertEqual(r['kb_ids'], [1, 3])

    def test_shorten(self):
        self.assertEqual(shorten('A. B. C. D.', 2), 'A. B.')
        self.assertEqual(shorten('一つ。二つ。三つ。', 2), '一つ。 二つ。')
        self.assertEqual(shorten('Không có dấu chấm', 2), 'Không có dấu chấm')

    def test_extract_loi_khong_chuoi(self):
        with self.assertRaises(ReplyParseError):
            extract_json_object(None)


class PromptTest(unittest.TestCase):
    def test_qa_co_kien_thuc(self):
        s = prompts.build_system('qa', lang='vi', kb_items=[{'id': 12, 'title': 'Thư viện', 'content': 'Mở 7:30–20:00'}])
        self.assertIn('[#12] Thư viện — Mở 7:30–20:00', s)
        self.assertIn('mã ngôn ngữ: vi', s)

    def test_qa_khong_co_kien_thuc(self):
        self.assertIn('không có mục kiến thức', prompts.build_system('qa'))

    def test_translate(self):
        s = prompts.build_system('translate', src='vi', dst='ja')
        self.assertIn('tiếng Việt sang tiếng Nhật', s)
        self.assertIn('"reply_lang": "ja"', s)

    def test_practice(self):
        s = prompts.build_system('practice', lang='en', level='cơ bản', scenario='gọi món')
        self.assertIn('tiếng Anh', s)
        self.assertIn('gọi món', s)

    def test_che_do_la(self):
        with self.assertRaises(ValueError):
            prompts.build_system('khac')


if __name__ == '__main__':
    unittest.main()
