# T01 第 3 轮评审：fail（2 p0 / 1 p2）——最后一轮，按条改

评审：`reviews/DRW-0017.rev1.review.r3.json`。RV-03/08/11/12/13 已 fixed，只剩两条 p0。

## RV-05（p0）red 退出码与 green 可观察性

1. **red 的 `run.expect_exit` 必须非 0**：现在 `expect_exit=0` 只报 `E_RED_EXPECT_ZERO`，
   契约里的码是 `E_STEP_INTENT`。改成在该步同时/统一报 `E_STEP_INTENT`
   （path 指到 `/tasks/<i>/steps/<j>/run/expect_exit`），`E_RED_EXPECT_ZERO` 若保留只能是附加码，
   不能代替。
2. **green 的 `expect` 反引号内容必须是可观察 token**：现在 `` `ok` `` 这种单词也通过。
   规则：反引号内必须至少命中一个——路径分隔符 `/`、扩展名（`.py/.md/.json/.toml`）、
   `tests.`/`src.`/`codist.` 前缀、`exit`/`assert`/`==`/`{python}`/`>`/`=`/数字，否则拒。
3. 以上两条在**真实** `drawing.check_file(stage='full')` 下各有一条反例，直接调
   `check_steps(version=7)` 与真实入口必须同结论。

## RV-06（p0）`kind=test` 的 ref 只认 tests/ 归宿

- `kind=test` 的 ref 必须是以下之一：
  - 存在的 `tests/` 文件；
  - 本图 `created` 覆盖的 `tests/` 路径；
  - 能解析到上述文件的 dotted 目标（`tests.test_x[.Class[.method]]`）。
- `src/` 路径、或 created 只覆盖了另一个测试文件而 ref 指向 `src/` → `E_DELIVERABLE_INDEX`。
- 保留上轮已通过的两条：created 覆盖尚不存在 tests/ 文件 → 通过；文件存在但方法不存在 → 拒。
- 加一条测试：`ref=src/codist/demo.py` + created 只有 `tests/test_demo.py` → 必须拒。

## RV-14（p2，督导处置，不用改代码）

`docs/PORTABILITY-EXEMPTIONS.json` 的 `reviews/…review.r2.json` 条目由督导裁决保留：
评审记录会引用探针里的反斜杠串，扫描器把它误判成 UNC；条目已有 owner 理由与 due。
你只需要在 receipt 里如实记一句“RV-14 由督导处置，worker 不改该文件”。

## 交付

- 重跑四条命令；全量 0 失败；receipt 追加“第 3 轮评审处置表”。
- 修完停住等第 4 轮评审；不要 commit。若第 4 轮仍有 p0，我会把范围收窄到该条再让你修。
