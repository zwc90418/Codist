T06 已实现并完成验证，待督导评审。Python 3.12.9，`PYTHONPATH=src`；基线 392 条通过。

| 步骤 | 命令 | 退出／结果 |
|---|---|---|
| C-01 | `python -m unittest tests.test_cli_exit` | 1；drawing=3，confirm=1 且有 traceback，符合预期红灯 |
| C-02 | `python -m codist.drawing check drawings/DRW-0001.md` | 0 |
| C-03 | `python -m unittest tests.test_cli_exit` | 0；5 条通过 |
| C-04 | `python -m unittest discover -s tests -t .` | 0；397 条通过 |
| 收尾 | `python -m codist.milestones check docs/MILESTONES.draft.md` | 0；只读 |

交付与改动清单：

- **D-01**：[drawing.py](../../../../src/codist/drawing.py)、[milestones.py](../../../../src/codist/milestones.py) 增加账本拒绝出口，输出 `{code}: {detail}` 并退出 2。confirm 按读取账本→追加事件→写产物执行；check 不读账本。
- **D-02**：新增 [test_cli_exit.py](../../../../tests/test_cli_exit.py)，覆盖四条命令的干净／半账本出口、产物保护及 check 只读。最终同份测试已验证红→绿，文件哈希一致。
- **X-01**：半账本上四条命令均退出 2，首行为 `E_SEGMENT_TAMPERED:`，stderr 无 traceback；confirm 保留已有产物字节，也不创建缺失产物。

真实账本数据、图纸、PRD、docs 内容哈希均未变化；临时副本已清理，空闲 `ledger/.lock` 已通过独占打开安全清除，无遗留临时文件或锁。未运行 Git、联网或安装依赖。

风险：确认事件追加后若发生磁盘写入故障，事件可能已落账而产物未完成。

T06 回执结束。