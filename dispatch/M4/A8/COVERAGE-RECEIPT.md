# A8 全链覆盖收据

> 2026-11-06 · HEAD `12d18e1`（A8 任务书提交；派工基线 `08de323`）· 分支 main · **只读**
> 账本 **176**（A8 自身 **0** 事件；A7 的 43 条测试使 M4 证据再次漂移，督导以 `closure confirm` 重收口 **seq176**）
> 全量 **2147 tests OK**
> 复跑：`py -3 dispatch/M4/A8/coverage_check.py`；结构化结果 `coverage.json`

## 一句话结论

主链五阶段（需求讨论 → PRD → ARCH → 里程碑 → 图纸）**能力齐备**，25 条机器门禁
**全部 exit 0**；REQ 101 里 **85 条已被已注册图纸认领**，余下 16 条落在 M5/M6 计划内
（不是缺口）。**agent 评审归 M5、6 条作者体验归 M6**，本轮不做。

## 五阶段表

| 阶段 | 能力（一句话） | 入口命令 | 本次 exit | 覆盖证据（测试模块 / 账本事件） |
|---|---|---|---|---|
| 需求讨论 | 锚点判定 + claim 门禁，注册前不留白 | `codist.sources check`／`… --prd prd/PRD-0001.md`／`codist.claims check --strict` | 0／0／0 | 11 个测试模块；账本 `prd.registered` 19 |
| PRD | 机器块字段与可达性校验 + revision 扫描 | `codist.prd check prd/PRD-0001.md`／`codist.prd_revision scan` | 0／0 | 10 个模块；`prd.registered` 19（rev19） |
| ARCH | 架构声明校验 + 影响面判定 | `codist.arch check arch/ARCH-0001.md`／`codist.impact status` | 0／0 | 23 个模块；`arch.registered` 2（rev4） |
| 里程碑 | 计划与 PRD/ARCH 一致 | `codist.milestones check`／`codist.plan --check` | 0／0 | 9 个模块；`milestones.confirmed` 21 |
| 图纸 | 13 张已注册图逐张自检（不写盘） | `codist.drawing check --stage list drawings/DRW-xxxx.md` ×13 | 0 ×13 | 19 个模块；`drawing.validated` 95 |
| 账本／收口 | 链自检 + 评审债务 + 收口对账 | `codist.ledger verify --full`／`codist.review_debt check` | 0／0 | 18 个模块；`milestone.closed` 12 |

图纸另有 `codist.drawing registry rebuild --check`：**95 条 registry 与账本一致、0 diff**（exit 0）。
13 张图的 md revision 与 `drawing_hash` **全部**等于注册值（脚本逐张核对）。

`prd check` 另打印 **11 条 `E_AC_UNREACHABLE` warn**（AC-13/16/18/21/23/24/26/28/41/49/73），
全部指向 M5/M6 尚未实现的模块/测试（`codist.review`、`codist.supervisor` 等），
exit 仍为 0；这与“未覆盖 24 条 AC 属 M5/M6”是同一事实，不是本轮缺口。

## 覆盖数字（脚本从 PRD / 图纸 / 计划现算）

| 里程碑 | REQ 总数 | REQ 已覆盖 | REQ 未覆盖 | AC 总数 | AC 已覆盖 | AC 未覆盖 |
|---|---:|---:|---:|---:|---:|---:|
| M1 | 32 | 32 | 0 | 41 | 41 | 0 |
| M2 | 24 | 24 | 0 | 24 | 24 | 0 |
| M3 | 17 | 17 | 0 | 19 | 19 | 0 |
| M4 | 12 | 12 | 0 | 17 | 17 | 0 |
| M5 | 11 | 0 | 11 | 16 | 0 | 16 |
| M6 | 5 | 0 | 5 | 8 | 0 | 8 |
| **合计** | **101** | **85** | **16** | **125** | **101** | **24** |

**为什么“未覆盖”不是缺口**：这 16 条 REQ / 24 条 AC 全部是
`docs/plan.milestones.json` 里 M5（评审闭环）与 M6（接入与汇报）的计划内需求；
**M1–M4 的 REQ/AC 已被已注册图纸 100% 认领**（85/85、101/101）。脚本的判定口径是
“未覆盖项必须落在尚未收口的里程碑”，不是拿数字凑平。

## 不覆盖清单（明说）

- **agent 评审**（M5，不做）：`review.jsonl`、17 个评审码、p0–p3、`accepted` 都还没有。
  `reviews/` 只有 **4 个 placeholder**、`REVIEW-DEBT.json` **16 条未清**——这是
  “占位 / 债务”，**不是“已评审”**。
- **6 条作者体验**（M6，不做）：`prd confirm`、`register --json`、作弊开关惯例、
  任务断言不写死版本、DRAWING 样例、L1.5。
- **占位仍在**：PRD rev19 / ARCH rev4 / DRW-0014 是待评审占位，未冒充已评审。

## 收口对账（不抄 `docs/closure/M4.json`）

- 账本最新 M4 `milestone.closed` 是 **seq176**，payload 的 `evidence_digest` =
  `b5e51ec8…`；`docs/closure/M4.json` 的 `ledger_seq=176`、`evidence_digest` 与之一致。
- 用投影里的 **59 条 evidence 重算**：`evidence_digest` = `b5e51ec8…`、
  `content_digest` = `d34f5447…`，与文件记录逐字一致。
- 注意：事件 payload 只带 `evidence_digest`（`content_digest` 不在事件里），所以后者是
  “从投影证据重算”，不是从事件抄来。
- seq175 是 A3 后的重收口，seq176 是 A7 的 43 条测试后的重收口；两次旧事件都原样保留为历史。

## 复跑方式

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'
py -3 dispatch/M4/A8/coverage_check.py
```

- 只读；只写 `dispatch/M4/A8/` 下的 `coverage.json` 与 `logs/`。
- `--json` / `--logs` **只允许指向 `dispatch/M4/A8/` 内**；写入前逐个枚举本次会写到的
  全部文件（含 `logs/` 子文件），对 `..` / 符号链接 / 硬链接一律拒绝，越界在**运行前** exit 3。
  实际写入用“同目录临时文件 + `os.replace`”，即使目标被预置成链接也只替换目录项。
- `--with-closure`：额外真跑 `codist.closure check --milestone M4`（约 4 分钟、只读），结果并入判定；默认不跑。
- 只读工作区（如评审沙箱）里 `codist.plan --check` 打不开 `ledger/.lock` 时，脚本改用同一
  `derive/render` 的**无锁只读等价检查**，并保留原始失败记录（不跳过、不吞错）；本轮实跑未触发回退。
- 两次运行 `coverage.json` 除 `generated_at` 外**逐字节相同**（已实测）。

## 未验 / 风险

1. 默认**没重跑** `closure check --milestone M4`（约 4 分钟）：只做投影 ↔ 账本对账 + 摘要重算。
   A7 的 43 条测试曾使 seq175 的摘要漂移，督导已重收口 **seq176**（`event_digest_matches:true`）；
   现在 `--with-closure` 复跑应为 exit 0。默认命令的判定不依赖这次重跑。
2. `drawing check --stage full` 会要求签名并写产物/账本，本轮**不跑**；用 `--stage list` + `registry rebuild --check` 代替。
3. 图纸自检有 3 条 `RUN-DEBT` advisory（DRW-0005 ×2、DRW-0007 ×1，存量 help-flag / 裸模块，target M5）；exit 0，不改图。
4. 全量 unittest **2147 tests OK**（162.6s，日志 `logs/full-tests.txt`），不参与本脚本判定。
