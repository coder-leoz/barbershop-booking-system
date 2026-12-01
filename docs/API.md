# API 接口清单与示例

- BaseURL：`/api`（前端 Vite 已配置代理到 `http://127.0.0.1:8000`）
- 认证：除登录与健康检查外，全部接口需请求头 `Authorization: Bearer <token>`
- 在线文档：<http://127.0.0.1:8000/docs>（Swagger UI，点 Authorize 填入 Token）

## 统一响应结构

```json
// 成功
{ "code": 0, "message": "success", "data": { } }

// 失败（HTTP 状态码同时反映错误类型）
{ "code": 40910, "message": "该发型师此时段已被预约", "data": null }
```

分页接口 `data` 格式：

```json
{ "items": [], "total": 42, "page": 1, "size": 10 }
```

### 错误码表

| code | HTTP | 含义 |
|---|---|---|
| 0 | 200/201 | 成功 |
| 40100 / 40101 / 40102 / 40103 | 401 | 账号或密码错误 / 未登录 / Token 过期 / 账号不存在 |
| 40301 | 403 | 需要管理员权限 |
| 40010 / 40011 | 400 | 发型师当天未排班 / 预约超出排班时间 |
| 40012~40015 | 400 | 当前状态不允许 改期 / 取消 / 到店 / 完成核销 |
| 40020 | 400 | 储值余额不足 |
| 40401~40406 | 404 | 会员 / 项目 / 发型师 / 排班 / 工位 / 预约 不存在 |
| 40901~40905 | 409 | 手机号 / 工位编号 / 排班唯一性冲突 |
| 40910 | 409 | 时段冲突（发型师 / 工位 / 会员） |
| 40911 | 409 | `version` 乐观锁冲突："预约已被修改，请刷新" |
| 40902 | 409 | 充值并发冲突（重试耗尽） |
| 42200 | 422 | Pydantic 参数校验失败 |
| 50000 | 500 | 服务器内部错误 |

> 前端 Axios 拦截器统一读取 `message` 用 `ElMessage.error` 展示，因此 409 的冲突原因（发型师冲突 / 工位冲突 / 预约已被修改）会直接提示给用户；401 自动清除 Token 并跳登录页。

---

## 1. 认证

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/auth/login` | 登录，返回 JWT |
| GET | `/api/health` | 健康检查（无需认证） |

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"123456"}'
```

响应：

```json
{
  "code": 0, "message": "登录成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "bearer",
    "user": { "id": 1, "username": "admin", "role": "ADMIN" }
  }
}
```

后续示例统一使用环境变量 `TOKEN`：

```bash
TOKEN=上一步返回的access_token
```

---

## 2. 会员管理 `/api/members`

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/members?keyword=&page=&size=` | 分页列表，keyword 模糊匹配姓名/手机号 |
| POST | `/api/members` | 新建会员（折扣率不传按等级自动取值） |
| GET | `/api/members/{id}` | 详情 |
| PUT | `/api/members/{id}` | 更新（只提交需改字段） |
| DELETE | `/api/members/{id}` | 删除（仅 ADMIN） |
| POST | `/api/members/{id}/recharge` | 储值充值（`version` 乐观锁 + 冲突重试） |

```bash
# 分页 + 搜索
curl "http://127.0.0.1:8000/api/members?keyword=张伟&page=1&size=10" \
  -H "Authorization: Bearer $TOKEN"

# 新建（NORMAL 1.00 / SILVER 0.90 / GOLD 0.80 / DIAMOND 0.70）
curl -X POST http://127.0.0.1:8000/api/members \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"测试会员","phone":"13900001111","gender":"MALE","level":"GOLD","balance":100}'

# 充值
curl -X POST http://127.0.0.1:8000/api/members/1/recharge \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"amount":200}'
# → data: { "member_id": 1, "balance": "2200.00", "version": 1 }
```

---

## 3. 服务项目 `/api/service-items`

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/service-items?category=&page=&size=` | 分页，category 取 `剪发/烫发/染发/护理/洗吹` |
| POST | `/api/service-items` | 新建 |
| GET | `/api/service-items/{id}` | 详情 |
| PUT | `/api/service-items/{id}` | 更新 |
| DELETE | `/api/service-items/{id}` | 删除（仅 ADMIN） |

```bash
curl "http://127.0.0.1:8000/api/service-items?category=烫发" \
  -H "Authorization: Bearer $TOKEN"

curl -X POST http://127.0.0.1:8000/api/service-items \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"测试剪发","category":"剪发","duration_minutes":45,"price":88,"member_price":68,"status":"ON"}'
```

---

## 4. 发型师与排班 `/api/technicians`

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/technicians?keyword=&page=&size=` | 分页列表 |
| POST | `/api/technicians` | 新建（总监/首席/高级/助理） |
| GET | `/api/technicians/{id}` | 详情 |
| PUT | `/api/technicians/{id}` | 更新（version +1） |
| DELETE | `/api/technicians/{id}` | 删除（仅 ADMIN） |
| GET | `/api/technicians/{id}/schedules?date_from=&date_to=` | 排班列表 |
| POST | `/api/technicians/{id}/schedules` | 新增排班（同日唯一） |
| PUT | `/api/technicians/{id}/schedules/{sid}` | 更新排班 |
| DELETE | `/api/technicians/{id}/schedules/{sid}` | 删除排班（仅 ADMIN） |

```bash
curl "http://127.0.0.1:8000/api/technicians" -H "Authorization: Bearer $TOKEN"

curl -X POST http://127.0.0.1:8000/api/technicians/1/schedules \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"work_date":"2026-12-01","start_time":"10:00:00","end_time":"21:00:00","status":"WORKING"}'
```

---

## 5. 工位管理 `/api/workstations`

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/workstations?page=&size=` | 分页列表 |
| POST | `/api/workstations` | 新建（如 A1、B2） |
| PUT | `/api/workstations/{id}` | 更新 |
| DELETE | `/api/workstations/{id}` | 删除（仅 ADMIN） |

```bash
curl -X POST http://127.0.0.1:8000/api/workstations \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"C1"}'
```

---

## 6. 预约管理 `/api/appointments`（核心）

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/appointments` | 创建预约（事务内 a~g 校验，冲突 409） |
| PUT | `/api/appointments/{id}/reschedule` | 改期（`version` 乐观锁） |
| PUT | `/api/appointments/{id}/cancel` | 取消（释放时段） |
| PUT | `/api/appointments/{id}/arrive` | 到店登记 |
| PUT | `/api/appointments/{id}/complete` | 完成并扣款 |
| GET | `/api/appointments` | 分页查询（日期范围/发型师/会员/状态） |
| GET | `/api/appointments/calendar?date=YYYY-MM-DD` | 日历数据（含资源名称） |

### 创建预约

```bash
curl -X POST http://127.0.0.1:8000/api/appointments \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{
    "member_id": 1,
    "technician_id": 1,
    "workstation_id": 1,
    "service_item_id": 1,
    "start_time": "2026-12-01 10:00:00",
    "remark": "总监精剪"
  }'
```

`end_time` 由后端按 `service_items.duration_minutes` 自动计算。事务内依次执行：
排班覆盖校验 → 会员时段校验 → 锁发型师 + 区间冲突 → 锁工位 + 区间冲突 → 插单。

冲突响应示例：

```json
{ "code": 40910, "message": "该发型师此时段已被预约", "data": null }
```

### 改期 / 取消 / 到店 / 完成

```bash
# 改期
curl -X PUT http://127.0.0.1:8000/api/appointments/1/reschedule \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"start_time":"2026-12-01 14:00:00"}'

# 取消 / 到店 / 完成（无请求体）
curl -X PUT http://127.0.0.1:8000/api/appointments/1/cancel  -H "Authorization: Bearer $TOKEN"
curl -X PUT http://127.0.0.1:8000/api/appointments/1/arrive  -H "Authorization: Bearer $TOKEN"
curl -X PUT http://127.0.0.1:8000/api/appointments/1/complete -H "Authorization: Bearer $TOKEN"
```

完成扣款响应：

```json
{
  "code": 0, "message": "已完成并扣款",
  "data": {
    "appointment_id": 1,
    "status": "COMPLETED",
    "amount": "96.60",
    "balance_before": "2096.60",
    "balance_after": "2000.00"
  }
}
```

> 实付金额 = `service_items.member_price × members.discount_rate`（四舍五入到分），同事务写入 `consumption_records` 流水。

### 分页查询与日历

```bash
# 多条件分页（date_to 为不含边界）
curl "http://127.0.0.1:8000/api/appointments?date_from=2026-12-01%2000:00:00&date_to=2026-12-02%2000:00:00&technician_id=1&status=BOOKED&page=1&size=10" \
  -H "Authorization: Bearer $TOKEN"

# 日历
curl "http://127.0.0.1:8000/api/appointments/calendar?date=2026-12-01" \
  -H "Authorization: Bearer $TOKEN"
```

日历 `data.items` 每项包含：预约 id、时间、状态，以及 `member_name / technician_name / workstation_name / service_name`，前端日历视图直接按发型师分组渲染。

---

## 状态流转速查

```
BOOKED / RESCHEDULED → ARRIVED → SERVING → COMPLETED（扣款）
        ↓（任意有效状态可分支）
   CANCELLED / NO_SHOW（释放发型师与工位时段，不参与冲突判断）
```

`CANCELLED`、`NO_SHOW` 不参与区间重叠校验；改期后状态为 `RESCHEDULED`，仍占用新时段。
