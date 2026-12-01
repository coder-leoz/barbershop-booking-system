# 理发店会员预约系统（Barbershop Booking System）

面向单店/连锁理发店的会员预约管理平台：顾客预约发型师与服务项目（剪发、洗吹、烫发、染发、护理），到店消费，会员按等级享受折扣并使用储值卡余额扣款。系统重点解决**同一发型师、同一工位同时段不重复预约**与**会员储值余额并发扣减**三类并发问题。

## 项目亮点

- **三层并发控制**：发型师 `SELECT ... FOR UPDATE` 悲观锁、工位同锁、余额扣减行锁 + `version` 乐观锁
- **时间区间冲突判定**：`existing.start_time < new_end AND existing.end_time > new_start`，覆盖烫染等 2~4 小时长项目与部分重叠场景
- **多资源固定顺序加锁**：`technician_id → workstation_id → member_id`，破坏死锁循环等待条件
- **完整预约状态机**：预约 → 改期 → 到店 → 服务中 → 完成（核销扣款）/ 取消 / 爽约
- **前后端可跑通**：Vue3 日历视图（横轴时间、纵轴发型师）+ 冲突 409 明确提示

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | FastAPI 0.115、SQLAlchemy 2.0、PyMySQL、Pydantic v2、python-jose（JWT）、passlib + bcrypt |
| 数据库 | MySQL 8.0（InnoDB，utf8mb4） |
| 前端 | Vue 3.5、Vite 6、Element Plus 2.9、Pinia 2.3、Vue Router 4.5、Axios 1.7、dayjs |
| 测试 | pytest 8 + threading（并发集成测试，需真实 MySQL） |

## 目录结构

```
barbershop-booking-system/
├── README.md                        # 本文件：项目介绍与启动说明
├── backend/
│   ├── .env.example                 # 环境变量模板
│   ├── requirements.txt             # 后端依赖（SQLAlchemy 2.x 等）
│   ├── scripts/hash_password.py     # 生成 bcrypt 密码哈希（替换种子占位符）
│   ├── tests/
│   │   ├── conftest.py              # 测试库准备与测试数据夹具
│   │   └── test_concurrency.py      # 20 线程抢约 / 并发扣款测试
│   └── app/
│       ├── main.py                  # 入口：CORS、全局异常、路由注册
│       ├── core/                    # config / security(JWT) / exceptions / response
│       ├── db/session.py            # 引擎与会话工厂
│       ├── models/                  # 8 张表的 SQLAlchemy 2.x 模型
│       ├── schemas/                 # Pydantic v2 请求/响应模型
│       ├── repositories/            # 数据访问层（冲突查询、FOR UPDATE 行锁）
│       ├── services/                # 业务逻辑（登录、充值、预约、扣款）
│       └── api/v1/                  # 6 个路由模块（详见 docs/API.md）
├── frontend/
│   ├── package.json / vite.config.js / index.html
│   └── src/
│       ├── main.js  App.vue
│       ├── api/                     # Axios 封装 + 接口定义
│       ├── router/                  # 路由 + 登录守卫
│       ├── store/                   # Pinia 认证状态
│       ├── layout/                  # 主布局（侧边菜单）
│       └── views/                   # 登录/工作台/会员/项目/发型师/工位/预约列表/预约日历
├── sql/
│   └── init.sql                     # 建库、8 张表、索引、测试数据
└── docs/
    ├── API.md                       # 接口清单与 curl 示例
    ├── CONCURRENCY.md               # 三层并发控制设计与面试讲解
    ├── database-design.md           # 表设计、表关系、状态机
    ├── RESUME.md                    # 简历文案（理发店版）
    ├── INTERVIEW.md                 # 面试问答
    └── ACCEPTANCE.md                # 验收清单
```

## 环境要求

- Python 3.11+
- Node.js 18+（建议 20+）
- MySQL 8.0+

## 启动步骤

### 1. 初始化数据库

```bash
mysql -u root -p < sql/init.sql
```

### 2. 生成登录密码哈希（重要）

`sql/init.sql` 中 admin / staff 的 `password_hash` 是**占位符**，直接登录会失败。装好依赖后执行：

```bash
cd backend
python scripts/hash_password.py 123456
```

把输出的哈希替换 `sql/init.sql` 中两处 `password_hash`，重新初始化数据库（或用 SQL 直接 UPDATE）。

### 3. 启动后端

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt
copy .env.example .env            # 按实际修改 DB_PASSWORD 等
uvicorn app.main:app --reload --port 8000
```

接口文档：<http://127.0.0.1:8000/docs> ｜ 健康检查：`GET /api/health`

### 4. 启动前端

```bash
cd frontend
npm install
npm run dev
```

访问：<http://127.0.0.1:5173>。Vite 已配置 `/api` 代理到 `http://127.0.0.1:8000`，前端无需单独配环境变量。

### 5. 运行并发测试（可选）

```bash
cd backend
set TEST_DATABASE_URL=mysql+pymysql://root:123456@127.0.0.1:3306/barbershop_booking_test?charset=utf8mb4
pytest tests/ -v
```

> 并发测试依赖 InnoDB 行锁与 `FOR UPDATE`，必须使用真实 MySQL，不能用 SQLite 替代。

## 环境变量（backend/.env）

| 变量 | 说明 | 示例 |
|---|---|---|
| `DB_HOST` / `DB_PORT` | MySQL 地址与端口 | `127.0.0.1` / `3306` |
| `DB_USER` / `DB_PASSWORD` | 数据库账号密码 | `root` / `123456` |
| `DB_NAME` | 数据库名 | `barbershop_booking` |
| `JWT_SECRET_KEY` | JWT 签名密钥（生产必改） | 随机长字符串 |
| `JWT_ALGORITHM` | JWT 算法 | `HS256` |
| `JWT_EXPIRE_MINUTES` | Token 有效期（分钟） | `1440` |
| `CORS_ORIGINS` | 允许跨域的前端地址（逗号分隔） | `http://127.0.0.1:5173` |

## 数据库初始化说明

`sql/init.sql` 自动完成：

1. 创建数据库 `barbershop_booking`（utf8mb4 / utf8mb4_unicode_ci）
2. 建 8 张表：`users`、`members`、`service_items`、`technicians`、`technician_schedules`、`workstations`、`appointments`、`consumption_records`
3. 建索引：`idx_tech_time(technician_id, start_time, end_time)`、`idx_ws_time(workstation_id, start_time, end_time)`、`idx_member_time(member_id, start_time)`、`idx_tech_date(technician_id, work_date)`
4. 插入测试数据：2 后台用户、10 会员（四档等级 / 余额 0~3000）、8 服务项目（烫染 120~240 分钟）、5 发型师、6 工位、30 条排班、9 条预约（覆盖全部 7 种状态）、2 条消费流水

详细表关系与状态机见 `docs/database-design.md`。

## 默认账号（密码均为 `123456`，仅本地开发）

| 账号 | 角色 | 权限 |
|---|---|---|
| `admin` | ADMIN | 全部功能，含删除类敏感操作 |
| `staff` | STAFF | 日常预约与建档操作（删除接口需管理员） |

> 仅员工/管理员登录；会员（张伟、李娜等 10 名测试数据）不参与登录，由后台建档管理。

## 页面与接口速览

| 前端页面 | 路径 | 主要接口 |
|---|---|---|
| 登录 | `/login` | `POST /api/auth/login` |
| 工作台 | `/dashboard` | `GET /api/appointments/calendar` |
| 会员管理 | `/members` | `GET/POST/PUT/DELETE /api/members`、`POST /api/members/{id}/recharge` |
| 服务项目 | `/service-items` | `/api/service-items`（按分类筛选） |
| 发型师与排班 | `/technicians` | `/api/technicians`、`/api/technicians/{id}/schedules` |
| 工位管理 | `/workstations` | `/api/workstations` |
| 预约日历 | `/appointments/calendar` | 日历数据 + 新增预约 |
| 预约列表 | `/appointments` | 分页筛选 + 改期/取消/到店/完成扣款 |

完整清单见 `docs/API.md`；验收步骤见 `docs/ACCEPTANCE.md`。
