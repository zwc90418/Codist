STATUS: done

# M6-tutorial 教程与派工模板小修（fix-only）

## 结论

改完 4 个文件：`skills/codist-flow/SKILL.md`、`tests/test_skill_tutorial_matches_tool.py`（新增）、
`docs/DISPATCH-TEMPLATE.md`（新增）、`AGENTS.md`（一行指针）。全量 **2586 tests OK / 0 failures**
（基线 2560 + 新增 26），两张已注册图 `--stage list` 仍 exit 0。自评审最终轮 **r6 PASS
（P0/P1/P2/P3 = 0/0/0/0）**。没碰 `prd/ arch/ drawings/ ledger/ reviews/`，没 Git，没写实现。

## 改动（行号 → 实现依据）

| 文件:行 | 改了什么 | 实现依据 |
|---|---|---|
| `SKILL.md:123-125` | 总则：码 / § 是工具实际会报的，没码的句子是写作建议 | `drawing_codes.py` 的 `DRAWING_CODES`、`docs/DRAWING-CODES.md` |
| `SKILL.md:144` | `E_ARCH_STALE` 改为非版本号驱动（语义内容相同不报；内容不同再看生效点 + 影响面） | `drawing_arch_pin.py:199-234` |
| `SKILL.md:146-169` | 新增 `resolution_by` 节：多跳数组 / 单跳字符串兼容、首次触达顺序、去重、排除 `created_by`、八跳、无环、覆盖优先于排序 | `entry_authority.py:22-23,92-104,157-257`；`drawing_schema.py:462-478` |
| `SKILL.md:179-185` | `consumes/produces` 可省略、**空数组报 `E_FIELD_OUT_OF_RANGE`**；每消费只需一个可用生产者；跨任务 `E_CONSUME_OUTSIDE_DEPENDENCY`、同任务 `E_STEP_CONSUMES_BEFORE_PRODUCE`；`not_consumed` 只豁免无人消费 | `drawing_artifact.py:117-124,181-191,375-459,462-502` |
| `SKILL.md:188-204` | red/green 示例点名 `entrypoint:EP-01`，同一 `unittest` 命令转绿；说明与入口 `invoke` 同一条边 | `drawing_checks.py:404-442,484-500,510-520` |
| `SKILL.md:299-307` | `created` 三条例外：创建不得晚于引用 / 既有文件用 `infrastructure` 且不需 `created` / 已声明未创建文件方法级 AST 暂缓 | `drawing_checks.py:1073-1087,1120-1202` |
| `tests/test_skill_tutorial_matches_tool.py:1-365` | 新增 26 条防漂移测试（静态文本 + 纯函数 `_check_step_intent`，不跑 `drawing check`） | `DRAWING_CODES`、`entry_authority.MAX_RESOLUTION_HOPS`、两处源码文案 |
| `docs/DISPATCH-TEMPLATE.md:1-179` | 可复制 prompt + 两条硬规矩：报告只在评审落盘后写（`blocked.md` / 报告只写一次 / DSH 会话写入事件）、`gates.log` 只许命令追加（`out`+sha256、命令事件绑定、`ANNOTATION` 不写精确时刻） | RUN8 `sup-correction.md` §2、`codex-r4.md` P2 |
| `AGENTS.md:101` | 「DSH 通道派工」末尾加模板指针 | — |

## 证据

| 命令 | 结果 |
|---|---|
| `py -m unittest tests.test_skill_tutorial_matches_tool -v` | **26 tests OK**，exit 0 |
| `py -m unittest discover -s tests -t .` | **2586 tests OK，0 failures**，exit 0（370.9s） |
| `py -m codist.drawing check drawings/DRW-0016.md --stage list` | exit 0 |
| `py -m codist.drawing check drawings/DRW-0019.md --stage list` | exit 0 |

原始输出留在 `dispatch/M6-tutorial/unittest-full.log`、`skill-test.log`、`drw0016.log`、`drw0019.log`。

## 自评审（全部落盘在 `dispatch/M6-tutorial/`）

| 轮次 | 结论 | P0/P1/P2/P3 | 说明 |
|---|---|---|---|
| r1 | FAIL | 0/0/7/2 | 教程 4 处语义、测试拦截深度、模板可判定性 |
| r2 | FAIL | 0/0/4/1 | 按 r1 修后余单跳字符串、§ 逐处、模板历史证据 |
| r3 | FAIL | 0/0/4/1 | 余 § 精确比较、报告写入历史、日志来源、豁免方向 |
| r4 | FAIL | 0/0/3/0 | 余 §8.16.1/§9.16 绕过、写入次数与 exit、日志事件绑定 |
| r5 | FAIL | 0/0/1/1 | 余 `§x8.16` / `§8.16..`、`ANNOTATION` 例外 |
| r6 | **PASS** | **0/0/0/0** | 上述全部关闭；并注明模板判据明确 ≠ harness 已有完整采证能力 |

题面要求两轮（r1/r2）；r2–r5 每轮都发现新的 P2（主要在模板可判定性与测试的正则边界），
按「P0/P1/P2 修完再复审」继续到 r6 才清零。所有轮次的原始结论都在对应 `codex-rN.md`，
计数与报告逐条一致。

## 边界

- 没碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`；没 Git；没写实现。
- 遗留（r6 已记录、非阻断）：模板要求的 DSH 会话采证依赖 harness 事件完整；事件不全时模板判
  「不可验收」，而不是假装通过。
