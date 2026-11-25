P0: 0 | P1: 3 | P2: 2 | P3: 1

**R1 不放行。** 直接调用 `check_relations` 时，常规精度下的同偏移、跨时区和多条 `at:` 比较正确；但真实首次注册链仍有路径不执行正确的时间上界判断。

| 级别 | 位置 | Finding 与合同依据 |
|---|---|---|
| P1 | `src/codist/drawing_relations.py:365` | **注册入口丢失显式 `now`。** `validate_machine` 已收到 `now`，但 `src/codist/drawing.py:199` 调用附加检查时没有传递，最终在 `src/codist/drawing.py:119` 只传三参。若显式 `now` 是 11 月 5 日、干跑是 11 月 6 日、签字是 11 月 10 日，真实入口按 10 日比较，不报 `E_DRY_RUN_OPEN`。新测试直接调用 checker，发现不了这一缺口。违反 T03 X-01 / `done_when.fail` 第 1 条；接线修复涉及冻结边界，不能由 T03 擅改。 |
| P1 | `src/codist/drawing_relations.py:336` | **已签字但 `confirmation.at` 非法时，时序门静默跳过。** 例如无时区字符串使 `_registration_at` 返回 `None`；`src/codist/drawing_schema.py:260` 只检查它是字符串，签名检查也不验证时区。因此其余条件满足时，未来干跑没有阻断项。这不同于旧测试刻意删除整个 `confirmation` 的未签草稿，两种情况可以分别处理。依据：`AC-197/c2`、T03 X-01。 |
| P1 | `src/codist/drawing_relations.py:374` | **从非规范路径首次注册可跳过整个干跑门。** `check_file` 从调用方指定的文件读取待注册内容；若根目录没有内容匹配的 `drawings/<id>.md`，这里直接返回，而正式入口仍可走到 `src/codist/drawing.py:408` 提交。这样即使干跑晚于有效签字时刻，也不会报 `E_DRY_RUN_OPEN`。这是既有的夹具豁免被正式注册路径复用，并非本次放宽；但它使 T03 X-01 / `AC-197/c2` 的“首次注册即阻断”不成立。 |
| P2 | `src/codist/drawing_relations.py:44` | **微秒以下的迟到会被判成相等。** `fromisoformat` 只保留六位小数；同一秒内，上界 `.0000000Z` 与干跑 `.0000001Z` 解析为相同的 `datetime`，严格大于判断失效。合同未规定微秒精度上限。依据：T03 X-01 / `done_when.fail` 第 1 条。 |
| P2 | `src/codist/drawing_relations.py:368` | **非法 ISO 的显式 `now` 并非一律报错。** `_parse_at` 把 `fromisoformat` 能解析等同于合法 ISO；例如 `2026-11-05X00:00:00Z` 的 `X` 也会被接受为日期时间分隔符。空串、普通坏串、无时区和非字符串会报错，但这个非法输入会成为有效上界。依据：T03 X-01、`declarations.time`。 |
| P3 | `tests/test_dry_run_timestamp_gate.py:69` | **断言保留了错误码，却丢掉了阻断级别。** 晚于用例只查 `E_DRY_RUN_OPEN` 是否存在，即使它变成 warning 仍会绿；早于／等于用例在 `tests/test_dry_run_timestamp_gate.py:105` 只排除该码，即使误报 `E_DRY_RUN_MISSING` 也会绿。应分别断言目标 finding 为 `block`、合法样本没有干跑阻断项。依据：T03 X-01 / X-03。 |

**其余核对结果**
- 未见哈希匹配、缺失记录、未处置缺口或已注册版本 DEC-08 的原分支被放宽。三参调用仍兼容；W-08 测试调用真实 `dry_run.run`，分别核对 `E_CAPABILITY`、`E_DRY_RUN_LATE` 和拒绝后未新建记录。
- 按物理行计数，`src/codist/drawing_relations.py` **380 行**，`tests/test_dry_run_timestamp_gate.py` **190 行**，均未超硬上限，未见折叠 AST。`tests/change_support.py:118` 的差异只用于生成夹具时间戳；`dry_run.py`、`drawing.py` 和原回归测试相对 HEAD 无差异。共享工作区另有改动，不能仅凭 `git status` 归因于 T03。
- 已确认 `tests/test_artifact_closure.py:514` 及 `amend-cycle`、`scope-change` 两份写集外干跑夹具的时间晚于对应签字时间；未修改，也未重复计入 findings。
- 本轮只读，未运行任何测试。`dispatch/DRW-0027/T03/run/01-red.out:1` 可核实 C-01 是预期的 `AssertionError`；该目录未见 C-02～C-04 绿灯收据，不能据此宣称已通过。