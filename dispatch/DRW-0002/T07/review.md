# T07 复核与收口：关系层与干跑门禁

> 结论：**T07 收口（能收）。** 三轮施工（R1–R3）、三轮 codex 审查（第 11 轮不能收 2 p1、第 12 轮不能收 1 p1、第 13 轮**能收**、无 p1/p2）。
> 收口时态：**735 tests OK / 0 skip**；C-01…C-06 = **0/0/2/2/2/0**（C-03/04/05 首行分别是 `E_STEP_USES_LATER_ENTRYPOINT` / `E_BASELINE_MUST_NOT` / `E_MILESTONE_NOT_READY`）。
> **`--require-checks drawings/DRW-0002.md` = `pass`：六项检查器齐，注册锁打开**（这是 T07 真正的门槛意义）。
> 合同：`drawings/DRW-0002.md` rev14（`953991a6…`，账本 seq 60）；T07 代码 `435c578`…`0ee278b`。

## 1. 我独立复跑

| 项 | 命令 | 结果 |
|---|---|---|
| 全量 | `unittest discover -s tests -t .` | **735 OK / 0 skip** |
| C 表 | C-01…C-06 | 0/0/2/2/2/0，首行目标码 |
| 六项门禁 | `drawing check --require-checks drawings/DRW-0002.md` | `pass`（T06 收口时还是 `E_CHECK_MISSING: drawing_relations`） |
| 两图 | `drawing check drawings/DRW-0001.md` / `DRW-0002.md` | 都是 `pass` |
| 周边 | `plan --check`、`ledger verify --full`、`portability --all`、`doctor` | 全 0 |
| 越界 | `scope_drift`（基线 `a59eec3`） | **0 条** |
| 规模 | `drawing_relations.py` | **399 行**（< 400） |

## 2. 三轮审查的净结果

| 轮 | 判 | p1 | 我复现后确认 |
|---|---|---|---|
| 11 | 不能收 | baseline 擅自加 `@1` 豁免；重复编号/处置覆盖掩盖未处置 | 成立；我另找到 `rev1` 被 `rev10` 命中的子串洞，一并修 |
| 12 | 不能收 | `## 处置` 有多张表时只读第一张 | 成立（两种顺序只有一种报错） |
| 13 | **能收** | 无 | 只剩 1 条 p3（收据第 71 行残留旧口径） |

## 3. 我改的两处口径（都已写进 rev15 草稿）

1. **干跑门禁的适用面**：只在 `<root>/drawings/<drawing_id>.md` 存在且 hash 相同时判。起因是 worker 为了让夹具"只撞目标码"，给夹具图伪造了两份 `dispatch/DRW-9xxx/dry-run.md`——R1 直接把这做法打掉（假记录会让后人以为存在过干跑），改成窄适用面。
2. **`path_prefix` 归并**：同一 `path_prefix` 的多个模块 id 视为同一触达单元。这是实现给出的 false-negative，我接受它，但要求写进合同（rev15 的 T07 D-01），不能只是实现自由度。

## 4. 第 13 轮唯一 p3（收据文字）

`receipt.md:71` 还写着"重复号码按最后一次处置行覆盖"，与 R3 之后的"全体汇总从严"相反。**我已直接改准那一行**（不动代码、不动其他内容），因为这是文字与实现不一致，属督导可裁的收据口径。

## 5. 已知边界（写进收据 §3.3/§4，不算缺陷）

- 干跑解析是行级启发式：不识别代码围栏；没有缺口段落 = 零缺口（文件仍须存在）。
- 关系判据的签名只到"模块 + 子命令"：`codist.plan --write` 与 `--check` 视为同一入口（保守）。
- `baseline-with-mustnot.md` 的"放行"由 `check_relations` 直喂证明；CLI `drawing check` 会报 `E_CONFIRMATION_MISSING`（夹具不签名，避免把假图注册进真账本）。
- 夹具图不判干跑（见 §3）。

## 6. 结论

T07 交付到位：`drawing_relations.check_relations` 判三条关系、干跑门禁与 baseline 约束，六份夹具各自只撞目标码，本图与 `DRW-0001` 都不被自判红。**六项检查器齐，注册锁打开**——rev15 可以注册了。

**T07 收口。下一步 R15 批次（rev15 + PRD 复核）。**
