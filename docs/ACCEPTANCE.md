# 验收清单

> 逐项打勾即可完成交付验收。命令均在 Windows（Git Bash / CMD）下给出。
> 前置环境：Python 3.11+、Node.js 18+、MySQL 8.0+ 且**已启动**。

## 0. 前置准备（只做一次）

| # | 操作 | 预期结果 |
|---|---|---|
| 0.1 | `mysql -u root -p < sql/init.sql` | 建库 `barbershop_booking` + 8 张表 + 测试数据，无报错 |
| 0.2 | `cd backend && python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt` | 依赖安装完成（含 SQLAlchemy 2.x、bcrypt） |
| 0.3 | `copy .env.example .env` 并修改 `DB_PASSWORD` | `.env` 中数据库账号密码正确 |
| 0.4 | `python scripts/hash_password.py 123456` | 输出一个 `$2b$12$...` 开头的 bcrypt 哈希 |
| 0.5 | 用上一步哈希替换 `sql/init.sql` 中 admin/staff 两处 `password_hash`，重新执行 0.1（或用 SQL `UPDATE users SET password_hash='...' WHERE username IN ('admin','staff')`） | 用户表存的是真实哈希 |
| 0.6 | `cd frontend && npm install` | `node_modules` 生成，无致命错误 |

> ⚠️ 若跳过 0.4/0.5，登录一定失败（init.sql 中的哈希是占位符）。

---

## 1. 启动验收

| # | 操作 | 预期结果 | ✅ |
|---|---|---|---|
| 1.1 | `cd backend && uvicorn app.main:app --reload --port 8000` | 控制台显示 `Application startup complete` | ☐ |
| 1.2 | 浏览器打开 <http://127.0.0.1:8000/docs> | Swagger UI 正常，列出 6 组路由（认证/会员/服务项目/发型师/工位/预约） | ☐ |
| 1.3 | `curl http://127.0.0.1:8000/api/health` | `{"code":0,"message":"success","data":{"status":"ok",...}}` | ☐ |
| 1.4 | `cd frontend && npm run dev` | Vite 输出 `Local: http://127.0.0.1:5173/` | ☐ |
| 1.5 | 浏览器打开 <http://127.0.0.1:5173> | 自动跳转 `/login`，显示登录页 | ☐ |
| 1.6 | 直接访问 <http://127.0.0.1:5173/members>（未登录） | 路由守卫拦回 `/login` | ☐ |

---

## 2. 登录验收

| # | 操作 | 预期结果 | ✅ |
|---|---|---|---|
| 2.1 | 登录页输入 `admin / 123456` | 提示"登录成功"，跳转工作台，顶栏显示 admin / 管理员 | ☐ |
| 2.2 | 打开浏览器 DevTools → Application → Local Storage | 存在 `token`（JWT）与 `user` | ☐ |
| 2.3 | `curl -X POST .../api/auth/login -d '{"username":"admin","password":"wrong"}'` | 401，`{"code":40100,"message":"账号或密码错误"}` | ☐ |
| 2.4 | 不带 Token 调 `GET /api/members` | 401 `code=40101 未登录` | ☐ |
| 2.5 | 前端点"退出登录" | 清除 localStorage 并跳 `/login` | ☐ |
| 2.6 | Swagger UI 点 Authorize 填入 Token 后调 `/api/members` | 200 返回分页数据 | ☐ |

---

## 3. 创建预约验收

| # | 操作 | 预期结果 | ✅ |
|---|---|---|---|
| 3.1 | 前端进入"预约日历"，选有排班的日期（如 2026-11-26） | 横轴 10:00~21:00、纵轴 5 位发型师，已有预约显示占用块 | ☐ |
| 3.2 | 点空白时段 → 弹窗自动回填该开始时间 | 开始时间已预填 | ☐ |
| 3.3 | 选会员（远程搜索姓名/手机号）→ 选项目 | 自动带出"时长 X 分钟 / 会员价 ¥Y"标签 | ☐ |
| 3.4 | 选发型师、工位，查看"预计结束时间" | 按项目时长自动算出结束时间（如 60 分钟项目 10:00 → 11:00） | ☐ |
| 3.5 | 提交预约 | 提示"预约成功"，日历刷新出现新占用块 | ☐ |
| 3.6 | 用 curl 直接 `POST /api/appointments`（示例见 `docs/API.md`） | 201，返回 `status=BOOKED`、`end_time` 由后端计算 | ☐ |
| 3.7 | 选一个早于当前的时间提交 | 表单校验拦截："预约时间不能早于当前时间" | ☐ |
| 3.8 | 手机号填错（如 123）新增会员 | 校验拦截："手机号格式不正确" | ☐ |
| 3.9 | 预约时段超出发型师排班（如 08:00） | 400 `code=40011 预约时段超出发型师排班时间` | ☐ |

---

## 4. 并发抢约验收（核心）

**方式 A：pytest（推荐）**

```bash
cd backend
set TEST_DATABASE_URL=mysql+pymysql://root:123456@127.0.0.1:3306/barbershop_booking_test?charset=utf8mb4
pytest tests/test_concurrency.py -v
```

| # | 断言 | 预期结果 | ✅ |
|---|---|---|---|
| 4.1 | `test_only_one_succeeds`：20 线程抢同一发型师同一时段 | **恰好 1 个成功，19 个返回 40910** | ☐ |
| 4.2 | `test_workstation_slot_concurrency`：同一工位同时段 | 恰好 1 个成功 | ☐ |
| 4.3 | 数据库核对：`SELECT COUNT(*) FROM appointments WHERE ...` | 有效预约只有 1 条，无重复占用 | ☐ |

**方式 B：手工模拟（无 pytest 时）**

```bash
# 开两个终端，同时执行（把时间/资源换成同一组）
curl -X POST http://127.0.0.1:8000/api/appointments -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"member_id":1,"technician_id":1,"workstation_id":1,"service_item_id":1,"start_time":"2026-12-01 16:00:00"}'
```

| # | 预期结果 | ✅ |
|---|---|---|
| 4.4 | 一个返回 201 预约成功，另一个返回 409 且 message 明确为发型师/工位冲突 | ☐ |
| 4.5 | 前端重复提交时 `ElMessage` 明确提示"该发型师此时段已被预约" | ☐ |

---

## 5. 并发扣款验收（核心）

| # | 操作 | 预期结果 | ✅ |
|---|---|---|---|
| 5.1 | `pytest tests/test_concurrency.py::TestBalanceDeductConcurrency -v` | 余额 100 元、20 线程各扣 30 元 → **恰好 3 笔成功、17 笔 40020 余额不足** | ☐ |
| 5.2 | 断言最终余额 | `balance == 10.00` 且 **≥ 0**，绝不出现负数 | ☐ |
| 5.3 | `SELECT * FROM consumption_records ORDER BY id` | 恰好 3 条流水，`balance_before/after` 连续衔接（100→70→40→10） | ☐ |
| 5.4 | 前端对一条 `ARRIVED` 预约点"完成扣款" | 提示 `扣款成功：¥xx.xx，余额 ¥yy.yy`，实付 = 会员价 × 等级折扣 | ☐ |
| 5.5 | 余额不足的会员完成核销 | 400 `code=40020 储值余额不足`，预约状态保持 `ARRIVED` 不被误置为完成 | ☐ |
| 5.6 | 会员充值并发（两个终端同时充 100） | 最终余额 = 原余额 + 200，`version` 递增，无丢失更新 | ☐ |

---

## 6. 冲突 409 验收

| # | 场景 | 预期响应 | ✅ |
|---|---|---|---|
| 6.1 | 同一发型师同时段再约一笔 | 409 `code=40910`，message =「该发型师此时段已被预约」 | ☐ |
| 6.2 | 同一工位同时段被另一发型师占用 | 409 `code=40910`，message =「该工位此时段已被占用」 | ☐ |
| 6.3 | 同一会员同时段已有其他预约 | 409 `code=40910`，message =「您在该时段已有其他预约」 | ☐ |
| 6.4 | 长项目重叠：已有 10:00~13:00 冷烫，再约 10:30~11:00 剪发 | 409 被拦截（验证区间重叠而非仅比开始时间） | ☐ |
| 6.5 | 两个终端同时改期/取消同一预约 | 一个成功，另一个 409 `code=40911`「预约已被修改，请刷新」 | ☐ |
| 6.6 | 已取消（CANCELLED）的时段再次预约 | **可以预约成功**（时段已释放） | ☐ |
| 6.7 | 前端所有 409 | Axios 拦截器统一 `ElMessage.error(message)`，用户能看到具体冲突原因 | ☐ |
| 6.8 | 排班重复（同发型师同日再建一条） | 409 `code=40904`「该日期已有排班」 | ☐ |
| 6.9 | 手机号/工位编号重复 | 409 `code=40901 / 40905` | ☐ |

---

## 验收结论

| 项目 | 状态 |
|---|---|
| 启动 / 登录 / 路由守卫 | ☐ 通过 |
| 创建预约（表单联动、自动结束时间、时间校验） | ☐ 通过 |
| 20 线程并发抢约仅 1 成功 | ☐ 通过 |
| 并发扣款余额不为负 + 流水可对账 | ☐ 通过 |
| 409 冲突原因明确提示 | ☐ 通过 |

> **环境说明**：本工作区未安装 MySQL 与 bcrypt，因此数据库初始化、登录哈希替换与并发测试需在具备上述环境的机器上按本清单实跑；代码与测试用例均已就绪（Python 文件已通过语法编译校验）。前端 `npm install` 未在本环境完成，首次运行需先执行 0.6。
