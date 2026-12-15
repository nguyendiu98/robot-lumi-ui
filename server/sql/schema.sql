-- Lược đồ tham chiếu cho Robot Lumi (MySQL 8). Khi dùng Laravel, ưu tiên migration; file này để đối chiếu.
CREATE DATABASE IF NOT EXISTS lumi CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE lumi;

CREATE TABLE IF NOT EXISTS robots (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  robot_id      VARCHAR(40)  NOT NULL UNIQUE,
  name          VARCHAR(100) NULL,
  location      VARCHAR(150) NULL,
  online        TINYINT(1)   NOT NULL DEFAULT 0,
  last_state    VARCHAR(40)  NULL,
  last_seen_at  DATETIME     NULL,
  created_at    TIMESTAMP    NULL,
  updated_at    TIMESTAMP    NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS turns (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  turn_uid    VARCHAR(40)  NOT NULL UNIQUE,
  robot_id    VARCHAR(40)  NOT NULL,
  mode        VARCHAR(20)  NOT NULL,
  lang_in     VARCHAR(16)  NULL,
  text_in     TEXT         NULL,
  lang_out    VARCHAR(16)  NULL,
  text_out    TEXT         NULL,
  intent      VARCHAR(64)  NULL,
  kb_ids      JSON         NULL,
  providers   JSON         NULL,
  latency_ms  JSON         NULL,
  created_at  TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  KEY idx_turns_robot (robot_id),
  KEY idx_turns_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS knowledge_items (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  category    VARCHAR(50)  NOT NULL,
  lang        VARCHAR(8)   NOT NULL,
  title       VARCHAR(200) NOT NULL,
  content     TEXT         NOT NULL,
  keywords    VARCHAR(500) NULL,
  is_active   TINYINT(1)   NOT NULL DEFAULT 1,
  created_at  TIMESTAMP    NULL,
  updated_at  TIMESTAMP    NULL,
  KEY idx_kb_category (category),
  KEY idx_kb_lang (lang),
  FULLTEXT KEY ft_kb (title, content, keywords) WITH PARSER ngram
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS telemetry (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  robot_id    VARCHAR(40)  NOT NULL,
  cpu_temp_c  DECIMAL(5,2) NULL,
  cpu_pct     DECIMAL(5,2) NULL,
  ram_pct     DECIMAL(5,2) NULL,
  wifi_dbm    SMALLINT     NULL,
  uptime_s    INT UNSIGNED NULL,
  created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_tel_robot_time (robot_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS events (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  robot_id    VARCHAR(40)  NOT NULL,
  level       VARCHAR(10)  NOT NULL,
  code        VARCHAR(40)  NULL,
  detail      TEXT         NULL,
  created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_ev_robot_time (robot_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Dữ liệu khởi tạo chuẩn Trường Cao đẳng Công nghệ Bách khoa Hà Nội (HPC)
INSERT INTO knowledge_items (category, lang, title, content, keywords, is_active) VALUES
('thu_vien', 'vi', 'Thư viện — giờ mở cửa', 'Thư viện HPC (Tầng 2, Tòa nhà B) mở cửa từ 07:30 đến 17:30, Thứ Hai đến Thứ Bảy.', 'thư viện, giờ, mở cửa, library, hours, hpc', 1);
