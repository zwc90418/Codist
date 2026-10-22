T02 已实现并验证，基线 **293 条通过**，最终 **323 条通过**（新增专项 30 条）。环境为 Python 3.12.9、`PYTHONPATH=src`，全部命令在仓库根执行。

| 步骤 | 实际退出 | 结果 |
|---|---:|---|
| C-01 专项先红 | 1 | 30 条中 25 条失败，均为 `ledger_store.recover 尚未实现`；其余 5 条通过 |
| C-02 replay recover | 0 | 事件数 **3→3**，HEAD 与事件段内容不变 |
| C-03 专项转绿 | 0 | 30 条通过 |
| C-04 全量回归 | 0 | 323 条通过 |

C-04 首次因新增测试静态导入 CLI 违反分层规则而退出 1；改用现有动态加载方式后通过，最终再次验证通过。

交付物与改动清单：

- [ledger.py](../../../../src/codist/ledger.py)：新增 recover 子命令及调用。
- [ledger_store.py](../../../../src/codist/ledger_store.py)：新增 recover 权威入口，保持 400 行。
- [_ledger_recover.py](../../../../src/codist/_ledger_recover.py)：恢复私有 helper，先验证完整链，再补 current、追加恢复事件及重建 HEAD。
- [test_ledger_recover.py](../../../../tests/test_ledger_recover.py)：30 条离线测试，覆盖 D-01、消费 D-02，并为 D-03 添加只读拒绝断言。

**X-01 通过**：缓存缺失、HEAD 落后、缺 current 均正确恢复；缺首尾段、空洞、重名及篡改均拒绝；hash 不一致首次追加一条，重复恢复追加零条。包含恢复事件落盘后 HEAD 更新失败的重试验证。

**X-02 通过**：validator 成功，worker/system 抛 `CapabilityError`、码为 `E_CAPABILITY`。  
**X-03 通过**：全量 323 条，零失败。

收尾命令均以 `python -m codist.ledger` 开头：

| 参数 | 实际退出 | 结果 |
|---|---:|---|
| `recover --root tests/fixtures/replay` | 0 | 3→3 条 |
| `recover --root tests/fixtures/no-ledger` | 2 | 首行 `E_LEDGER_MISSING`，未创建账本 |
| `verify --full --root tests/fixtures/replay` | 0 | 通过 |
| `verify --full --root tests/fixtures/tampered` | 2 | 首行 `E_SEGMENT_TAMPERED`，点名归档段及 seq=2 |
| 无参数 / `verify --bogus` | 3 / 3 | 首行均为 `E_USAGE` |

夹具锁文件已清理。内容哈希核对确认图纸、PRD、docs、真实账本及夹具未改变；T01 原有方法与能力表未修改。未运行 Git、联网或安装依赖。

未解风险：无已知未解决项；评审结论由后续 tick 给出。

T02 回执结束。