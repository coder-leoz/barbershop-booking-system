# 简历文案（理发店会员预约系统）

> 用法：直接复制「精简版」到简历项目经历；「展开版」用于面试口述与追问准备。
> 数字指标（QPS、并发量、响应耗时）请按自己实测结果填写，**不要编造**。

## 一、精简版（简历正文，推荐）

**理发店会员预约平台** ｜ 全栈开发 ｜ FastAPI + MySQL + Vue3

- 开发理发店会员预约平台，后端基于 FastAPI 对接 MySQL，设计**会员、发型师排班、服务项目、工位、预约、储值消费**等 8 张数据表，实现会员等级折扣、储值余额、预约状态机与消费流水；
- 基于 **MySQL 事务 + `SELECT ... FOR UPDATE` 悲观锁**解决同一发型师、同一工位并发超约问题；改期/取消使用 **`version` 乐观锁**防并发覆盖；储值扣款通过行锁串行化 + 余额条件校验 + `CHECK(balance>=0)` 约束，防止并发扣成负数；
- 为预约表建立 **`(technician_id, start_time, end_time)`、`(workstation_id, start_time, end_time)` 时间区间索引**，配合 `existing.start_time < new_end AND existing.end_time > new_start` 区间重叠条件优化时段冲突查询，覆盖烫染 2~4 小时长项目；
- 实现 **JWT 登录与角色鉴权**、统一响应结构与全局异常处理、预约状态流转（预约 → 到店 → 服务中 → 完成/取消/爽约）、预约记录多条件分页查询与日历接口；
- 前端基于 **Vue3 + Element Plus + Pinia + Axios** 完成**发型师日历视图**（横轴时间 / 纵轴发型师）、预约表单（选项目自动带出时长与会员价、自动计算结束时间）、改期取消与**409 冲突原因提示**、Axios 拦截器自动携带 JWT 与 401 跳登录；
- 编写 **pytest + threading 并发集成测试**：20 线程抢同一发型师同一时段断言仅 1 单成功；同一会员并发扣款断言余额不为负。

## 二、展开版（面试口述 / STAR）

**背景（S）**：理发店的服务时长差异极大——洗吹 30 分钟，冷烫 3 小时、热烫 4 小时，且总监级发型师在整点是抢约热点。单纯用"同一开始时间唯一索引"挡不住 10:30 插入的短项目，热门时段容易超约；同时完成核销要按会员价 × 等级折扣扣储值，多终端同时扣款有把余额扣成负数的风险。

**任务（T）**：设计一套保证「发型师不超约、工位不重复占用、余额不为负」的并发方案，并交付可跑通的前后端。

**行动（A）**：
1. **建模**：8 张表，`appointments` 作为关系中枢绑定会员/发型师/工位/项目与时间段；会员余额与 `version` 同表，消费流水单独留痕便于对账。
2. **冲突判定**：用半开区间重叠条件 `existing.start_time < new_end AND existing.end_time > new_start`，排除 `CANCELLED/NO_SHOW`；建两条复合索引让查询走索引范围扫描。
3. **并发控制**：创建预约在单事务内依次校验排班、会员时段，再 `FOR UPDATE` 锁 `technicians` 行与 `workstations` 行，持锁做冲突查询后插单；冲突统一 409。预约插入前"要锁的行不存在"，因此锁资源主表固定行充当互斥锁。
4. **死锁与隔离**：全局约定 `technician_id → workstation_id → member_id` 固定加锁顺序破坏循环等待；推荐 READ COMMITTED 以减少 RR 间隙锁带来的阻塞与死锁，关键判断全部用当前读而非快照读。
5. **资金安全**：核销扣款锁会员行串行化，余额不足返回 400，同事务写 `consumption_records`，加上 `CHECK (balance >= 0)` 三层兜底；状态流转用 `version` 乐观锁，影响行数 0 即提示"预约已被修改，请刷新"。
6. **前端与验证**：日历视图按发型师分组渲染占用块，表单联动项目时长/会员价/结束时间，Axios 拦截器统一展示 409 冲突原因；编写 20 线程并发抢约与并发扣款测试。

**结果（R）**：20 并发抢同一时段仅 1 单成功；余额 100 元、20 并发各扣 30 元时恰好 3 笔成功、最终余额 10 元且不为负；改期与取消并发不会互相覆盖。

## 三、一句话亮点（自我介绍用）

> 这个项目最有价值的部分是并发控制：我用 `SELECT FOR UPDATE` 锁发型师和工位两张资源表把"先查后插"串行化，配合时间区间索引解决烫染长项目超约；余额扣减用行锁 + `version` 乐观锁 + 数据库 CHECK 三重保障，并按固定顺序加锁避免死锁。

## 四、简历用词与代码实现的对应表（防止被问穿）

| 简历表述 | 代码位置 | 实际情况 |
|---|---|---|
| 悲观锁防超约 | `repositories/appointment_repo.py: lock_technician / lock_workstation` | `SELECT ... FOR UPDATE` 锁资源主表行 |
| version 乐观锁 | `services/appointment_service.py: _optimistic_update / reschedule / cancel / arrive / complete`、`services/member_service.py: recharge` | `UPDATE ... WHERE version=?` 看影响行数 |
| 余额不为负 | `deduct_balance()` + `CHECK(balance>=0)` | 扣款路径是行锁 + `version` 递增；充值路径是纯乐观锁 |
| 时间区间索引 | `sql/init.sql` 中 `idx_tech_time / idx_ws_time` | 三个复合索引已建 |
| 并发测试 | `tests/test_concurrency.py` | 20 线程 + `threading.Barrier`，需真实 MySQL |

> 面试若被问"余额到底是乐观锁还是悲观锁"，如实回答：**充值与状态流转是纯 `version` 乐观锁；核销扣款因涉及真实资金，额外叠加 `FOR UPDATE` 行锁串行化避免重试导致重复扣款**，比单一方案更严谨。
