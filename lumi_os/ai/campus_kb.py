"""
Cơ sở tri thức chuyên sâu & Bộ kịch bản Sư phạm - Lễ tân Đại học (ROBOT-COMM-AI-V2).
Phục vụ 3 nghiệp vụ nòng cốt của Robot Lumi:
1. Luyện ngoại ngữ đàm thoại chuyên sâu (5 thứ tiếng: Việt, Anh, Nhật, Hàn, Trung).
2. Trợ giảng & Hướng dẫn sinh viên đại học (Học vụ, tín chỉ, học phí, giấy tờ, KTX, thư viện).
3. Lễ tân & Đón tiếp khách quốc tế (Chỉ đường, Wi-Fi, giới thiệu trường, đối ngoại ngoại giao).
"""
import re

# ==============================================================================
# PHẦN 1: CƠ SỞ DỮ LIỆU ĐỊA ĐIỂM & TIỆN ÍCH KHUÔN VIÊN TRƯỜNG (CAMPUS LOCATIONS)
# ==============================================================================
CAMPUS_LOCATIONS = {
    "hoi_truong_a": {
        "name_vi": "Hội trường lớn A (Grand Auditorium A)",
        "location_vi": "Tòa nhà A1, Tầng 1 ngay sau sảnh chính",
        "desc_vi": "Sức chứa 1.000 chỗ ngồi, được trang bị hệ thống âm thanh ánh sáng chuẩn quốc tế. Nơi tổ chức Lễ Khai giảng, Bế giảng và các Hội thảo khoa học quốc tế lớn.",
        "en": "Grand Auditorium A is located on the 1st floor of Building A1, right behind the main lobby. It seats 1,000 guests and hosts major academic conferences and ceremonies.",
        "ja": "大講堂AはA1棟の1階、メインロビーのすぐ後ろにあります。収容人数は1,000名で、国際学術会議や入学式・卒業式が開催されます。",
        "ko": "대강당 A는 A1동 1층 중앙 로비 바로 뒤편에 위치해 있습니다. 1,000석 규모로 주요 국제 학술대회 및 입학/학위수여식이 열립니다.",
        "zh": "A大礼堂位于A1栋一楼正厅后方，可容纳1000人，是举办国际学术会议和大型典礼的重要场所。",
        "nav_goal": {"x": 0.00, "y": 0.00, "yaw": 0.0}
    },
    "phong_hieu_truong": {
        "name_vi": "Ban Giám hiệu & Phòng Hiệu trưởng (President's Executive Office)",
        "location_vi": "Tòa nhà A1, Tầng 2, Phòng A1-205",
        "desc_vi": "Khu vực làm việc của Ban Giám hiệu, Phòng Hợp tác Quốc tế và Văn phòng Hội đồng trường.",
        "en": "The President's Executive Office is at Room A1-205, 2nd floor of Building A1, alongside the International Relations Department.",
        "ja": "総長室・学長室はA1棟2階のA1-205号室にあり、国際交流課も同じフロアにございます。",
        "ko": "총장실 및 대외협력처는 A1동 2층 A1-205호에 위치하고 있습니다.",
        "zh": "校长办公室及国际合作处位于A1栋二楼A1-205室。",
        "nav_goal": {"x": -1.00, "y": 2.50, "yaw": 1.57}
    },
    "phong_dao_tao": {
        "name_vi": "Phòng Quản lý Đào tạo (Office of Academic Affairs)",
        "location_vi": "Tòa nhà A2, Tầng 1, Khu Một cửa (A2-102)",
        "desc_vi": "Tiếp nhận và giải quyết mọi thủ tục học vụ: đăng ký môn học, chuyển lớp, bảng điểm, hoãn thi, phúc khảo và cấp phát văn bằng chứng chỉ.",
        "en": "The Office of Academic Affairs is located at Room A2-102, 1st floor of Building A2. They handle course registrations, transcripts, exam schedules, and academic certificates.",
        "ja": "教務課（教務部）はA2棟1階のA2-102室です。履修登録、成績証明書、試験日程、学位授与の手続き窓口となっています。",
        "ko": "교무처(학사지원팀)는 A2동 1층 A2-102호 원스톱 서비스 센터에 있습니다. 수강신청, 성적증명서, 시험 일정 등을 담당합니다.",
        "zh": "教务处位于A2栋一楼A2-102一站式服务大厅，负责选课、成绩单、考试安排及学位证书事宜。",
        "nav_goal": {"x": -2.00, "y": 2.00, "yaw": -1.57}
    },
    "phong_ctsv": {
        "name_vi": "Phòng Công tác Sinh viên (Student Affairs Office)",
        "location_vi": "Tòa nhà A2, Tầng 2, Phòng A2-208",
        "desc_vi": "Quản lý điểm rèn luyện, học bổng khuyến khích học tập, miễn giảm học phí, xác nhận sinh viên tạm hoãn nghĩa vụ quân sự và bảo hiểm y tế.",
        "en": "The Student Affairs Office is at Room A2-208, 2nd floor of Building A2. They assist students with scholarships, tuition reductions, health insurance, and student status verification.",
        "ja": "学生支援課（学生部）はA2棟2階のA2-208室にあります。奨学金、学費減免、学生証発行、学生生活相談を担当しています。",
        "ko": "학생지원처는 A2동 2층 A2-208호에 위치해 있으며 장학금, 학비 감면, 학생증 발급 및 학생 복지를 총괄합니다.",
        "zh": "学生处位于A2栋二楼A2-208室，主管奖学金、助学金减免、学生证办理及日常事务。",
        "nav_goal": {"x": -1.50, "y": -1.80, "yaw": -1.57}
    },
    "thu_vien": {
        "name_vi": "Trung tâm Thông tin Thư viện (University Central Library)",
        "location_vi": "Tòa nhà Thư viện trung tâm (Khối nhà T)",
        "desc_vi": "Mở cửa từ 7:30 đến 21:30 hàng ngày. Tầng 1 có phòng đọc và không gian tự học 24/7. Hệ thống mượn trả sách tự động qua thẻ sinh viên RFID, trang bị hơn 100.000 đầu sách và cơ sở dữ liệu số IEEE, Springer, ScienceDirect.",
        "en": "The Central Library is in Building T, open daily from 7:30 AM to 9:30 PM, with a 24/7 study zone on the ground floor. It provides RFID automated borrowing and global digital databases.",
        "ja": "中央図書館はT棟にあり、毎日7:30から21:30まで開館しています。1階には24時間利用可能な自習室があり、電子ジャーナルデータベースも完備しています。",
        "ko": "중앙도서관은 T동에 위치하며 매일 오전 7:30부터 밤 9:30까지 운영됩니다. 1층에 24시간 열람실이 마련되어 있으며 글로벌 전자저널을 지원합니다.",
        "zh": "中央图书馆位于T栋，开放时间为每日7:30至21:30。一楼设有24小时自主研习区，拥有海量电子数据库及全自动借还书系统。",
        "nav_goal": {"x": 1.50, "y": 1.20, "yaw": 0.0}
    },
    "ky_tuc_xa": {
        "name_vi": "Khu Ký túc xá Sinh viên (Student Dormitory Complex)",
        "location_vi": "Khuôn viên phía Đông, gồm 3 tòa nhà KTX B1, B2, B3",
        "desc_vi": "Sức chứa hơn 3.500 chỗ ở. Phòng ở khép kín có điều hòa nhiệt độ, bình nóng lạnh, mạng Wi-Fi và thẻ từ an ninh. Cổng KTX mở cửa từ 5:30 đến 23:00 hàng ngày.",
        "en": "The Student Dormitory Complex is located in the East Campus (Buildings B1, B2, B3). Rooms feature air conditioning, hot water, and keycard security. Curfew is at 11:00 PM.",
        "ja": "学生寮エリアは東キャンパス（B1, B2, B3棟）にあります。全室エアコン、温水器、セキュリティカードロック完備で、門限は23:00です。",
        "ko": "학생 기숙사 단지는 동편 캠퍼스(B1, B2, B3동)에 위치합니다. 에어컨, 온수기, 카드키 보안 시스템을 갖추고 있으며 통금 시간은 23:00입니다.",
        "zh": "学生宿舍区位于东区（B1、B2、B3栋），配备独立卫浴、空调、热水器及门禁系统，晚间23:00实行门禁管理。",
        "nav_goal": {"x": -3.00, "y": -1.00, "yaw": 3.14}
    },
    "nha_khach_chuyen_gia": {
        "name_vi": "Nhà khách Chuyên gia Quốc tế (International Guest House)",
        "location_vi": "Tòa nhà C1, Khuôn viên Quốc tế yên tĩnh",
        "desc_vi": "Khu nghỉ ngơi tiêu chuẩn khách sạn dành riêng cho các giáo sư, học giả thỉnh giảng và các đoàn khách quốc tế. Lễ tân phục vụ 24/7.",
        "en": "The International Guest House is situated in Building C1, offering hotel-standard accommodations and 24/7 concierge services for visiting professors and delegates.",
        "ja": "外国人招聘研究者宿泊施設（国際ゲストハウス）はC1棟にあり、来校する客員教授や海外使節団のためのホテル基準の設備と24時間フロントを備えています。",
        "ko": "국제 게스트하우스는 C1동에 위치하며, 방문 교수진 및 외빈들을 위한 호텔식 숙소 및 24시간 프런트 서비스를 제공합니다.",
        "zh": "国际专家招待所位于C1栋，为到访的外籍教授和外宾团组提供星级客房及24小时全天候前台服务。",
        "nav_goal": {"x": 2.00, "y": 2.50, "yaw": 1.57}
    },
    "nha_an_canteen": {
        "name_vi": "Nhà ăn Sinh viên & Canteen (Food Court & Cafeteria)",
        "location_vi": "Cạnh Ký túc xá B2 và Sân vận động",
        "desc_vi": "Phục vụ bữa sáng, trưa, tối từ 6:30 đến 20:30. Thực đơn phong phú đảm bảo vệ sinh an toàn thực phẩm, có khu ẩm thực chay và quầy cà phê tự phục vụ.",
        "en": "The Campus Cafeteria and Food Court is adjacent to Dormitory B2, open 6:30 AM to 8:30 PM with diverse dietary options, including vegetarian choices and coffee shops.",
        "ja": "学食・カフェテリアは学生寮B2棟の隣にあり、6:30から20:30まで営業しています。豊富なメニュー、ベジタリアンコーナー、カフェが揃っています。",
        "ko": "학생식당 및 카페테리아는 기숙사 B2동 옆에 있으며 6:30부터 20:30까지 운영됩니다. 다양한 식단과 채식 코너, 카페가 구비되어 있습니다.",
        "zh": "学生餐厅与咖啡厅位于B2宿舍旁，营业时间为6:30至20:30，提供中西简餐、清真素食及自选饮品。",
        "nav_goal": {"x": 2.50, "y": -2.00, "yaw": -1.57}
    },
    "phong_y_te": {
        "name_vi": "Trạm Y tế Học đường (Campus Health & First Aid Clinic)",
        "location_vi": "Tòa nhà B1, Tầng 1, Phòng B1-104",
        "desc_vi": "Trực cấp cứu và chăm sóc sức khỏe ban đầu 24/7. Hỗ trợ khám chữa bệnh, cấp phát thuốc miễn phí theo danh mục Bảo hiểm Y tế sinh viên.",
        "en": "The Campus Health Clinic is located at Room B1-104, 1st floor of Building B1. Medical staff provide 24/7 first aid and primary healthcare support.",
        "ja": "保健センター（医務室）はB1棟1階のB1-104室にあります。24時間の応急処置体制と学生健康保険に基づく診療を提供しています。",
        "ko": "교내 보건진료소는 B1동 1층 B1-104호에 있으며, 24시간 응급처치와 건강보험 연계 진료 서비스를 지원합니다.",
        "zh": "校医院医务室位于B1栋一楼B1-104室，提供24小时紧急急救及大学生医保日常诊疗取药服务。",
        "nav_goal": {"x": -1.00, "y": -2.20, "yaw": 0.0}
    },
    "phong_lab_ai": {
        "name_vi": "Trung tâm Sáng tạo AI & Robotics (AI Innovation Hub)",
        "location_vi": "Tòa nhà Công nghệ cao C2, Tầng 3 (Phòng C2-302)",
        "desc_vi": "Nơi nghiên cứu, chế tạo và thử nghiệm các robot tương tác thông minh như Robot Lumi. Trang bị hệ thống điện toán GPU NVIDIA, cánh tay robot và cảm biến LiDAR/ROS 2.",
        "en": "The AI & Robotics Innovation Hub is at Room C2-302, 3rd floor of Building C2, housing advanced NVIDIA GPU clusters, robot arms, and ROS 2 testbeds.",
        "ja": "AI・ロボティクス研究センターはC2棟3階のC2-302室にあり、Lumiロボットの研究開発やNVIDIA GPUクラスター、ROS 2実験設備を備えています。",
        "ko": "AI 로보틱스 혁신센터는 C2동 3층 C2-302호에 있으며, 루미 로봇 연구개발 및 최첨단 GPU 컴퓨팅, ROS 2 테스트베드를 구축하고 있습니다.",
        "zh": "人工智能与机器人创新中心位于C2栋三楼C2-302室，配备高性能GPU集群、机械臂及ROS 2智能机器人研发实验平台。",
        "nav_goal": {"x": 3.00, "y": 1.50, "yaw": 1.57}
    },
    "bai_do_xe": {
        "name_vi": "Nhà xe & Bãi đỗ xe Sinh viên (Campus Parking Zone)",
        "location_vi": "Cổng Tây, cạnh Tòa A1 và khu KTX B1",
        "desc_vi": "Hệ thống giữ xe thông minh quẹt thẻ từ và nhận diện biển số tự động, phục vụ từ 6:00 đến 22:30 hàng ngày.",
        "en": "The Smart Campus Parking Zone is located near the West Gate next to Building A1 and Dormitory B1, open 6:00 AM to 10:30 PM with automated RFID access.",
        "ja": "学生用スマート駐輪・駐車場は西門近く、A1棟とB1寮の隣にあり、毎日6:00から22:30まで利用可能です。",
        "ko": "스마트 캠퍼스 주차장은 서문 인근 A1동과 B1 기숙사 옆에 위치하며 매일 06:00부터 22:30까지 운영됩니다.",
        "zh": "校园智能停车场位于西门附近A1栋与B1宿舍旁，开放时间为每日6:00至22:30。",
        "nav_goal": {"x": -3.20, "y": 1.80, "yaw": 3.14}
    },
    "san_van_dong": {
        "name_vi": "Khu Liên hợp Thể thao & Sân vận động (Campus Sports Complex)",
        "location_vi": "Khuôn viên phía Nam, cạnh Nhà ăn Canteen và KTX B2",
        "desc_vi": "Gồm sân bóng đá cỏ nhân tạo, sân bóng rổ, nhà thi đấu đa năng và phòng tập thể hình phục vụ sinh viên từ 5:30 đến 21:00.",
        "en": "The Campus Sports Complex is in the South Campus next to the Cafeteria, featuring football pitches, basketball courts, and an indoor gym open 5:30 AM to 9:00 PM.",
        "ja": "総合スポーツ施設・運動場は南キャンパス、学食の隣にあり、サッカー場、バスケットコート、体育館を5:30から21:00まで開放しています。",
        "ko": "교내 종합 스포츠 단지는 남측 캠퍼스 학생식당 옆에 있으며 축구장, 농구장, 실내 체육관을 05:30~21:00에 이용할 수 있습니다.",
        "zh": "校园综合体育场馆位于南区食堂旁，配备足球场、篮球场和综合体育馆，开放时间为5:30至21:00。",
        "nav_goal": {"x": 2.80, "y": -2.80, "yaw": -1.57}
    },
    "cay_atm": {
        "name_vi": "Khu vực Cây ATM & Giao dịch Ngân hàng (Campus ATM Zone)",
        "location_vi": "Tầng 1 Tòa A1 (bên phải Sảnh Chính) và cổng KTX B1",
        "desc_vi": "Trang bị cây ATM đa ngân hàng hoạt động 24/7 (Vietcombank, BIDV, VietinBank, Agribank) hỗ trợ sinh viên rút tiền và thanh toán học phí.",
        "en": "24/7 multi-bank ATMs are available on the 1st floor of Building A1 (right of the main lobby) and at the Dormitory B1 gate.",
        "ja": "24時間稼働のATMコーナーはA1棟1階メインロビー右側およびB1寮の入口に設置されています。",
        "ko": "24시간 운영되는 교내 ATM 기기는 A1동 1층 로비 우측과 B1 기숙사 입구에 설치되어 있습니다.",
        "zh": "24小时多银行ATM自助终端位于A1栋一楼大厅右侧及B1宿舍大门旁。",
        "nav_goal": {"x": 0.40, "y": -0.50, "yaw": 0.0}
    }
}

def get_location_nav_goal(loc_key: str):
    """Lấy tọa độ bản đồ mục tiêu (x, y, yaw) của địa điểm trường học để gửi sang Nav2."""
    loc = CAMPUS_LOCATIONS.get(loc_key)
    if loc and "nav_goal" in loc:
        return loc["nav_goal"]
    return None

# PHẦN 2: HƯỚNG DẪN HỌC VỤ & SINH VIÊN (STUDENT AFFAIRS & ACADEMIC ADVISORY)
# ==============================================================================
STUDENT_AFFAIRS_GUIDES = {
    "dang_ky_tin_chi": (
        "Về thủ tục Đăng ký tín chỉ và rút học phần: Bạn đăng nhập vào Cổng thông tin đào tạo (portal.university.edu.vn). "
        "Mỗi kỳ có 3 đợt đăng ký: Đợt 1 (Đăng ký theo kế hoạch lớp chuẩn), Đợt 2 (Đăng ký học vượt, học ghép, cải thiện điểm), "
        "và Đợt 3 (Hiệu chỉnh, hủy bớt môn hoặc xin rút học phần). Thời hạn nộp đơn xin rút bớt học phần hợp lệ là trước tuần thứ 2 "
        "của học kỳ để không ảnh hưởng đến điểm GPA nhé!"
    ),
    "hoc_phi": (
        "Về Học phí và Học bổng: Học phí được nộp trực tuyến qua cổng thanh toán VNPAY, Viettel Money hoặc chuyển khoản ngân hàng theo đúng Cú pháp [MãSV_HọTên]. "
        "Hạn nộp thường vào tuần thứ 4 của học kỳ. Nếu thuộc diện chính sách, bạn nộp hồ sơ xin Miễn giảm học phí tại Phòng CTSV (A2-208) trong 2 tuần đầu kỳ. "
        "Nhà trường luôn xét duyệt Học bổng khuyến khích học tập (loại Xuất sắc, Giỏi, Khá) tự động dựa trên kết quả rèn luyện và GPA mỗi kỳ!"
    ),
    "giay_to_thu_tuc": (
        "Về việc cấp Giấy chứng nhận và Thủ tục hành chính: Bạn không cần phải xếp hàng trực tiếp đâu! Hãy vào app sinh viên hoặc web portal, "
        "chọn mục 'Đăng ký dịch vụ một cửa'. Bạn có thể yêu cầu: Giấy chứng nhận sinh viên tạm hoãn nghĩa vụ quân sự, Bảng điểm học tập, "
        "Giấy vay vốn ngân hàng, hoặc cấp lại Thẻ sinh viên. Bản điện tử có chữ ký số sẽ gửi qua email trong 4 giờ, hoặc bạn có thể nhận bản cứng tại phòng A2-102 sau 24 giờ."
    ),
    "chuan_dau_ra": (
        "Về Chuẩn đầu ra Ngoại ngữ & Tin học để xét tốt nghiệp: "
        "- Khối ngành Kỹ thuật / Công nghệ: Yêu cầu chứng chỉ quốc tế TOEIC 600+ (hoặc IELTS 5.5+) và MOS Expert. "
        "- Khối ngành Ngôn ngữ & Kinh tế: Yêu cầu TOEIC 750+, IELTS 6.5+, hoặc Topik cấp 4 (tiếng Hàn), JLPT N2 (tiếng Nhật), HSK cấp 5 (tiếng Trung). "
        "Bạn cần nộp chứng chỉ để đối soát trước đợt xét tốt nghiệp ít nhất 30 ngày nhé!"
    ),
    "lich_thi_hoc_lai": (
        "Về Lịch thi và Quy chế thi cử: Lịch thi chính thức sẽ được công bố trên portal trước kỳ thi 3 tuần. "
        "Khi đi thi, bạn bắt buộc phải mang Thẻ sinh viên hoặc CCCD gắn chip. Nếu điểm thi dưới 4.0 (thang 10), học phần sẽ bị điểm F và bạn phải đăng ký học lại "
        "ở học kỳ phụ hoặc kỳ tiếp theo. Tuyệt đối không mang điện thoại vào phòng thi kẻo bị đình chỉ thi nhé!"
    ),
    "diem_ren_luyen": (
        "Về Điểm rèn luyện sinh viên: Đánh giá dựa trên 5 tiêu chí: Ý thức học tập, Chấp hành nội quy, Hoạt động đoàn thể tình nguyện, "
        "Ý thức cộng đồng và Khen thưởng đặc biệt. Điểm rèn luyện từ 80 trở lên xếp loại Tốt, từ 90 trở lên xếp loại Xuất sắc — đây là điều kiện tiên quyết "
        "để được xét học bổng khuyến khích và xét danh hiệu Sinh viên 5 Tốt đấy!"
    )
}

# ==============================================================================
# PHẦN 3: LỄ TÂN & ĐÓN TIẾP KHÁCH QUỐC TẾ (INTERNATIONAL GUEST CONCIERGE)
# ==============================================================================
INTERNATIONAL_CONCIERGE = {
    "wifi_info": {
        "vi": "Mạng Wi-Fi dành riêng cho khách trong khuôn viên là 'Campus_Guest_Free'. Quý khách chỉ cần chọn mạng, trình duyệt sẽ tự động hiện trang chào đón và nhấn 'Connect' để sử dụng Internet tốc độ cao không cần mật khẩu.",
        "en": "The complimentary guest Wi-Fi network across campus is 'Campus_Guest_Free'. Simply select the network, and the portal page will automatically open. Click 'Connect' for instant high-speed Internet access with no password required.",
        "ja": "学内共通の無料ゲスト用Wi-Fiは「Campus_Guest_Free」です。ネットワークを選択するとブラウザに接続画面が表示されますので、「Connect」を押すだけでパスワード不要で高速インターネットをご利用いただけます。",
        "ko": "교내 방문객 전용 무료 와이파이는 'Campus_Guest_Free'입니다. 와이파이를 선택하시면 로그인 안내 창이 자동으로 열리며, 'Connect' 버튼을 누르시면 비밀번호 없이 고속 인터넷을 이용하실 수 있습니다.",
        "zh": "校园免费访客Wi-Fi名称为“Campus_Guest_Free”。连接后将自动弹出欢迎认证页面，点击“Connect”即可畅享高速网络，无需输入密码。"
    },
    "vip_greeting": {
        "vi": "Kính chào Quý khách và Quý Đại biểu đã đến thăm và làm việc tại trường Đại học của chúng tôi! Tôi là Robot Lumi, trợ giảng và lễ tân thông minh. Rất hân hạnh được hỗ trợ Quý khách trong suốt chuyến công tác.",
        "en": "A warm welcome to our esteemed guests and international delegates visiting our University! I am Robot Lumi, your AI campus guide and receptionist. It is my utmost honor to assist you during your stay.",
        "ja": "本学へご来校いただき、誠にありがとうございます。心より歓迎申し上げます。私はAI案内ロボットのLumi（ルミ）と申します。滞在中のご案内はどうぞ私にお任せください。",
        "ko": "저희 대학교를 찾아주신 귀빈 여러분을 진심으로 환영합니다! 저는 AI 캠퍼스 도슨트 로봇 루미입니다. 방문하시는 동안 최선을 다해 안내해 드리겠습니다.",
        "zh": "热烈欢迎各位尊贵的来宾和国际代表团莅临我校参观交流！我是智能迎宾机器人Lumi。非常荣幸能为您在此期间提供全方位的指引与协助。"
    },
    "campus_overview": {
        "vi": "Trường chúng tôi là một trong những trung tâm đào tạo và nghiên cứu khoa học công nghệ hàng đầu, với hơn 30.000 sinh viên, 12 khoa viện trọng điểm và mạng lưới hợp tác với hơn 150 trường đại học tại Mỹ, Nhật Bản, Hàn Quốc, Châu Âu.",
        "en": "Our University is a premier higher education and technological research institution, home to over 30,000 students across 12 faculties, partnered with more than 150 prestigious universities across the USA, Japan, South Korea, and Europe.",
        "ja": "本学は国内外をリードする総合高等教育・研究機関であり、12の学部・大学院、3万人以上の学生が在籍しています。世界各国の150以上の大学と学術交流・学生交換協定を結んでいます。",
        "ko": "저희 대학교는 12개 단과대학과 3만여 명의 학생이 소속된 최고 수준의 연구중심 대학으로, 미국, 일본, 유럽 등 전 세계 150여 개 유수 대학과 활발한 국제 교류 프로그램을 운영하고 있습니다.",
        "zh": "我校是享有盛誉的高水平综合性研究型大学，下设12个重点学院，在校生达3万余人，与美、日、韩及欧洲等全球150余所知名高校建立了深度学术合作与交换项目。"
    }
}

# ==============================================================================
# PHẦN 4: CHƯƠNG TRÌNH HUẤN LUYỆN NGOẠI NGỮ CHUYÊN SÂU (INTENSIVE LANGUAGE DRILLS)
# ==============================================================================
LANGUAGE_CURRICULUM = {
    "vi": {
        "topics": ["L/N và dấu thanh", "Thuyết trình tự tin", "Giao tiếp học đường"],
        "drills": {
            "l_n": "Luyện âm L và N: 'Nói năng lưu loát, làm lụng siêng năng'. Khi phát âm 'N', áp sát lưỡi lên vòm miệng trên để hơi thoát qua mũi. Khi phát âm 'L', uốn cong đầu lưỡi và bật luồng hơi ra hai bên mép.",
            "hoi_nga": "Luyện dấu Hỏi và Ngã: 'Vẽ tranh, nghĩ ngợi, bão táp' (ngã - nhấn giọng cao và gãy nhẹ) khác với 'Hỏi thăm, cởi mở, nhỏ bé' (hỏi - lượn xuống rồi vút nhẹ lên)."
        }
    },
    "en": {
        "topics": ["Phonetic /θ/ & /ð/", "Word Stress", "Campus Presentation", "Airport & Café Roleplay"],
        "drills": {
            "th_sound": "Mastering /θ/ and /ð/: Place the tip of your tongue lightly between your upper and lower teeth. Gently blow air out. Say with me: 'Think', 'Thank you', 'Through', 'Together'!",
            "roleplay_cafe": "Let's roleplay at the Campus Café! I am the barista. 'Hello! Welcome to Lumi Café. What can I get started for you today?'"
        }
    },
    "ko": {
        "topics": ["Nguyên âm & Phụ âm Hangul", "Kính ngữ 존댓말", "Giao tiếp Campus", "Phỏng vấn du học"],
        "drills": {
            "tense_consonants": "Luyện phụ âm căng (된소리): ㄲ, ㄸ, ㅃ, ㅆ, ㅉ. Không bật hơi mạnh mà gồng nhẹ cổ họng để tạo âm thanh chắc, nén hơi. Cùng đọc với mình: '빵' (bbang), '딸기' (ttalgi), '꽃' (kkot)!",
            "honorifics": "Luyện kính ngữ trang trọng (합쇼체): Hãy biến câu '밥을 먹다' sang kính ngữ trang trọng nhé: '식사를 하셨습니까?' hoặc '식사 맛있게 하세요!'"
        }
    },
    "ja": {
        "topics": ["Âm ngắt 促音", "Trường âm 長音", "Kính ngữ 敬語", "Hỏi đường & Giao tiếp"],
        "drills": {
            "sokuon": "Luyện âm ngắt (促音 っ): Nhớ rằng âm ngắt chiếm đúng 1 phách dừng (mora). Ví dụ: 'きって' (kitte - tem thư) dừng 1 nhịp, khác với 'きて' (kite - đến đây). Cùng đọc ngắt nhịp dứt khoát nhé: 'ちょっと まって ください'!",
            "keigo": "Luyện kính ngữ giao tiếp: Thay vì nói 'しりません', trong môi trường đại học và đối ngoại, chúng ta nên nói: 'わかりかねます' hoặc 'ぞんじあげません'."
        }
    },
    "zh": {
        "topics": ["4 Thanh điệu 四声", "Âm uốn lưỡi zh/ch/sh", "Giao tiếp lớp học", "Đàm phán"],
        "drills": {
            "four_tones": "Luyện 4 thanh điệu chuẩn Bắc Kinh với nguyên âm 'a': Thanh 1 cao bằng (mā), Thanh 2 đi lên (má), Thanh 3 hạ xuống rồi lên (mǎ), Thanh 4 dứt khoát từ trên xuống (mà)!",
            "retroflex": "Luyện âm đầu lưỡi cong zh, ch, sh: Cong nhẹ đầu lưỡi chạm vào phần trước của ngạc cứng. Cùng đọc bài vè nổi tiếng: '四是四，十是十，十四是十四，四十是四十' (Sì shì sì, shí shì shí)!"
        }
    }
}
