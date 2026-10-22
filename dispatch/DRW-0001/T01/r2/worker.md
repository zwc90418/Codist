T01 六步验证均达到预期，最终 **246 条测试通过**。完整收据：[T01.md](/F:/codist-dryrun2/T01/docs/receipts/T01.md)、[机器收据](/F:/codist-dryrun2/T01/docs/receipts/T01.json)。

下表命令均使用指定解释器，运行前已设置两个环境变量。

| 步骤 | steps.run.cmd | 真实退出码 | 断言结果 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_rotate` | 1 | 达到：9 条因缺少 rotate 失败，无导入错误 |
| C-02 | `{python} -m codist.ledger rotate --force` | 0 | 达到：归档 0→1，current 清空，HEAD 换段 |
| C-03 | `{python} -m unittest tests.test_rotate` | 三次均 0 | 达到：原红测试转绿，最终 11 条通过 |
| C-04 | `{python} -m unittest tests.test_watermark` | 两次均 0 | 达到：字节、条数水位及归档不增长均通过 |
| C-05 | `{python} -m codist.ledger verify --full` | 两次均 0 | 达到：完整校验 4 条事件 |
| C-06 | `{python} -m unittest discover -s tests -t .` | 两次均 0 | 达到：242→246 条通过，原有 225 条保留 |

X-04 也已实测：8,389,003 字节的事件完整写入；切段后归档字节不变，新段末条 seq/hash 与 HEAD 一致。C-03 首次虽退出 0，但出现测试子进程解码异常，修正 UTF-8 后已干净重跑。

新增或修改文件，一行一个：

- `src/codist/ledger_core.py`
- `src/codist/ledger_store.py`
- `src/codist/ledger.py`
- `tests/test_rotate.py`
- `tests/test_watermark.py`
- `tests/test_ledger_core.py`
- `tests/fixtures/tampered/ledger/HEAD.json`
- `tests/fixtures/tampered/ledger/current.jsonl`
- `tests/fixtures/tampered/ledger/archive/segment-000001.jsonl`
- `ledger/HEAD.json`
- `ledger/current.jsonl`
- `ledger/archive/segment-000001.jsonl`
- `docs/receipts/T01.md`
- `docs/receipts/T01.json`

缺口清单共一项：

**[图纸要调] propose(kind=repair)**  
理由：存量进度读取器只读 current，切段后遗漏归档中的注册事实；建议新增消费者迁移任务及切段前后进度一致性测试。  
证据：[plan_model.py:45](/F:/codist-dryrun2/T01/src/codist/plan_model.py:45)。同一工作区实测 `Ledger.events=4`，`plan_model.load_events=0`。本轮未越界修改它。

未放宽校验或跳过规定命令。实现先后说明：高水位追加接线随步骤 2 一并落盘，步骤 4 补精确边界验证；规定命令首轮按顺序执行。AC-07 的恢复功能按图纸归 T02，本轮未实现或宣称验收。未修改图纸、PRD，未执行任何 Git 命令或提交。