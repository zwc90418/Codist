# 第 9 轮报告（`fix-round-2026-11-04b`）：@5 契约落地，M2 收口停在 3/5 张图

> **结论先行**
>
> - **P0/P1/P2 已完成并提交**：多跳解析链设计（§9）、PRD rev17（REQ-90/AC-109，`prd.registered` seq121）、
>   `codist/drawing@5`（`resolution_by` 有序数组，两码进 8.16 闭集，`@1–@4` 只读兼容）。
> - **P3 完成 3/5 张图**：`DRW-0010` rev3（seq122/123）、`DRW-0008` rev3（seq124/125）、`DRW-0007` rev3
>   （seq126/127），audit 分别 **23/26/29 → 0**，`--stage full --require-checks` 均 `[]` 且幂等。
>   **`DRW-0003`（43）与 `DRW-0002`（126）一张都没动**（不留半张图）。
> - **P4 未做**：M2 的 7 张图还未全 0（0003=43、0002=126）；另外 closure L1 实测发现 `DRW-0008/T03/C-02`
>   退出 1（`codist.arch check ARCH-0001.md`：文件没有 `codist-arch` 机器块、路径也不存在），这是**注册门看不到、
>   收口层才暴露**的既有缺陷。此时写新 `milestone.closed` 会把未彻底冻结，故**没有重收口**。
> - **风险实验结论**：PRD 升 rev17 不会让已注册图全红——`drawing_prd.read_prd_block` 已按注册产物读历史版本；
>   改一字节后 9 张图 `--stage list` 仍全 `[]`。**REQ-37 不需要先做**。
> - 账本 120 → **127**：1 条 `prd.registered` + 3×（override+validated）。其中 PRD 注册那 1 条是 P1 指令要求、
>   不在“6+6+1=13”的清单里，故实数是 14 条新增（与派发预期的 133 差 1）。
> - 全量测试 **Ran 1234 tests OK**（起点 1214，新增 20 条 `tests/test_resolution_chain.py`）；六道门禁全 exit 0；
>   codex 只读复审已发起，但到轮末未回（无 `round9-codex.md`），故本轮**不声称已复评**；见 §5。

## 1. 每张图 audit 前后

| 图（里程碑） | 升级前 schema/rev | audit 前 | audit 后 | 本轮到 | 事件（override/validated） |
|---|---|---|---|---|---|
| DRW-0010（M2） | @2 rev2 | 23 | **0** | `@5 rev3` | seq122 / seq123 |
| DRW-0008（M2） | @2 rev2 | 26 | **0** | `@5 rev3` | seq124 / seq125 |
| DRW-0007（M2） | @2 rev2 | 29 | **0** | `@5 rev3` | seq126 / seq127 |
| DRW-0003（M2） | @2 rev13 | 43 | 43 | **未动** | — |
| DRW-0002（M1） | @2 rev21 | 126 | 126 | **未动** | — |
| DRW-0004（M2） | @4 rev3 | 0 | **0** | 未动（只读兼容） | — |
| DRW-0005（M2） | @4 rev5 | 0 | **0** | 未动（只读兼容） | — |
| DRW-0009（M2） | @4 rev2 | 0 | **0** | 未动（只读兼容） | — |
| DRW-0001（M1） | @2 rev25 | 119 | 119 | 未动（红线） | — |

三张升级图都做了同一组修复：补交付物 `req_refs`、让认领的 AC 被执行、按 REQ-90 声明有序
`resolution_by`、真走一次入口（`DRW-0010` 顺带把入口签名收敛为唯一命令）；未删任何 AC/REQ、未改
wiring 的 from/to 与负例、未缩 scope。`DRW-0010` 另把 PRD 升到 rev17 并把 REQ-90/AC-109 收进 scope+T04。

## 2. 契约与需求侧（P0–P2）

| 项 | 结果 |
|---|---|
| 设计 | `docs/M2-EXECUTABILITY-DESIGN.md` §9：语义、判据、上限（外部属主 8 跳）、失败方向、覆盖对照表 |
| 需求记录 | 新增 `reqdiscuss/codist/2026-11-04-multihop.md`（5 锚点：2 prd + 3 out_of_scope），旧锚点一字未动 |
| PRD rev17 | REQ-90 + AC-109（`verify.cmd={python} -m unittest tests.test_resolution_chain`），`confirmation.by=operator`、`at=2026-11-04T14:22+08:00`；`prd_hash=fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447`，产物 `prd/PRD-0001.rev17.json`；`prd/PRD-0001.rev16.json` 原样保留 |
| 契约 | `LATEST_SCHEMA=5`；创建形式 `resolution_by` 多跳必须数组、单跳保留字符串（只读兼容）；漏跳 `E_ENTRY_CROSS_AUTHORITY`、顺序/凑数 `E_RESOLUTION_ORDER`、重复/未知/自跳/超 8 跳/成环 `E_RESOLUTION_CHAIN`；`audit` 的 `as_if_schema=@5`；引用跳按最终 `@5` 入口整条链复核 |
| 计划 | `docs/plan.milestones.json` 与 `docs/MILESTONES.draft.md` 加 REQ-90→M2、钉 rev17。**没有写 `milestones.confirmed`**（事件预算不含它），文件是投影的原地更新，`milestones check` exit 0 |

## 3. 提交清单（从旧到新）

| 提交 | 内容 |
|---|---|
| `7fb8b8e` | P0 设计 §9 |
| `60eebd5` | P1 PRD rev17 + reqdiscuss/coverage/claims + plan/draft + rev17 产物（seq121） |
| `d146742` | P2 `codist/drawing@5` + 两码 + audit + `tests/test_resolution_chain.py` |
| `6f86a93` | DRW-0010 rev3（seq122/123） |
| `f7af393` | DRW-0008 rev3（seq124/125） |
| `73dc2ad` | DRW-0007 rev3（seq126/127） |
| `01df986` / `7205495` / `c6a2f6a` | 本报告 + blocked + codex 超时收尾（纯文档） |

## 4. 可复核收据（本轮末实跑）

| 命令 | 结果 |
|---|---|
| 9 张图 `drawing check --stage list --json` | 全 `[]`、exit 0 |
| `drawing audit` DRW-0004/0005/0009 | 0 findings（`@5` 只读兼容） |
| `drawing check --stage full --require-checks`（3 张新图） | 全 `pass`、复跑幂等（事件数不变） |
| `ledger verify --full` / `plan --check` / `claims check` / `sources check --prd` / `portability check --all` | 全 exit 0（portability：清理 0、冻结 69） |
| 全量 `unittest discover` | **Ran 1234 tests / OK**（每张图注册后各跑一次；0008 首跑有一次 `test_contract_e2e` 的 OWNERS 差异，单测与整仓复跑均绿，记为 flake） |
| `closure check --milestone M2` | `closed:true`、`event_digest_matches:false`、event seq108；**gap：`DRW-0008/T03/C-02` 实际退出 1**（见上） |

## 5. codex 只读复审

| 项 | 结果 |
|---|---|
| 轮次 | round9（提示 ``codist-review-evidence/round9-prompt.md``，输出 `round9-codex.md`） |
| 覆盖 | 本轮 6 个提交、@5 是否放宽 REQ-58、三张图注册真实性、账本预算、未缩范围、`discover` 口径第 6 次复核 |
| 状态 | **超时未回**：14:59 发起 → 15:12 轮末仍未产出 `round9-codex.md`（进程已终止）。`.err`（636,856 B）是它自己的探测输出（可见在实测 `discover` 的 `-p/-s` 缺值形态），**不是评审结论**；本轮不声称“已复评/无 P0/P1” |
| 处置 | 下一轮第一件事：读 `round9-codex.md`；有 P0/P1 先修再复评（`round9b/9c-*`），然后才重收口 |


## 6. 下一轮从哪里继续

1. **先处置 `DRW-0008/T03/C-02`**（blocked B-2）：`codist.arch check ARCH-0001.md` 实测退出 1；要用**第 6 条 override**
   做 `DRW-0008 rev4`，把入口换成真实可过的命令（或先给 ARCH 文件补 `codist-arch` 机器块），再重跑 closure L1。
2. **DRW-0003 rev14 → @5**：43 条（25 交付物回指、5 AC 走查、2 入口 `resolution_by`、2 E2E 签名、1 步骤命令、2 wiring 未走）。
3. **DRW-0002 rev22 → @5**：126 条 + handover `capability_ref`（REQ-62→REQ-70）+ B-2 的 scope/T11 处理；
   **需要 operator 书面确认“完整升版包含把 REQ-73/AC-92 移出 M1 图的 scope 与 T11 traces”**（见 blocked B-1）。
4. 两张图审计全 0 后：`closure check` → `closure confirm --milestone M2`（新 `milestone.closed`，对齐
   `event_digest_matches:true`，旧 seq108 标历史）→ 再 check。
5. P5 文档收尾（TODO/设计 §8/评审 §5/HANDOFF）。

## 7. 本轮没做 / 明确欠账

- `DRW-0003`、`DRW-0002`：未开始（不留半张图）。
- M2 重收口：未做（前置未满足）。
- P5 文档收尾：未做（随重收口一起做）。
- `DRW-0001`（M1）重签、claims 条款级细判：保留欠账（owner=supervisor，到期=重收口后第一个维护轮）。
