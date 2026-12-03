# DRW-0056/T02 · R47 修复轮（按 astra-r45：P0=0 / P1=4 / P2=3）

本班职责：把 `dispatch/DRW-0056/T02/astra-r45.md` 的 **4 条 P1 + 3 条 P2** 修到 P0/P1 = 0。
只修这七条，不扩范围、不做新设计。HEAD `f8bb8ac9`，工作树应干净。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

## 1. 四条 P1

**P1-1 跨版本 ARCH 前报被误拒（真 bug，先修它）。**
已注册 rev1、rev3，rev2 未注册；rev1/rev3 都引 `REQ-01`，rev3 新增 `REQ-02`。
`document_receipt_inputs` 按“最近的已注册前版 rev1”生成 rev3 的 delta scope，但 `_history_materials`
与 `_verify_prior_node` 却固定取 `rev - 1`：读不到 rev2 → 前者关闭权威行比较、后者用空前版重算 scope
→ 未变的 `REQ-01` 被当成应审项 → **合法前报失去继承资格**。
**修法**：从已有的 `prev_revs` 统一取“小于目标版本的最大值”，签发与读后重放**共用同一个前版**；
不许两处各算一次。定位 `review_checks.py:1390`、`:1597`、生产端取前版 `:1740`。
新增用例：`rev1 / rev3（rev2 未注册）` 的正例——rev3 继承 rev1 的 `REQ-01`、只派发 `REQ-02`；
外加“rev1 缺失 → 不继承但也不误判成变化”的对照。

**P1-2 零片证据仍能取得读取凭据。** 通过前报的 `evidence_shards` 清空 + 主报告 `shard_count=0` +
`shards_sha256` 改空列表摘要 + 重绑收据：长度/逐项/汇总检查全过；若同时缺规范 `.raw`，
历史入口直接给 `missing_snapshot`，把“已知缺全部证据”的前报送进可降级路径。
**修法**：签发前要求 `shard_count >= 1`（生产端即使无应审项也生成一个空分片，见 `doc_review.py:120`），
拒因定位到 `/input/doc_receipt/evidence_shards`。新增用例锁 **零签发 / 零 `.raw` 读 / 零派发**。

**P1-3 非执行重建接受布尔展示行。** 权威摘录含第 1 行时，把收据里的 `1` 换成 JSON `true` 并重绑：
`_replay_upstream_lines` 的两个分支都用容器相等比较，`[True] == [1]` 成立；仅摘录分支还对调用方行号
`int()`，进一步掩盖类型错误。**修法**：两条分支复用签发器的**同一个纯行号校验**（先核非布尔正整数 +
严格递增，再与权威行逐项比较），删掉 `int()` 强转。定位 `review_checks.py:1323`、`:1326`、
签发器侧 `doc_receipt_binding.py:252`。新增用例：`[true]` / `["1"]` / `[1.0]` 三种变体全部拒，
且断言目标 finding 路径。

**P1-4 三条既有负例在目标检查失效时仍绿灯（测试要绑到目标矛盾上）。**
`test_doc_review_run.py:2064`、`:2069`、`:2106` 一带：“正文分片 SHA 错误”只改收据、沿用原 exec 与宿主摘要，
先命中 `/input/doc_receipt/exec`；“缺中间分片执行”和“成功退出却标失败”只断通用 stale 码。
**修法**：分别重绑对应 exec 事实与宿主摘要，使**目标矛盾成为唯一拒因**，并断言**具体 finding 路径**。
不许放宽既有断言，只许把夹具改到能到达目标分支。

## 2. 三条 P2（也修，都很小）

**P2-1** 带 `prior_artifact_raw` 的历史里程碑仍重复派生材料（`_history_materials` 拿到原文与 scope 后又被
确认事件 pins 覆盖 `block`，且始终不设 `source_sha`；`_verify_prior_node` 再解析一遍）。
**修法**：分别保留“已核原文块”和“事件 pins”，比较一致后复用原文摘要/scope/摘录；把该路径纳入
R45 的求值次数用例（现在只覆盖图纸）。定位 `review_checks.py:1360`、`:1588`、`:1471`、`tests:7396`。

**P2-2** 跨图取证还有丢 `StoreError` 原因/路径的分支：显式版本依赖时 `registered_content_hash_for`
抛错被固定成 `/input/pins`；另一分支吞异常改试最新版。**修法**：在会话取证边界区分
“该版本不存在”与“注册事实不可核”，后者把 `exc.path` / `exc.detail` 原样送进共用拒因。
定位 `doc_receipt_binding.py:150`、`:155`、`review_checks.py:1319`。

**P2-3** `review_checks.py:1319` 是**一行多语句**（条件 + 追加 finding + return 同物理行），
违反本轮排版约束。展开成普通 `if` 块（预算够）。

## 3. 预算（`doc_receipt_binding` 只剩 8 行、`doc_materials` 9 行、`doc_facts` 4 行）

| 文件 | 现 | 硬顶 | 说明 |
|---|---|---|---|
| `review_checks.py` | 1784 | 1817 | +33 余量；P2-3 展开 + P1-1 统一前版会吃掉一些 |
| `doc_receipt_binding.py` | 392 | 400 | **只剩 8 行**；P1-2/P1-3 需要加校验时，从 `review_checks` 把等量的比较代码**搬进来**抵扣 |
| `doc_materials.py` | 391 | 400 | 9 行 |
| `doc_facts.py` | 396 | 400 | 4 行（别往这加） |
| `doc_delta.py` 369 / `doc_snapshot.py` 370 / `doc_review.py` **400** | | 400 | Δ0 |

不许压行、不许一行多语句、不许删解释性注释、不许抬上限。

## 4. 验收（落 `run/r47/`，先红后绿）

| # | 命令 | 判据 | 证据 |
|---|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | `Ran N … OK`（N = 48 + 本轮新增） | `run/r47/01-doc.out` |
| C-2 | `-m unittest tests.test_m6_review` | 66 OK | `run/r47/02-m6.out` |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 OK | `run/r47/03-regression.out` |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0（两条预期告警） | `run/r47/04-arch.out` |
| C-5 | `git diff --check -- src/codist tests` | exit 0 | `run/r47/05-diff-check.out` |
| C-6 | 八文件行数 | 全在硬顶内 | `run/r47/06-budgets.out` |

红证据：`run/r47/10-red-p11.out`…`16-red-p23.out` 各一条，证明新断言在**改实现之前**确实红。

## 5. 硬规矩

不 commit、不动账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`、不跑 `arch register`、不碰
`dispatch.py`/`submit.py`/`tests/test_m10_cross_dispatch.py`、不跑评审、不开宿主 Goal。
每项最多试 2 次；不成就写 `blocked-r47.md`。

## 6. 报告（`dispatch/DRW-0056/T02/report-r47.md`，首行 `STATUS: done`）

逐条：旧行为 → 修法（函数:行）→ 新增/重绑用例名 → 目标 finding 路径 → 红证据文件；
另附八文件行数、C-1…C-6 尾部输出、以及**“P1-1 的前版取值现在只有一处”**的证据（谁调用、在哪一行）。
