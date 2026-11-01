# T08 复核：PRD 侧契约（督导，2026-11-01）

> 对象：`dispatch/DRW-0002/T08`。施工者：DSH 子代理 `e405a124`（干净上下文）。
> 结论：**能收**。C-01…C-06 全 0；全量 **799 tests OK / 0 skip / 0 failure**；九道门禁全 0；codex 三轮只读评审判「能收」（第三轮原话）。
> 本文是判据：改 T08 的代码或收据前先读这里的三轮评审与 §4 的已知边界。

## 1. 评审配置（操作员指定）

| 项 | 值 |
|---|---|
| 供应商 | `稳定`（codex `model_providers.custom`，`https://xxapi.info/v1`） |
| 模型 | `gpt-6-astra` |
| 思考强度 | `high` |
| 沙箱 | `--sandbox read-only`（只读；评审未改任何仓库文件，未 commit/push） |
| 命令 | `codex exec --sandbox read-only --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high - < <prompt>` |
| 日志 | 仓库外 `F:\codist-review\t08-review{,2,3}.log`（不入库） |

## 2. 三轮

| 轮 | 范围 | 结论 | 发现 | 处置 |
|---|---|---|---|---|
| 一评 | `6ade51a..4d35677` | 不能收 | **P1**：coverage 缺条目/缺 verdict 时 `check_baseline` 得 `None`，`_snapshot` 却写 `pending` → 旧基线 `prd` 锚点可被静默降级；P2：`retired` 接受单 dict、`--project` 拿全仓基线比 | 修轮 R2（`7f2d011`） |
| 二评 | `4d35677..d381fae` | 不能收 | P1 已堵（缺条目/缺 verdict/非法字符串/空白/降级都退 2、旧 bytes 不变）；新发现：`verdict` 为数组/对象时 `not in VERDICTS` 抛 `TypeError`，CLI 退 1 而非 2 | 修轮 R3（`9f8bc4e`） |
| 三评 | `d381fae..f7a2194` | **能收** | 未发现阻断；复核 76 组内存用例 + 40 次真 CLI，零写入 | 收口 |

两处阻断都不是误报：督导在修前各自复现过（`check_baseline(old, anchors, {})` 返回 `[]` 且快照写 `pending`；`check` 遇 `verdict: []` 抛 `unhashable type: 'list'`）。

## 3. 督导自验（不是转述收据）

| 检查 | 结果 |
|---|---|
| C-01 `tests.test_anchor_baseline` | 0，22 tests |
| C-02 `sources baseline --write` | 0，`无变化`（幂等） |
| C-03 `sources check --prd` | 0，`全部章节都有判定` |
| C-04 `tests.test_prd_checks` | 0，66 tests |
| C-05 `tests.test_sources` | 0，54 tests |
| C-06 `prd check` | 0，**16 条** warning，全 `E_AC_UNREACHABLE`（AC-76 转可达，R1.1） |
| 全量 `discover` | **799 OK / 0 skip**（派工前 757） |
| 其余门禁 | 两图 `drawing check` pass；`plan --check`、`ledger verify --full`、`milestones check`、`doctor`、`portability --all`（清理 0 / 冻结 69）全 0 |
| 基线确定性 | `docs/anchors.baseline.json` 与 `--write` 输出逐字节一致（SHA-256 `5DF7FD6F…E154C2`，234 锚点） |
| 类型闸 | `None/7/True/""/"   "/[]/{}` 七种输入：`check` → `E_SRC_BAD_VERDICT`；写路径 → `E_ANCHOR_MISSING`；均退 2，不崩 |

## 4. 已知边界（收口不等于没有边界）

- **术语表在真实 PRD 上惰性**（G-49）：rev11 没有术语表段落，祖父条款让它不报。AC-57 的机器收据由夹具证明；真实 PRD 补表是 PRD rev12，需 operator 确认。**不许说成“PRD 已被术语约束”。**
- **码表同步手工**（G-50）：`len(CODES)` 写死，新增码要同步 `docs/PRD.draft.md` 与计数；T08 只按 R1.2 做了 29→31。
- **`retired` 是 T08 才补的**（G-51）：此前 `VERDICTS` 无 `retired`，REQ-60 的 retired 判定不可表达；现补形状校验 `E_SRC_RETIRED_INCOMPLETE`。作废锚点必须保留正文并标注，物理删除仍会被 `E_SRC_UNKNOWN_ANCHOR` 拒。
- **`prd register` 不加载锚点基线**：D-04 只要求 `sources check --prd`；注册口的覆盖门禁仍是 `gate_findings`（只走 coverage）。要统一接入是后续任务，别在 T08 里复制判定。
- `--project` 的比较范围按锚点 id 的 `<project>/` 前缀收敛；跨项目锚点不会被误报。

## 5. 写权限与附带改动

- 授权内：`prd.py`、`prd_checks.py`、`sources.py`、`docs/anchors.baseline.json`、`tests/test_anchor_baseline.py` + 5 份夹具、两份本任务测试。
- **R1/R1.2/R1.4 附带动手**（`scope_drift` 恰好 4 条，无第五个）：`src/codist/codes.py`（两个术语码）、`src/codist/sources_model.py`（`E_ANCHOR_MISSING`、`retired`、`E_SRC_RETIRED_INCOMPLETE`、类型闸）、`docs/PRD.draft.md`（码表两行 + 27→29 + 变更记录）、`tests/test_codes_have_fix.py`（29→31）。裁决见 `ruling-r1.md`。
- 未改：`prd/PRD-0001.md`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、`prd_schema.py`、`prd_consistency.py`。

## 6. 收口判定

T08 的 D-01…D-05 全部落地，C 表全绿，两轮 codex 阻断项都在 T08 内修完并复评通过。**T08 可收**。

留给后续：AC-57 的人工半（要不要先补 PRD rev12）、T09、T10、旧机凭据。
