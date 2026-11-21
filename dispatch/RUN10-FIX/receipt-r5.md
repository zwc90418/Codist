# RUN10-FIX r5 收据

两条指定的 `py` 探针均退出 112（`No installed Python found!`）。以下从仓库根用本机现有的 Python 3.12.9（`$python`）执行，环境为 `PYTHONPATH=src`、`PYTHONUTF8=1`、`PYTHONDONTWRITEBYTECODE=1`。

| 命令 | 退出码 | 证据（相对此目录） |
| --- | --- | --- |
| `& $python -m codist.next --json` | 0 | `run/15-next-json-r5.out` |
| `& $python -c "from codist import next as n; import json; print(json.dumps(n.collect_facts('.'), ensure_ascii=False))"` | 0 | `run/16-next-facts-r5.out` |
| `& $python -m codist.next --preflight --json` | 0 | `run/17-next-preflight-r5.out` |
| `& $python -m unittest tests.test_next_stage -v` | 0 | `run/13-next-stage-r5.out` |
| `& $python -m unittest tests.test_worker_contract.Teaching -v` | 0 | `run/14-teaching-r5.out` |

- 真实根为 `milestone=M8`、`drawing=null`；默认 CLI 与预检都给出 `stage=drawing` 和“写 M8 的第一张图纸”。测试还确认无可派工任务。
- 精确的单条 `blocked_by` 来自默认 CLI。增强预检列出 ARCH pin、图纸与干跑记录三条缺口，不能把它当作默认 CLI 的单条阻塞；未改生产行为。
- 阶段测试 13 项通过；Teaching 运行 8 项，结果为 `OK (skipped=1)`，跳过的是符号链接不可用的子测试。
