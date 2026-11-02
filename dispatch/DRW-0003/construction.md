# DRW-0003 施工计划（M1 事件级收口）

> 依据：`drawings/DRW-0003.md` rev3（已注册，seq 74）。授权：operator 2026-11-02 选择“先施工 DRW-0003”。
> 施工：DSH 子代理（每个任务一个 worker）；评审：codex `gpt-6-astra` / high，只读。

## 1. 顺序与依赖

| 任务 | 内容 | 依赖 | 状态 |
|---|---|---|---|
| T01 | `milestone.closed` 事件、能力表、payload 契约 | — | 待施工 |
| T02 | `closure_model` / `closure` 入口 + M1 正式收口 | T01 | 待施工 |
| T03 | 码面判定：不新增码（收据文档） | T02 | 待施工 |
| T04 | 冻结门：已收口里程碑不再收新 revision | T01,T02 | 待施工 |
| T05 | manual AC 判定按里程碑取 | T02 | 待施工 |
| T06 | 消费者读 `milestone.closed` + 声明闭集不变 | T01,T02 | 待施工 |
| T07 | 收口 e2e 与总收据 | T01–T06 | 待施工 |

严格串行：上一个任务验收通过再派下一个。T02 的 C-03 会在真账本写 M1 的 `milestone.closed`，
之后 T04–T07 的证据都要在“M1 已收口”的新事实上跑。

## 2. 每个任务的五步协议

1. **任务书**：`dispatch/DRW-0003/<task>/prompt.md`，自包含（合同要点、必须读的文件、交付物、证据命令、禁止项）。
2. **worker 施工**：DSH 子代理；只改本任务声明的文件 + 收据；不提交；不碰 `drawings/`、`prd/`、`ledger/`。
3. **督导独立复跑**：我自己跑 `done_when.evidence` 的每条命令，不看 worker 的回执当证据；再跑全量 discover。
4. **codex 只读评审**：
   ```text
   codex exec --sandbox read-only --skip-git-repo-check -C <仓库根> \
     -m gpt-6-astra -c model_reasoning_effort="high" \
     -o <仓库外日志> < prompt 文件
   ```
   评审 prompt 只看本任务 diff + 合同 + 证据，要求 P0/P1/P2 分级；结论写“能收/不能收”。
5. **逐条处置 + 验收**：P0/P1 必须修；P2 可登记欠账。写 `dispatch/DRW-0003/<task>/review.md`，
   记录命令→退出码、评审原文摘要、处置、残留风险；然后提交本任务精确文件。

**任务验收的账本形态**：本图施工期账本还没有 `task.*` 事件（那是 DRW-0004/T01 的交付）。
所以本图的“accepted”是文档级事实，写在 `review.md`，与 M1 时期的做法一致；G-4 不因此关闭。

## 3. 已知的附带改动（授权口径）

- **T01 会撞上写死的 31**：`tests/test_capability_table.py:36` 与 `tests/test_ledger_schema.py`
  把事件闭集规模写死为 31。加第 32 类 `milestone.closed` 必须把它们改成从 `len(EVENT_TYPES)` 派生。
  这两个测试的属主是已收口的 DRW-0001/T01，本图未声明；按“附带动手”处理，记入 T01 收据，不改产品语义。
- **T04/T05/T06 的既有测试**若钉住旧行为（没有冻结门、manual 只读 M1、里程碑门只读落盘文件），
  以合同为准改测试；每条附带动手都要在收据里点名。

## 4. 停止条件（worker 只申请，不自裁）

worker 遇到以下任一情况必须停下并写 `propose(repair | fix-only | continue)`，不得自行改合同：
- 合同与已注册事实矛盾（例如 acceptance 要求无法从 PRD/图纸推出）；
- 需要改本任务未声明的模块或已受理任务的 traces/断言；
- 证据命令在当前仓库不可执行（缺夹具、依赖网络、需要交互）。
