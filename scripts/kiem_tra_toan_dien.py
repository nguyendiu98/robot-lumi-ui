"""Script kiểm tra sức khỏe và tính sẵn sàng toàn diện của hệ thống Robot Lumi (Health Check & End-to-End Suite)."""
import os
import sys
import unittest
import csv
import glob

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _p(*parts):
    return os.path.join(ROOT_DIR, *parts)


def check_item(title, condition, detail=''):
    mark = '✅ ĐẠT' if condition else '❌ CHƯA ĐẠT'
    print(f'{mark} | {title}')
    if detail and not condition:
        print(f'       └─ Chi tiết: {detail}')
    return condition


def main():
    print('====================================================================')
    print('          BÁO CÁO KIỂM TRA TOÀN DIỆN HỆ THỐNG ROBOT LUMI           ')
    print('====================================================================\n')

    all_pass = True

    # 1. Kiểm tra cấu trúc thư mục chuẩn
    required_dirs = ['docs', 'data', 'robot', 'server', 'web', 'tb3_avoid']
    dirs_ok = all(os.path.isdir(_p(d)) for d in required_dirs)
    all_pass &= check_item('Cấu trúc cây thư mục chuẩn hóa (docs, data, robot, server, web, tb3_avoid)', dirs_ok)

    # 2. Kiểm tra bộ tài liệu quy chuẩn
    doc_count = len(glob.glob(_p('docs', '*.docx')))
    docs_ok = doc_count >= 12
    all_pass &= check_item(f'Trọn bộ 12 tài liệu quy chuẩn .docx trong docs/ (Hiện có: {doc_count})', docs_ok)

    # 3. Kiểm tra kho tri thức và bộ test
    kb_path = _p('data', 'kb_seed.csv')
    kb_ok = os.path.isfile(kb_path)
    if kb_ok:
        with open(kb_path, 'r', encoding='utf-8-sig') as f:
            kb_rows = len(list(csv.reader(f))) - 1
        all_pass &= check_item(f'Kho tri thức trường đại học (data/kb_seed.csv: {kb_rows} mục)', kb_rows >= 40)
    else:
        all_pass &= check_item('Kho tri thức data/kb_seed.csv', False, 'Không tìm thấy tệp')

    test_sets = ['vi', 'en', 'ja', 'ko']
    tests_ok = all(os.path.isfile(_p('data', 'test_sets', f'stt_20cau_{lang}.csv')) for lang in test_sets)
    all_pass &= check_item('Bộ 4 tệp dữ liệu test STT 20 câu (Việt, Anh, Nhật, Hàn)', tests_ok)

    # 4. Kiểm tra gói ROS 2 lumi_core và 8 node chuẩn
    nodes_dir = _p('robot', 'src', 'lumi_core', 'lumi_core', 'nodes')
    expected_nodes = [
        'heartbeat_node.py', 'state_manager_node.py', 'audio_capture_node.py',
        'stt_node.py', 'dialogue_node.py', 'tts_node.py', 'player_node.py', 'mqtt_bridge_node.py'
    ]
    nodes_ok = all(os.path.isfile(os.path.join(nodes_dir, n)) for n in expected_nodes)
    all_pass &= check_item('Gói ROS 2 lumi_core: Đầy đủ 8 node chức năng chuẩn mực', nodes_ok)

    # 5. Kiểm tra tầng Adapter AI (Luật R4)
    adapters_dir = _p('robot', 'src', 'lumi_core', 'lumi_core', 'adapters')
    expected_adapters = [
        'stt_base.py', 'stt_cloud.py', 'stt_whisper.py',
        'llm_base.py', 'llm_cloud.py', 'llm_echo.py',
        'tts_base.py', 'tts_cloud.py', 'kb_client.py', 'factory.py'
    ]
    adapters_ok = all(os.path.isfile(os.path.join(adapters_dir, a)) for a in expected_adapters)
    all_pass &= check_item('Tầng Adapter AI độc lập: STT, LLM, TTS, KB Client, Factory', adapters_ok)

    # 6. Kiểm tra bộ tệp âm thanh cố định dự phòng (Offline Fallback Audio)
    audio_fixed_files = glob.glob(_p('robot', 'audio_fixed', '*.wav'))
    audio_ok = len(audio_fixed_files) >= 15
    all_pass &= check_item(f'Bộ tệp âm thanh cố định dự phòng robot/audio_fixed/ (Hiện có: {len(audio_fixed_files)} tệp WAV)', audio_ok)

    # 7. Kiểm tra hạ tầng máy chủ: Mosquitto, MySQL schema, Laravel Admin
    server_ok = (
        os.path.isfile(_p('server', 'mosquitto', 'acl.conf')) and
        os.path.isfile(_p('server', 'sql', 'schema.sql')) and
        os.path.isfile(_p('server', 'laravel-admin', 'app', 'Http', 'Controllers', 'Controller.php')) and
        os.path.isfile(_p('server', 'laravel-admin', 'database', 'seeders', 'KnowledgeSeeder.php')) and
        os.path.isfile(_p('server', 'mock_server.py'))
    )
    all_pass &= check_item('Hạ tầng máy chủ: Mosquitto ACL, MySQL Schema, Laravel Admin & Mock Server', server_ok)

    # 8. Kiểm tra giao diện màn hình biểu cảm Kiosk LCD 7-inch & Web OS
    kiosk_ok = os.path.isfile(_p('web', 'dialogue_1on1.html')) and os.path.isfile(_p('web', 'kiosk.html'))
    all_pass &= check_item('Giao diện Web OS 1:1 & Màn hình Kiosk LCD 7-inch (web/dialogue_1on1.html, web/kiosk.html)', kiosk_ok)

    # 9. Chạy toàn bộ bộ kiểm thử đơn vị logic thuần
    lumi_core_dir = _p('robot', 'src', 'lumi_core')
    if lumi_core_dir not in sys.path:
        sys.path.insert(0, lumi_core_dir)
    suite = unittest.defaultTestLoader.discover(_p('robot', 'src', 'lumi_core', 'test'))
    runner = unittest.TextTestRunner(verbosity=0)
    result = runner.run(suite)
    unit_ok = result.wasSuccessful() and result.testsRun >= 45
    all_pass &= check_item(f'Kiểm thử đơn vị logic thuần lumi_core (Đã chạy: {result.testsRun}, Lỗi: {len(result.errors)}, Thất bại: {len(result.failures)})', unit_ok)

    print('\n====================================================================')
    if all_pass:
        print('🎉 KẾT QUẢ: HỆ THỐNG ROBOT LUMI ĐẠT 100% CÁC HẠNG MỤC KIỂM TRA!')
        print('   Robot sẵn sàng cho việc nạp API key, kết nối phần cứng và vận hành.')
    else:
        print('⚠️ KẾT QUẢ: Một số mục chưa đạt, vui lòng kiểm tra chi tiết ở trên.')
    print('====================================================================')
    return 0 if all_pass else 1


if __name__ == '__main__':
    sys.exit(main())
