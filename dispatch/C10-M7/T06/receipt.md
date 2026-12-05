# DRW-0020/T06 集成收据

C-01 至 C-09 均退出 0。使用 Python 3.12.9，工作目录为仓库根目录，`PYTHONPATH=src`。每条日志记录实际命令、退出码和输出。

## 入口复跑顺序

| 顺序 | 入口 | `tests.test_worker_contract` 的测试类 | 退出码 | 用例数 | 日志 |
|---|---|---|---:|---:|---|
| C-01 | EP-01 | `Types` | 0 | 8 | [C-01](run/C-01.out) |
| C-02 | EP-02 | `PromptDocs` | 0 | 7 | [C-02](run/C-02.out) |
| C-03 | EP-03 | `Stage` | 0 | 10 | [C-03](run/C-03.out) |
| C-04 | EP-04 | `Budget` | 0 | 7 | [C-04](run/C-04.out) |
| C-05 | EP-05 | `Receipt` | 0 | 11 | [C-05](run/C-05.out) |
| C-06 | EP-06 | `Authority` | 0 | 9 | [C-06](run/C-06.out) |
| C-07 | EP-07 | `SelfReview` | 0 | 5 | [C-07](run/C-07.out) |

`Budget` 的本轮复跑覆盖 AC-171/c1–c5，AC-171 仍归 T03。

## 同轮复跑与文档核对

- C-08 在一条命令中显式列出 `Types`、`PromptDocs`、`Stage`、`Budget`、`Events`、`Receipt`、`Authority`、`SelfReview`。71 项通过，退出 0。[C-08 日志](run/C-08.out)
- C-09 单跑 `tests.test_worker_contract.Docs`，两项通过，退出 0。核对七节标题及逐节 `{python}` 命令，并检查跨图清单五行的原属主、任务、交付物与命令。追加 `Docs` 前的测试文件内容经字节校验保持原样。[C-09 日志](run/C-09.out)
- 教学内容已逐节对照既有实现、AC 用例及 T01–T05 收据自查。独立只读评审启动时因 Windows 权限错误 5 无法初始化 app-server，未产出评审结论。[评审启动日志](run/content-review-console.out)

## §5.2 跨图核对

| # | 交付点 | 原属主 | 施工任务 | 本轮验收 |
|---|---|---|---|---|
| 1 | `ledger_shapes.py` 的 `dispatch.requested` 五个可选字段 | DRW-0016/T03 | T01 | `Types`，0 |
| 2 | `ledger_core.py`、`ledger_shapes.py` 的新事件、形状与写权 | DRW-0016/T03 | T03 | `Events`，0 |
| 3 | `dispatch.py` 的 `parse_spec` 三轴与发起角色 | DRW-0016/T12 | T02 | `Stage`，0 |
| 4 | `dispatch.py` 的 `once` 生命周期与单轮超时 | DRW-0016/T12 | T03 | `Events`，0 |
| 5 | `doctor.py` 的 worker 类型漂移接线 | DRW-0019/T03 | T01 | `Types`，0 |

`Events` 在 C-08 后另按 §5.2 的原命令单跑，14 项通过，退出 0。[Events 单跑日志](run/5.2-Events.out)

五项的完整命令、退出码、日志及前后 SHA-256 见跨图清单。第 3、4 行沿用 T02 收据记录的交接摘要，T02 r3 没有单列末态摘要。第 5 行另记 T06 工作区的摘要及 docstring 差异。[跨图清单](../../DRW-0020/T06/cross-drawing.md)

## 督导豁免（2026-11-20）

astra 复审的两条未决项（P1 第 3/4 行历史摘要不可重建、P2 C-08 缺运行时测试文件摘要）按 operator 2026-11-20 16:57 指令豁免。替代证据、影响与回退条件见 [C10-M7 豁免](../WAIVER.md)。C-08 补记当前 `tests/test_worker_contract.py` 摘要 `7A322E22527D431D12FE900EFA85CD3C69B7AB26FBE06F05BE51B46A3B2A0C43`，并注明「运行时摘要缺失，督导豁免」；跨图清单第 3/4 行同步加注。

STATUS: done (waived P1/P2 by supervisor 2026-11-20)
