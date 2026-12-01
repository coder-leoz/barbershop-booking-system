# 数据库表设计 + 并发控制方案

> 版本：v0.2（8 表方案），对应 `sql/init.sql` 与 `backend/app/models/`。

## 表总览（8 张）

| 表名 | 说明 | 核心字段 |
|---|---|---|
| `users` | 后台用户（员工/管理员登录） | username, password_hash, role(ADMIN/STAFF) |
| `members` | 会员（等级折扣 + 储值余额） | name, phone, level, discount_rate, balance, version |
| `service_items` | 服务项目 | name, category, duration_minutes, price, member_price |
| `technicians` | 发型师 | name, phone, level(总监/首席/高级/助理), status |
| `technician_schedules` | 发型师排班 | technician_id, work_date, start_time, end_time, status |
| `workstations` | 工位（A1、B2…） | name, status |
| `appointments` | 预约（核心） | member_id, technician_id, workstation_id, start/end_time, status, version |
| `consumption_records` | 消费/扣款记录 | appointment_id, member_id, amount, balance_before/after |

## 表关系（ER 说明）

```
users                          ── 独立表，仅后台登录，不关联业务表

technicians ──1:N── technician_schedules      一个发型师多条排班（uk_tech_date 保证同日唯一）
technicians ──1:N── appointments              一个发型师多条预约
workstations ──1:N── appointments             一个工位多条预约
members ──1:N── appointments                  一个会员多条预约
service_items ──1:N── appointments            一个项目多条预约
appointments ──1:N── consumption_records      一条预约可产生消费记录（线下消费 appointment_id 可空）
members ──1:N── consumption_records           一个会员多条消费记录
```

外键全部显式声明（见 init.sql 的 `FOREIGN KEY` 约束），保证引用完整性。
`appointments` 是关系中枢：把"会员 × 发型师 × 工位 × 项目"四者绑定到一个时间段上。

## 预约状态机

```
BOOKED ──→ ARRIVED ──→ SERVING ──→ COMPLETED（核销，扣储值余额，写消费记录）
  │           │
  ├──→ RESCHEDULED（改期后仍是有效预约，占新时段）
  ├──→ CANCELLED（释放发型师+工位时段）
  └──→ NO_SHOW（爽约，释放时段，计入会员信用）
```

释放时段的状态：`CANCELLED`、`NO_SHOW`——冲突判断时必须排除这两个状态。

## 并发控制

### 1. 发型师/工位时段冲突判断

**冲突判断 SQL（在下单/改期事务内执行）：**

```sql
SELECT id FROM appointments
WHERE technician_id = :tech_id                -- 或 workstation_id = :ws_id
  AND start_time < :new_end
  AND end_time   > :new_start
  AND status NOT IN ('CANCELLED','NO_SHOW')
LIMIT 1;
```

即标准的**区间重叠判定**：`existing.start_time < new_end AND existing.end_time > new_start`。
发型师和工位各查一次，任一命中即拒绝。

**索引支撑：**
- `idx_tech_time (technician_id, start_time, end_time)` —— 发型师时段冲突查询
- `idx_ws_time (workstation_id, start_time, end_time)` —— 工位时段冲突查询
- `idx_member_time (member_id, start_time)` —— 会员预约列表/日历查询

**并发安全保障（关键）：** 区间重叠是"先查后插"两步操作，两个并发事务可能同时查不到冲突再同时插入。
为此应用层在事务内先对资源加行锁串行化：

```python
# 1. 锁资源行（technicians / workstations 主键行，InnoDB 行锁）
db.execute(select(Technician).where(Technician.id == tid).with_for_update())
db.execute(select(Workstation).where(Workstation.id == wid).with_for_update())
# 2. 再做区间重叠查询（此时同一资源只有一个事务能走到这里）
# 3. 无冲突则插入 appointments；有冲突则回滚报错
```

锁定顺序固定为「先发型师、后工位」，避免两个事务以相反顺序加锁导致死锁。

### 2. 会员储值余额并发扣减

**原子条件更新（利用 InnoDB 单行更新的行锁语义，无需显式 SELECT FOR UPDATE）：**

```sql
UPDATE members
SET balance = balance - :amount, version = version + 1
WHERE id = :member_id AND balance >= :amount;
```

- 条件与扣减在同一条语句中原子完成：并发扣款时后到的事务重新读最新余额再判断 `balance >= :amount`。
- 应用层检查影响行数：0 → 余额不足，回滚报错；1 → 扣款成功。
- 同事务写入 `consumption_records`（amount、balance_before、balance_after），余额变动必留痕、可对账。
- 数据库兜底：`CHECK (balance >= 0)`，应用层出 bug 也不会扣成负数。
- `version` 字段同步 +1，供其他更新场景做乐观锁。

### 3. 乐观锁

`members.version`、`technicians.version`、`appointments.version`：
状态流转（取消、改期、到店、完成）使用 `UPDATE ... WHERE id = :id AND version = :old_version`，
影响行数为 0 说明记录已被他人修改，返回"操作冲突，请刷新后重试"。

## 测试数据说明（init.sql 内置）

| 数据 | 数量 | 说明 |
|---|---|---|
| 后台用户 | 2 | admin（ADMIN）、staff（STAFF），密码均 123456 |
| 会员 | 10 | 覆盖 DIAMOND/GOLD/SILVER/NORMAL，折扣率 0.70~1.00，余额 0~3000 |
| 服务项目 | 8 | 剪发×2、洗吹×1、护理×1、烫发×2（180/240 分钟）、染发×2 |
| 发型师 | 5 | Tony（总监）、Kevin（首席）、Jack/Lucy（高级）、小陈（助理） |
| 工位 | 6 | A1~A4（剪发位）、B1~B2（洗护位） |
| 排班 | 30 | 5 人 × 2026-11-25~11-30，助理 11-25 休息 |
| 预约 | 9 | 覆盖全部 7 种状态 |
| 消费记录 | 2 | 与已完成预约对应（member_price × discount_rate） |

## 待决策项

- [ ] 时段粒度：30 分钟还是 15 分钟（影响日历 UI 与重叠校验）
- [ ] 洗头等流程性服务是否需要多工位串联占用（一期简化为单工位）
- [ ] 充值赠送（充 500 送 50）是否需要独立赠送金账户（二期）
