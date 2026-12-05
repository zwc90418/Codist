# DRW-0055 / T01 / revision 1 — r4 回执

STATUS: blocked

**结论：P1-1 的行为缺口已修，指定套件全部通过；行数门禁未过。** 当前 `HEAD` 的 `review.py` 已有 2090 行，并非合同所写的 2008 行；本轮只加 6 行，实测 2096 行。`propose(repair)`：按当前基线修订合同上限并授权 6 行棘轮增长，或另行授权拆分；本轮不删改无关逻辑，不记验收完成。

## 改动

- `src/codist/review.py:833`：正式运行的非 code 路径在 `probe` 成功后、调用 `reuse` 前，仅对旧布局执行 `config_findings` 严格校验。读错或 finding 沿既有拒绝协议返回，保留原码和 `/channel/reuse` 路径。不新增全局状态。
- `tests/test_m8_review_formal_guard.py:29`：复用既有夹具和假通道，所有配置变体与报告均在临时项目。

## 三组实测与反向判据

| 对照 | 实测 | 反向实测（只替换内存中的函数） |
|---|---|---|
| 同一份旧配置删 `/channels/0/timeout_s` | 直调 probe 选中 `fake-1`；正式 probe 也调用成功一次，随后 exit 2，stderr 与 JSON 均为 `E_FIELD_MISSING` / `/channel/reuse`，消息点名缺字段。未读复用声明、未调用 reuse、未构建或发布报告。 | 移除六行守门后正式 run 恢复 exit 0，断言 `0 != 2`；补口前直接运行也复现。 |
| 合法旧配置 / 分组 `review.prd` | 均 exit 0，各发布一份报告；实际组分别为 `fake-1` / `agents-prd`。 | 取消旧布局判定后分组配置被当作旧布局读，exit 2，用例变红。 |
| 直调非 code reuse | `_read_json.assert_not_called()`；成功且 payload 仅为 `{"type":"prd"}`。 | 在直调 reuse 内注入一次配置读取，零读盘断言变红。 |

## 行数与套件

- `review.py`：HEAD 2090（LF 计数与 `splitlines()` 一致），工作树 2096（`splitlines()` 与 `ReadAllLines` 一致）；`git diff --numstat` 为 +6/-0，绝对上限 2014 未过。`arch check` 确认新增该项 `E_ARCH_RATCHET_GROWTH`（2090→2096），未改棘轮。
- 新测试 86/120 行；`review_channel.py` 仍为 1402 行，`ast.walk` 与递归 `ast.iter_child_nodes` 独立计数均为 1940 条 AST 语句。
- `python -X utf8 -m unittest tests.test_m8_review_formal_guard`：3 项通过，exit 0。
- `python -X utf8 -m unittest tests.test_worker_contract`：182 项，181 通过、1 skip，exit 0；既有测试未改。
- `python -X utf8 -m unittest tests.test_review_channel tests.test_agents_config tests.test_review_run_path`：54 项通过，exit 0。
- `py -X utf8 -m codist.drawing check drawings/DRW-0055.md --root . --stage list`：启动器未登记解释器，exit 112；改用已安装的 Python 3.12.9 运行同一模块及参数，输出 `pass`，exit 0。测试与门禁使用 `PYTHONPATH=src`。

## 未动项

仅写 `review.py`、新测试和本回执。四份既有测试、`review_channel.py`、`agents_config.py`、目标图纸和项目 agents 配置在套件执行前后 SHA-256 一致；未写 PRD、图纸、账本、评审目录或其他派工文件。未手造项目 `reviewers.json`，未暂存或提交，未记独立评审通过。
