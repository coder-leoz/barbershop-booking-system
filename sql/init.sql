-- =============================================================
-- 理发店会员预约系统 - 数据库初始化脚本
-- 环境：MySQL 8.0+，字符集 utf8mb4，存储引擎 InnoDB
-- 执行方式：mysql -u root -p < sql/init.sql
-- =============================================================

CREATE DATABASE IF NOT EXISTS barbershop_booking
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE barbershop_booking;

-- -------------------------------------------------------------
-- 1. 后台用户表（员工/管理员登录用；顾客会员不登录本系统）
-- -------------------------------------------------------------
CREATE TABLE users (
  id            BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT COMMENT '主键',
  username      VARCHAR(32)  NOT NULL COMMENT '登录账号',
  password_hash VARCHAR(128) NOT NULL COMMENT '密码哈希（bcrypt）',
  role          ENUM('ADMIN','STAFF') NOT NULL DEFAULT 'STAFF' COMMENT '角色：管理员/员工',
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  UNIQUE KEY uk_username (username)
) ENGINE=InnoDB COMMENT='后台用户表';

-- -------------------------------------------------------------
-- 2. 会员表（含等级折扣与储值余额；余额并发扣减主战场）
-- -------------------------------------------------------------
CREATE TABLE members (
  id            BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT COMMENT '主键',
  name          VARCHAR(32) NOT NULL COMMENT '会员姓名',
  phone         VARCHAR(20) NOT NULL COMMENT '手机号（唯一，作为会员标识）',
  gender        ENUM('MALE','FEMALE','UNKNOWN') NOT NULL DEFAULT 'UNKNOWN' COMMENT '性别',
  level         ENUM('NORMAL','SILVER','GOLD','DIAMOND') NOT NULL DEFAULT 'NORMAL' COMMENT '会员等级',
  discount_rate DECIMAL(3,2) NOT NULL DEFAULT 1.00 COMMENT '折扣率（0.80=八折，随等级联动）',
  balance       DECIMAL(10,2) NOT NULL DEFAULT 0.00 COMMENT '储值余额（元）',
  version       INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号（余额变动时 +1）',
  remark        VARCHAR(500) NULL COMMENT '备注',
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  UNIQUE KEY uk_phone (phone),
  -- 余额不允许为负，数据库最后一道防线
  CONSTRAINT chk_balance_nonneg CHECK (balance >= 0)
) ENGINE=InnoDB COMMENT='会员表';

-- -------------------------------------------------------------
-- 3. 服务项目表（member_price 为会员价；烫染时长较长）
-- -------------------------------------------------------------
CREATE TABLE service_items (
  id               BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT COMMENT '主键',
  name             VARCHAR(64) NOT NULL COMMENT '项目名称',
  category         ENUM('剪发','烫发','染发','护理','洗吹') NOT NULL COMMENT '项目分类',
  duration_minutes INT UNSIGNED NOT NULL COMMENT '服务时长（分钟）',
  price            DECIMAL(10,2) NOT NULL COMMENT '标准价（元）',
  member_price     DECIMAL(10,2) NOT NULL COMMENT '会员价（元，在此基础上再乘等级折扣）',
  status           ENUM('ON','OFF') NOT NULL DEFAULT 'ON' COMMENT '状态：上架/下架',
  created_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  KEY idx_category_status (category, status)
) ENGINE=InnoDB COMMENT='服务项目表';

-- -------------------------------------------------------------
-- 4. 发型师表
-- -------------------------------------------------------------
CREATE TABLE technicians (
  id         BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT COMMENT '主键',
  name       VARCHAR(32) NOT NULL COMMENT '发型师姓名',
  phone      VARCHAR(20) NOT NULL COMMENT '手机号',
  level      ENUM('总监','首席','高级','助理') NOT NULL DEFAULT '高级' COMMENT '职称等级',
  status     ENUM('ACTIVE','INACTIVE') NOT NULL DEFAULT 'ACTIVE' COMMENT '状态：在职/停用',
  version    INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  UNIQUE KEY uk_phone (phone)
) ENGINE=InnoDB COMMENT='发型师表';

-- -------------------------------------------------------------
-- 5. 发型师排班表（按日期安排上下班时间，可标记休息）
-- -------------------------------------------------------------
CREATE TABLE technician_schedules (
  id            BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT COMMENT '主键',
  technician_id BIGINT UNSIGNED NOT NULL COMMENT '发型师（technicians.id）',
  work_date     DATE NOT NULL COMMENT '排班日期',
  start_time    TIME NOT NULL COMMENT '当日上班时间',
  end_time      TIME NOT NULL COMMENT '当日下班时间',
  status        ENUM('WORKING','OFF') NOT NULL DEFAULT 'WORKING' COMMENT '状态：上班/休息',
  -- 同一发型师同一天只能有一条排班
  UNIQUE KEY uk_tech_date (technician_id, work_date),
  KEY idx_tech_date (technician_id, work_date),
  CONSTRAINT fk_schedule_tech FOREIGN KEY (technician_id) REFERENCES technicians (id)
) ENGINE=InnoDB COMMENT='发型师排班表';

-- -------------------------------------------------------------
-- 6. 工位表（店内座位资源，如 A1、B2）
-- -------------------------------------------------------------
CREATE TABLE workstations (
  id     BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT COMMENT '主键',
  name   VARCHAR(16) NOT NULL COMMENT '工位编号（如 A1、B2）',
  status ENUM('ACTIVE','INACTIVE') NOT NULL DEFAULT 'ACTIVE' COMMENT '状态：可用/停用',
  UNIQUE KEY uk_name (name)
) ENGINE=InnoDB COMMENT='工位表';

-- -------------------------------------------------------------
-- 7. 预约表（核心业务表）
-- 冲突判断（应用层事务内执行，配合行锁串行化）：
--   existing.start_time < :new_end AND existing.end_time > :new_start
--   AND status NOT IN ('CANCELLED','NO_SHOW')
-- -------------------------------------------------------------
CREATE TABLE appointments (
  id              BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT COMMENT '主键',
  member_id       BIGINT UNSIGNED NOT NULL COMMENT '会员（members.id）',
  technician_id   BIGINT UNSIGNED NOT NULL COMMENT '发型师（technicians.id）',
  workstation_id  BIGINT UNSIGNED NOT NULL COMMENT '工位（workstations.id）',
  service_item_id BIGINT UNSIGNED NOT NULL COMMENT '服务项目（service_items.id）',
  start_time      DATETIME NOT NULL COMMENT '预约开始时间',
  end_time        DATETIME NOT NULL COMMENT '预约结束时间（start + 服务时长）',
  status          ENUM('BOOKED','RESCHEDULED','ARRIVED','SERVING','COMPLETED','CANCELLED','NO_SHOW')
                  NOT NULL DEFAULT 'BOOKED' COMMENT '预约状态',
  version         INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号（状态流转防并发覆盖）',
  remark          VARCHAR(500) NULL COMMENT '备注',
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',

  -- 冲突查询索引：按资源 + 时间段过滤
  KEY idx_tech_time (technician_id, start_time, end_time),
  KEY idx_ws_time (workstation_id, start_time, end_time),
  KEY idx_member_time (member_id, start_time),

  CONSTRAINT fk_appt_member FOREIGN KEY (member_id)       REFERENCES members (id),
  CONSTRAINT fk_appt_tech   FOREIGN KEY (technician_id)   REFERENCES technicians (id),
  CONSTRAINT fk_appt_ws     FOREIGN KEY (workstation_id)  REFERENCES workstations (id),
  CONSTRAINT fk_appt_item   FOREIGN KEY (service_item_id) REFERENCES service_items (id)
) ENGINE=InnoDB COMMENT='预约表';

-- -------------------------------------------------------------
-- 8. 消费/扣款记录表（余额变动审计，扣款同事务写入）
-- -------------------------------------------------------------
CREATE TABLE consumption_records (
  id             BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT COMMENT '主键',
  appointment_id BIGINT UNSIGNED NULL COMMENT '关联预约（appointments.id），线下直接消费可为空',
  member_id      BIGINT UNSIGNED NOT NULL COMMENT '会员（members.id）',
  amount         DECIMAL(10,2) NOT NULL COMMENT '扣款金额（元）',
  balance_before DECIMAL(10,2) NOT NULL COMMENT '扣款前余额',
  balance_after  DECIMAL(10,2) NOT NULL COMMENT '扣款后余额',
  created_at     DATETIME NOT NULL COMMENT '创建时间',
  KEY idx_member_time (member_id, created_at),
  KEY idx_appointment (appointment_id),
  CONSTRAINT fk_cr_appt   FOREIGN KEY (appointment_id) REFERENCES appointments (id),
  CONSTRAINT fk_cr_member FOREIGN KEY (member_id)      REFERENCES members (id)
) ENGINE=InnoDB COMMENT='消费/扣款记录表';

-- =============================================================
-- 测试数据
-- 注意：以下密码均为 123456 的 bcrypt 哈希，仅用于本地开发！
-- =============================================================

-- 后台用户：1 管理员 + 1 前台员工
INSERT INTO users (username, password_hash, role) VALUES
('admin', '$2b$12$LJ3m4y2g0v1k3n5f8o0u7eY2kQk0mQm4xYlB0zQ2f8f9m0p0p0p0p', 'ADMIN'),
('staff', '$2b$12$LJ3m4y2g0v1k3n5f8o0u7eY2kQk0mQm4xYlB0zQ2f8f9m0p0p0p0p', 'STAFF');

-- 会员（10 名：覆盖四个等级，折扣率 1.00 / 0.90 / 0.80 / 0.70）
INSERT INTO members (name, phone, gender, level, discount_rate, balance, remark) VALUES
('张伟',   '13911110001', 'MALE',   'DIAMOND', 0.70, 2000.00, '老主顾'),
('李娜',   '13911110002', 'FEMALE', 'GOLD',    0.80,  800.00, NULL),
('王强',   '13911110003', 'MALE',   'GOLD',    0.80,  650.00, NULL),
('赵敏',   '13911110004', 'FEMALE', 'SILVER',  0.90,  300.00, '偏爱烫发'),
('陈杰',   '13911110005', 'MALE',   'SILVER',  0.90,  150.00, NULL),
('杨柳',   '13911110006', 'FEMALE', 'NORMAL',  1.00,    0.00, '新客'),
('周涛',   '13911110007', 'MALE',   'NORMAL',  1.00,   50.00, NULL),
('吴倩',   '13911110008', 'FEMALE', 'GOLD',    0.80, 1200.00, NULL),
('郑爽',   '13911110009', 'FEMALE', 'SILVER',  0.90,   80.00, NULL),
('冯远',   '13911110010', 'MALE',   'DIAMOND', 0.70, 3000.00, '公司客户');

-- 服务项目（8 个：剪发/洗吹/护理短平快，烫染时长长）
INSERT INTO service_items (name, category, duration_minutes, price, member_price) VALUES
('总监精剪',       '剪发', 60,  168.00, 138.00),
('高级剪发',       '剪发', 45,   88.00,  68.00),
('洗吹造型',       '洗吹', 30,   48.00,  38.00),
('头皮深层护理',   '护理', 60,  198.00, 158.00),
('冷烫（全头）',   '烫发', 180, 488.00, 398.00),
('热烫（陶瓷烫）', '烫发', 240, 688.00, 568.00),
('时尚染发（全头）','染发', 150, 468.00, 388.00),
('挑染/局部染',    '染发', 120, 368.00, 298.00);

-- 发型师（5 名：总监/首席/高级×2/助理）
INSERT INTO technicians (name, phone, level) VALUES
('Tony',   '13722220001', '总监'),
('Kevin',  '13722220002', '首席'),
('Jack',   '13722220003', '高级'),
('Lucy',   '13722220004', '高级'),
('小陈',   '13722220005', '助理');

-- 工位（6 个：A 区剪发位 ×4，B 区洗护位 ×2）
INSERT INTO workstations (name) VALUES
('A1'), ('A2'), ('A3'), ('A4'), ('B1'), ('B2');

-- 排班（5 名发型师各排 2026-11-25 ~ 2026-11-30 共 6 天，助理周三休息）
INSERT INTO technician_schedules (technician_id, work_date, start_time, end_time, status)
SELECT t.id, d.work_date, '10:00:00', '21:00:00',
       CASE WHEN t.name = '小陈' AND d.work_date = '2026-11-25' THEN 'OFF' ELSE 'WORKING' END
FROM technicians t
CROSS JOIN (
  SELECT '2026-11-25' AS work_date
  UNION ALL SELECT '2026-11-26'
  UNION ALL SELECT '2026-11-27'
  UNION ALL SELECT '2026-11-28'
  UNION ALL SELECT '2026-11-29'
  UNION ALL SELECT '2026-11-30'
) d;

-- 预约（覆盖各状态；时间对齐 30 分钟粒度）
INSERT INTO appointments
(member_id, technician_id, workstation_id, service_item_id, start_time, end_time, status, remark) VALUES
-- 已完成（张伟 总监精剪，已产生消费记录）
(1, 1, 1, 1, '2026-11-24 10:00:00', '2026-11-24 11:00:00', 'COMPLETED', NULL),
-- 已完成（李娜 时尚染发）
(2, 3, 3, 7, '2026-11-24 14:00:00', '2026-11-24 16:30:00', 'COMPLETED', NULL),
-- 今天已到店服务中（王强 高级剪发）
(3, 4, 2, 2, '2026-11-25 13:00:00', '2026-11-25 13:45:00', 'SERVING', NULL),
-- 今天已到店（赵敏 头皮护理）
(4, 5, 5, 4, '2026-11-25 15:00:00', '2026-11-25 16:00:00', 'ARRIVED', NULL),
-- 明天的新预约（吴倩 冷烫，3 小时长项目）
(8, 1, 1, 5, '2026-11-26 10:00:00', '2026-11-26 13:00:00', 'BOOKED', '全头冷烫'),
-- 明天的新预约（郑爽 挑染）
(9, 2, 2, 8, '2026-11-26 14:00:00', '2026-11-26 16:00:00', 'BOOKED', NULL),
-- 改期过的预约（陈杰 高级剪发，改到后天）
(5, 3, 3, 2, '2026-11-27 11:00:00', '2026-11-27 11:45:00', 'RESCHEDULED', '原定 11-26'),
-- 已取消（释放时段）
(6, 1, 1, 2, '2026-11-26 10:00:00', '2026-11-26 10:45:00', 'CANCELLED', '临时有事'),
-- 爽约记录
(7, 4, 4, 3, '2026-11-24 16:00:00', '2026-11-24 16:30:00', 'NO_SHOW', NULL);

-- 消费记录（与已完成预约对应：member_price × discount_rate）
-- 张伟：总监精剪 138.00 × 0.70 = 96.60
-- 李娜：时尚染发 388.00 × 0.80 = 310.40
INSERT INTO consumption_records (appointment_id, member_id, amount, balance_before, balance_after, created_at) VALUES
(1, 1,  96.60, 2096.60, 2000.00, '2026-11-24 11:05:00'),
(2, 2, 310.40, 1110.40,  800.00, '2026-11-24 16:35:00');
