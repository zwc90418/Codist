# 只读复审（r4）：DRW-0016 / T10 + T11

你是**只读评审者**。不要修改任何文件，不要跑测试套件（会挂死），不要 Git。
前三轮：`codex-r1.md`（0/6/3）、`codex-r2.md`（0/2/2）、`codex-r3.md`（0/1/0）。

## r3 的 1 条与已做的修法

**P1 注册投影只保留旧 revision，旧版掩盖新版缺失**（`review_checks._latest_drawings`）：

- 现在先读账本的 `drawing.validated`，按 `payload.revision` 求每张图纸的**账本最新
  revision**；再与 `drawings/REGISTRY.json` 的最新 revision 比较。
- 账本有、注册表没有任何版本 → `E_RUBRIC_FACTS_UNREADABLE`（保留原句）。
- 两边都有但 `projected != validated`（投影落后/不一致）→ `E_RUBRIC_FACTS_UNREADABLE`，
  消息点名 `rev<账本>`、`rev<投影>` 与“注册投影落后/不一致”。
- 快照按注册投影的最新 revision 读；缺失/损坏仍然拒。
- 核：`PrdDelta.test_c3` 新增“账本 rev2、注册表 rev1”的反例（断言 code、
  `rev2`、`注册投影`）；原有坏注册表、删 `plan.arch` 反例不变。

## 要做的核对

1. 上述修法是否真的堵住“同 id 旧版仍在、最新版投影缺失”：`_latest_drawings` 的
   比较键是否是**账本最新 revision vs 注册投影最新 revision**，而不是“id 是否存在”。
2. 会不会误伤：全新仓库/没有账本（`verified_events()` 返回空）时不报错；注册表有
   版本但账本没有 `drawing.validated` 的夹具（如 `_arch_root`）不因此被拒。
3. 回归检查前三轮修过的 12 条是否仍然成立（尤其：显式 null、有序列表序列化、
   `_merge_problems` 保留 payload、里程碑 `problems[]`、fundamental 的
   `fundamental:true`、图纸产品 schema fail-closed、ARCH layer/component 归属）。
4. 六项原始要求复核（固定码/证据、档位与影响面、fundamental、N4/AC/@6、两条探针、
   既有测试与既有 `bind_inputs`/`validate_report` 语义）。
5. 无墙钟：`review_rubric` / 新增 `review_checks` 判定路径不得有 `datetime.now` /
   `time.time`；`RULES` 码数（应为 40）与每个码的非空 `fix`。

## 输出格式

```
VERDICT: <pass | pass-with-notes | fail>
P0: <n> 条
P1: <n> 条
P2: <n> 条

## P0 / P1 / P2
- <path>:<line> — <问题> — <怎么改>
## 逐项核对
1. ...
```

只读：不要写文件、不要跑测试、不要 Git。
