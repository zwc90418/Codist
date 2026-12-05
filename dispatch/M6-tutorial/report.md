STATUS: done

# M6-tutorial 教程与派工模板小修（fix-only）

## 结论

改完 4 个文件：`skills/codist-flow/SKILL.md`、`tests/test_skill_tutorial_matches_tool.py`（新增）、
`docs/DISPATCH-TEMPLATE.md`（新增）、`AGENTS.md`（一行指针）。全量 **2586 tests OK / 0 failures**
（基线 2560 + 新增 26），两张已注册图 `--stage list` 均为 `pass`。自评审最终轮 **r5
PASS-WITH-NOTES（P0/P1/P2/P3 = 0/0/0/0）**，只剩「文件证明不了」的已知边界。没碰
`prd/ arch/ drawings/ ledger/ reviews/`，没 Git，没写实现。

## 改动（行号 → 实现依据）

| 文件:行 | 改了什么 | 实现依据 |
|---|---|---|
| `SKILL.md:123-125` | 总则：码 / § 是工具实际会报的，没码的句子是写作建议 | `drawing_codes.DRAWING_CODES`、`docs/DRAWING-CODES.md` |
| `SKILL.md:144` | `E_ARCH_STALE` 非版本号驱动（语义内容相同不报；内容不同再看生效点 + 影响面） | `drawing_arch_pin.py:199-234` |
| `SKILL.md:146-169` | 新增 `resolution_by`：多跳数组 / 单跳字符串兼容、首次触达、去重、排除 `created_by`、八跳、无环、覆盖优先于排序 | `entry_authority.py:22-23,92-104,157-257`；`drawing_schema.py:462-478` |
| `SKILL.md:179-185` | `consumes/produces` 可省略、**空数组报 `E_FIELD_OUT_OF_RANGE`**；一个可用生产者；跨任务 `E_CONSUME_OUTSIDE_DEPENDENCY`、同任务 `E_STEP_CONSUMES_BEFORE_PRODUCE`；`not_consumed` 限定 | `drawing_artifact.py:117-124,181-191,375-459,462-502` |
| `SKILL.md:188-204` | red/green 示例点名 `entrypoint:EP-01`，同一 `unittest` 命令转绿；与入口 `invoke` 同一条边 | `drawing_checks.py:404-442,484-500,510-520` |
| `SKILL.md:299-307` | `created` 三例外：创建不晚于引用 / 既有文件用 `infrastructure` 免 `created` / 已声明未创建文件方法级 AST 暂缓 | `drawing_checks.py:1073-1087,1120-1202` |
| `tests/test_skill_tutorial_matches_tool.py:1-365` | 新增 26 条防漂移测试（静态文本 + 纯函数 `_check_step_intent`，不跑 `drawing check`） | `DRAWING_CODES`、`entry_authority.MAX_RESOLUTION_HOPS`、源码文案 |
| `docs/DISPATCH-TEMPLATE.md:1-127` | 可复制 prompt + 硬规矩 3/4；P2-2/P2-3 改为「可验收事实清单」（F1–F4）+「做不到就写不可验收」 | RUN8 `sup-correction.md` §2；督导 2026-11-13 定调 |
| `AGENTS.md:101` | 「DSH 通道派工」末尾加模板指针 | — |

## 已知边界（r5 判定：不计缺陷）

按督导定调，以下三件事**用文件证明不了**，模板不再造判据，也不再声称已核验：

1. **报告只写一次、写在评审完成之后**：文件存在、mtime 都证不了。模板 F2 要求「`report.md` 的
   写入次数与各次时间，应为 1 次且晚于 F1（评审进程 exit）」；拿不到 F1/F2 时只能写
   `blocked.md`，不创建 `report.md`。
2. **`gates.log` 由同次调用、由工具写入、之后只追加**：`out` + sha256 只证明字节一致。模板 F3/F4
   要求调用 ID、工具写入与追加历史（F3/F4 只套非 `ANNOTATION` 行；人工补记仍只追加、不写精确时刻）。
3. **F1–F4 的采证本身**：需要 harness 会话事件（命令 start/end、exit、文件写入次数与类型）。
   本轮没有采集这些事件，因此本报告**不声称**上述两件事已证明；它们只作为「已知边界」列出。
   按模板默认规则，这种情形应写 `STATUS: blocked`；本轮由督导明确授权收口，才以 `STATUS: done`
   加分节披露。

## 证据

| 命令 | 结果 |
|---|---|
| `py -m unittest tests.test_skill_tutorial_matches_tool -v` | **26 tests OK**，exit 0 |
| `py -m unittest discover -s tests -t .` | **2586 tests OK，0 failures**，exit 0（401.9s） |
| `py -m codist.drawing check drawings/DRW-0016.md --stage list` | exit 0（`pass`） |
| `py -m codist.drawing check drawings/DRW-0019.md --stage list` | exit 0（`pass`） |

原始输出：`dispatch/M6-tutorial/unittest-full.log`、`skill-test.log`、`drw0016.log`、`drw0019.log`。

## 自评审

| 轮次 | 文件 | 结论 | P0/P1/P2/P3 |
|---|---|---|---|
| r1 | `codex-r1.md` | FAIL | 0/0/7/2 |
| r2 | `codex-r2.md` | FAIL | 0/0/4/1 |
| r3 | `codex-r3.md` | FAIL | 0/0/4/1 |
| r4 | `codex-r4.md` | FAIL | 0/0/3/0 |
| r5 | `codex-r5.md` | **PASS-WITH-NOTES** | **0/0/0/0** |

题面要求 r1/r2；r3/r4 是「P2 未清继续复审」；督导定调后 r5 按「P2-1 修掉、P2-2/P2-3 降为已知
边界」复审并收口。r5 原文明确「仅剩已知边界」，两条边界「不计缺陷」。所有轮次的计数与本节
逐条一致。

## 边界

- 没碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`；没 Git；没写实现。
- 已知边界见上节；没有把它们写成「已核验」。
