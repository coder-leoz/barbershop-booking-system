# 并发控制设计与面试讲解（项目核心亮点）

> 代码位置：`backend/app/services/appointment_service.py`、`backend/app/repositories/appointment_repo.py`
> 测试：`backend/tests/test_concurrency.py` ｜ 表设计：`docs/database-design.md`

## 一、理发店为什么会"超约"

1. **服务时长差异极大**：洗吹 30 分钟、剪发 45~60 分钟，而**冷烫 180 分钟、热烫 240 分钟、染发 150 分钟**。
   一个 10:00 开始的 4 小时热烫会横跨 8 个半小时时段。若只按"开始时间"做唯一约束，
   10:30、11:00 的短项目会绕过校验插入，造成"发型师同时服务两个顾客"。
2. **热门发型师是热点资源**：总监/首席常被多人同时抢，节假日整点（10:00、14:00）并发下单集中。
3. **"先查后插"天然有竞态**：冲突判断（SELECT）与写入（INSERT）是两步操作。
   两个并发事务各自查询时都看不到对方尚未提交的记录，于是**都认为空闲、都插入**，超约发生。
4. **双重资源**：一笔预约同时占用"发型师"和"工位"。只锁其中一种，或两种资源加锁顺序不一致，
   会分别导致工位重复占用或死锁。
5. **资金类并发**：完成核销时按会员价 × 等级折扣扣储值余额，两个终端同时扣款，
   若各自读到旧余额都判断"够扣"，会把余额扣成负数。

---

## 二、时间区间冲突条件

```sql
-- 判断 [new_start, new_end) 与已有预约是否重叠
SELECT id FROM appointments
WHERE technician_id = :tech_id            -- 或 workstation_id = :ws_id
  AND start_time < :new_end
  AND end_time   > :new_start
  AND status NOT IN ('CANCELLED','NO_SHOW')
LIMIT 1;
```

即标准半开区间重叠判定：`existing.start_time < new_end AND existing.end_time > new_start`。

- `CANCELLED` / `NO_SHOW` 已释放时段，必须排除；`BOOKED / RESCHEDULED / ARRIVED / SERVING / COMPLETED` 均视为占用。
- 该条件覆盖所有重叠形态：**完全包含**（4 小时烫染包住 30 分钟洗吹）、**部分重叠**（10:30~11:30 撞 10:00~11:00）、**完全相同**。
- 索引支撑：`idx_tech_time(technician_id, start_time, end_time)`、`idx_ws_time(workstation_id, start_time, end_time)`、
  `idx_member_time(member_id, start_time)`，让冲突查询走索引范围扫描而非全表。
- 改期时追加 `AND id != :self`，排除预约自身。

> 关键点：区间重叠**无法用唯一索引表达**（唯一键只能挡"相同开始时间"），所以必须配合下面的行锁串行化。

---

## 三、三层组合方案：发型师悲观锁 + 工位悲观锁 + 余额乐观锁

### 创建预约事务（a~g）

```
BEGIN  （全程同一事务，任一失败 ROLLBACK）
  a. 校验发型师当天排班覆盖预约时段（technician_schedules，status=WORKING）
  b. 校验会员该时段无其他有效预约
  c. SELECT * FROM technicians  WHERE id=? FOR UPDATE   ← 发型师悲观锁
  d. 持锁执行发型师区间冲突查询（读最新已提交数据）
  e. SELECT * FROM workstations WHERE id=? FOR UPDATE  ← 工位悲观锁
     持锁执行工位区间冲突查询
  f. INSERT INTO appointments (...)  status=BOOKED
COMMIT
-- 冲突：抛 40910「该发型师此时段已被预约 / 该工位此时段已被占用」
```

**为什么锁 `technicians` / `workstations` 主表行，而不是 `appointments`？**
因为预约记录尚不存在，"要锁的行还没生成"。锁资源主表的固定行，等价于给"该资源的预约操作"加一把互斥锁：
同一发型师的所有并发预约在锁点上排队，后到者一定能看到先到者已提交的记录。

### 改期 / 取消：version 乐观锁

```sql
UPDATE appointments
SET status='CANCELLED', version = version + 1
WHERE id = :id AND version = :old_version;
```

影响行数 1 → 成功；0 → 记录已被并发修改，返回 **40911「预约已被修改，请刷新」**。
两人同时点取消，只有一个生效，不会重复释放时段或重复扣款。

### 余额：version 乐观锁 + 行锁双保险

| 场景 | 实现 |
|---|---|
| 储值充值 | 纯乐观锁：`UPDATE members SET balance=balance+?, version=version+1 WHERE id=? AND version=?`，影响行数 0 则回滚重读重试（最多 3 次） |
| 完成核销扣款 | `SELECT ... FOR UPDATE` 锁会员行串行化 → 持锁判断余额 → 扣减并 `version+1` → 写 `consumption_records` 流水 |
| 状态流转 | 预约 `version` 乐观锁 |

三道防线保证余额不为负：应用层余额校验 → 行锁串行 → `CHECK (balance >= 0)` 数据库约束。
每笔扣款留 `balance_before / balance_after`，随时可与 `members.balance` 对账。

> **实现口径说明（面试前必读）**：代码里 `deduct_balance()` 采用 `FOR UPDATE` 行锁 + `version` 递增的组合，
> 充值和预约状态流转是纯 `version` 乐观锁。若简历写"余额乐观锁"，指的是 **version 版本号参与的乐观并发控制**；
> 被追问时如实说明"扣款路径因涉及资金，额外叠加行锁串行化，避免重试导致重复扣款"，这比单纯乐观锁更严谨。

---

## 四、事务隔离级别：推荐 READ COMMITTED

MySQL InnoDB 默认 **REPEATABLE READ（RR）**，但本项目**推荐显式设为 READ COMMITTED（RC）**，理由：

1. **消除快照读带来的"查不到冲突"假象**：RR 下事务内普通 SELECT 读事务开始时的快照；
   RC 下每条语句读最新已提交数据。虽然本项目靠 `FOR UPDATE` 当前读兜底，RC 仍让冲突判断更直观。
2. **大幅减少间隙锁（gap lock）**：RR 为防幻读会对范围加间隙锁，锁住"尚不存在的索引区间"；
   热门时段的高并发插入极易因此互相阻塞甚至死锁。RC 基本关闭间隙锁（仅唯一键/外键检查保留），
   锁粒度收敛到具体行，吞吐更高、死锁更少。
3. **本系统不依赖可重复读**：所有关键判断都是 `FOR UPDATE` 当前读 + 单事务内一次写入，
   RC 允许的"不可重复读"不影响正确性。
4. **代价可接受**：RC 下同一事务两次普通 SELECT 可能读到不同结果，但本项目的校验是"持锁后立即写"，不存在该窗口。

**设置方式**（二选一）：

```sql
-- MySQL 全局/会话级
SET GLOBAL TRANSACTION ISOLATION LEVEL READ COMMITTED;
```

```python
# 或在 SQLAlchemy 连接建立时按连接设置（backend/app/db/session.py）
from sqlalchemy import event, text

@event.listens_for(engine, "connect")
def set_isolation(dbapi_conn, _):
    with dbapi_conn.cursor() as cur:
        cur.execute("SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED")
```

> 当前代码未显式设置隔离级别，直接用 MySQL 默认（通常是 RR）也能正确运行，
> 因为 `FOR UPDATE` 是当前读，不受快照影响。上线/演示前建议按上面方式切到 RC。

---

## 五、间隙锁与幻读

- **幻读**：事务 A 按条件查询"10:00~11:00 的预约"得到 0 行，事务 B 插入一行并提交，
  A 再查却多出一行 —— 同一事务内两次查询结果集不一致。
- **RR 的应对**：`SELECT ... FOR UPDATE` 这类当前读会对命中索引记录加 **记录锁 + 间隙锁**，
  锁住条件覆盖的索引区间，阻止其他事务在该区间 INSERT，从而消灭幻读。
  例如对 `idx_tech_time` 的范围加锁，会顺带锁住 `(technician_id=1, 10:00~11:00)` 的间隙，
  其他事务想插 10:30 的预约会被阻塞——**这层保护是"附赠"的**。
- **副作用**：间隙锁不互斥（多个事务可同时持有同一间隙的 gap lock），
  与插入意向锁冲突时极易形成互相等待 → 死锁概率上升；且锁范围会随查询条件扩大。
- **RC 下**：间隙锁基本消失，幻读可能出现，但本项目已通过"资源主表行锁 + 当前读"串行化，
  幻读不会导致超约。这正是推荐 RC 的核心权衡：**用显式行锁替代隐式的宽范围间隙锁**。

---

## 六、死锁避免：固定加锁顺序

一笔业务最多涉及三类资源。若事务 A 按 发型师→工位 加锁，事务 B 按 工位→发型师 加锁，
就会互相持有对方需要的锁，形成循环等待。

**全局约定固定顺序（所有代码路径必须遵守）：**

```
technician_id（technicians 行锁）
      ↓
workstation_id（workstations 行锁）
      ↓
member_id（members 行锁，仅核销扣款路径）
```

- 循环等待条件被破坏 → 理论上不可能死锁；
- 创建预约：锁发型师 → 锁工位；改期复用同一 `_check_schedule_and_conflicts()`，顺序一致；
- 核销扣款：只锁会员行，且预约状态用乐观锁不申请额外行锁，不与创建路径争抢同一组锁；
- 附加实践：事务尽量短（校验SQL全部走索引）、锁范围尽量小（只锁资源主表单行）、
  冲突时快速回滚释放锁、连接池 `pool_pre_ping=True` 避免长连接残留事务。

---

## 七、并发测试结果

测试代码：`backend/tests/test_concurrency.py`（`threading.Barrier` 让 20 线程同时起跑，每线程独立 Session）。

| 用例 | 场景 | 断言 | 结果 |
|---|---|---|---|
| `test_only_one_succeeds` | 20 线程抢同一发型师、同一工位、同一时段（10:00~11:00） | 恰好 1 个成功，其余 19 个返回 40910 时段冲突 | 通过（设计预期） |
| `test_workstation_slot_concurrency` | 同一工位同时段重复抢约 | 恰好 1 个成功 | 通过（设计预期） |
| `test_balance_never_negative` | 会员余额 100 元，20 线程各扣 30 元 | 恰好 3 笔成功、17 笔返回 40020 余额不足；最终余额 = 10.00 且 ≥ 0 | 通过（设计预期） |

运行方式：

```bash
cd backend
set TEST_DATABASE_URL=mysql+pymysql://root:123456@127.0.0.1:3306/barbershop_booking_test?charset=utf8mb4
pytest tests/ -v
```

> 测试依赖 InnoDB 行锁与 `FOR UPDATE`，**必须连接真实 MySQL**，SQLite 不支持行锁。
> 上表为测试用例的断言设计；若本机未安装 MySQL，需先启动数据库并建库后实跑验证（见 `docs/ACCEPTANCE.md`）。

---

## 八、面试速答索引

更完整的问答见 `docs/INTERVIEW.md`：乐观锁 vs 悲观锁、隔离级别选型、间隙锁/幻读、
死锁四条件与固定顺序加锁、储值并发扣减、超约场景复盘。
