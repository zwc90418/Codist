# DRW-0054 出图第四轮：spool 迁出后，既有消费者还读得到答案（rev1 仍未注册）

第二轮评审（`dispatch/DRW-0054/astra-r3.md`）：**三处原 P1 已改对、删 W-08 成立、原 P2 已修**，剩**一项 P1** 与一项 P3。

## P1（唯一阻塞）：迁出并清理 spool，会把合法通道输出一起丢掉

你在 T02 里让仓内 `channel-<轮次标识>/` 只留 `stdout.log`/`stderr.log`，spool 在仓外且**返回时清理**。但：

- `src/codist/channel_adapter.py:439` 仍从 `stdout.log` **同级目录**读 `custom-cli` 的 `output.json`；
- `src/codist/review_channel.py:708` 在适配器返回**之后**才消费这个结果。

所以可能出现：你的日志断言与清理断言全绿，而**答案已经随 spool 被删掉**，消费者拿不到。

**改法（照评审给的，别自己发明）**：

1. 清理前**有界读取**输出（不是无限读整个文件），通过**适配器结果对象**交给消费者，不依赖"文件还在原地"；
2. 给 W-05 增加一组断言：答案**只**写 `{output_file}`、`stdout` 里不含答案、spool 目录已删、**真实消费者仍拿到原答案**；
3. 把 `tests/test_channel_adapter.py` 纳入 T02 的**精确写集**（`:157` 与 `:350` 两处旧路径断言要跟着迁）；`tests/test_m10_preflight.py` 继续只读。

注意"有界"是有意的：不要让适配器等一个永不结束的写者，也不要为了读全量把内存撑爆。图上要写清上限怎么定（字节数或行数）、超限怎么处理（拒绝并报码，还是截断并留痕——选一种并写明理由）。

## P3：回执还指向旧候选

`dispatch/DRW-0054/report.md` 里仍写有 W-08、仍记旧哈希 `e325587f…`。**保留旧记录**，在文末追加一段更正，绑定 `9a775775…`（本轮改后会是新哈希），写明现在只有七条边、扫描证据在 T02/C-06。不要把旧结构门的结果算到新哈希上。

## 不许改的

- 范围仍是 T01（REQ-190/AC-216）+ T02（REQ-192/AC-218）；8 个 case 名逐字保留；
- 不恢复 W-08（评审已确认 `BLOCK_WORKER_DENYLIST` 不在 wiring 拒绝码并集里，扫描由 C-06 承载是成立的）；
- 不新增 ARCH 模块、不碰 `supervisor_queue`/`supervisor_budget`/`ledger_*`；
- 两份 pin 不变：`prd` rev51 + `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7`，`architecture` ARCH rev56 + `ccdb6250351d35d692faeffae1de8762749ff3ce075d127e412966cf25eaaac2`；
- 行数额度不变：`supervisor_wake` 398/400、`supervisor_preview` 399/400（各 +2 行内）、`worker` 457/657、`channel_adapter` 450/650、`supervisor_judge` 506/706；新纳入的 `tests/test_channel_adapter.py` 不受 400 行约束。

## 交付

原地改 `dispatch/DRW-0054/draft/DRAW-0054.md` 与 `dispatch/DRW-0054/draft/DRW-0054.rev1.json`，跑：

```
py -X utf8 -m codist.drawing check --stage list dispatch/DRW-0054/draft/DRAW-0054.md
py -X utf8 -m codist.drawing check --stage list --json dispatch/DRW-0054/draft/DRAW-0054.md
```

（占位由我按新哈希重写，你**不要**去改 `reviews/`；如果 `E_PLACEHOLDER_SHAPE` 出现，那是我的活，在回执里说明即可。）

回执：更新 `dispatch/DRW-0054/report.md`，首行 `STATUS: done`，含 ①P1 怎么改（有界读取的上限与超限策略、W-05 新断言、写集变化）②P3 更正段 ③新 `drawing_hash` ④剩余风险。
