# 独立只读评审：DRW-0002 rev26（A①-5）

你是独立评审者，只读、不跑测试套件、不写仓库。评审对象是 `drawings/DRW-0002.md` 的
**rev26 机器块 + 正文**（`codist/drawing@7`），以及它对本轮 6 条 finding 的处置。
仓库根：`F:\codist`。不要执行 `py -m unittest` / `discover` / 任何会写盘或注册的命令；
需要核对规则时读 `src/codist/` 的判定实现（尤其 `drawing_checks.py`、
`drawing_task.py`、`drawing_selfproof.py`、`drawing_arch.py`、`drawing_relations.py`）。

## 背景

- `reviews/DRW-0002.rev25.review.json` 结论 fail：P1×3（F-01/F-02/F-03）+ P2×3
  （F-04/F-05/F-06）。
- 本轮把图从 `@6` rev25 迁到 `@7` rev26，重钉 PRD rev33
  （`133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`）与 ARCH rev19
  （`9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d`）。
- `@7` 的机械规则：每步 `do`/`intent`/`expect`；每个交付物
  `infrastructure{owner,reason}`（本图统一用 infrastructure，不用 produces）；
  步骤引用的测试/夹具必须有交付物 `name` 或 `created` 覆盖；每条 wiring 的
  `negative` 绑 `error_code`；每个入口至少一条出边。
- 干跑记录：`dispatch/DRW-0002/dry-run.md` 的 `## rev26 干跑`（逐命令结果在
  `dispatch/A1-DRW-0002/run/dryrun/`）。

## 必须逐条核对

1. **F-01**：T07 C-05 与 T12 C-01（以及其余 CLI 负例步骤）是否真的把负例收紧成
   「退出 2 **且** stdout 首行是指定 `E_*` 码」，命令能否真跑出那个码；任务级
   `expected`（T07 X-05、T12 X-01）是否同步。注意：真实工具把拒绝码写在 stdout，
   不是 stderr。
2. **F-02**：T10 C-16 是否做到「跳过即失败」（`skip` 时外层退 1），`expect` 是否是
   机器可判的事实；不要接受只写「跑 unittest」的旧形态。
3. **F-03**：T10 的 traces 是否按真实交付补了 `REQ-49`/`AC-65`，交付物 D-03 是否
   回指 `REQ-49`；改变是否只发生在真实交付面。
4. **F-04**：正文与机器块是否对齐：T10 C-01 是 `tests.test_plan`（不写真仓库）、
   C-18/C-19 是否进表、任务概览是否改成十二个任务、T01 的 C-01/C-12 等表行是否与
   机器块一致。
5. **F-05**：T12 的旧约束「禁止读取本仓账本/PRD」是否已删/改写，D-01/X-01 与
   现行「读当前根、M6 已收口走冻结分支」是否自洽。
6. **F-06**：`ownership`/`scope_drift`/`prd_revision`/`sources` 的 layer 是否与
   ARCH rev19 模块表逐条一致（应为 service/service/service/cli），`layers` 是否有
   `service` 且依赖方向合法。

## 迁移只动该动的

- 任务、步骤、traces、AC、scope 的值是否被无故改写/删除；有没有顺手改别的图、
  PRD、ARCH、账本、其他评审记录。
- `@7` 的 376 条是否都清零（用 `py -m codist.drawing check --stage list` 的**只读**
  结果核对；如果在真仓库因并发改图出现外部 finding，请区分「本图可修」与
  「外部状态导致」）。
- 交付物 66 个是否都有 `infrastructure`；新增的 19 个是否只是把被引用但未被覆盖的
  既有测试/夹具如实登记（不是改命令、不是删 case）。
- EP-09/EP-11 是引用入口：EP-10 被删除、EP-09/EP-11 各有一条到
  `ledger_core#envelope_report` 的出边；这条口径是否说得通，或有没有更诚实的做法。
- `confirmation` 四键与 `drawing_hash` 是否自洽；`at` 是否晚于 dry-run 文件 mtime。

## 输出

先给一行：

```
VERDICT: pass | pass-with-notes | changes-requested; P0=n P1=n P2=n P3=n
```

然后按 P0–P3 列出 finding：每条写 `文件:行号`、问题、可执行的修法；没有就写
`P0/P1/P2/P3: none`。notes 只能是非阻断说明。不要改文件，不要跑测试。
