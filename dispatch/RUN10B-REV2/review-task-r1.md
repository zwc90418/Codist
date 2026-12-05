你是 RUN10B-REV2 的独立只读复审。只读、不改文件、不写账本、不跑测试套件；
输出由 `codex -o` 保存。

## 背景

`DRW-0001` rev1 已在 `E:\codist_run10b` 注册（seq5），但督导事后 astra 复核判
P1=1 / P2=2（`F:\codist\dispatch\RUN10B\codex-post.md`）：
- P1：W-05 把 `verify --payload-limit` 接到 append，W-09 把 `verify --full` 接到 rotate，
  W-08 把 `events → verify` 画成读取链；
- P2：W-04 用坏 hash 证明 `ledger_shapes#violations`（先被 `ledger_core` 拒），
  W-11 把 `E_HEAD_MISMATCH` 归给纯 `fold`，W-14 非法 SQL 证明 `query → render`，
  W-01/02 的 `E_CMD_NOT_PORTABLE` 不能从冻结哈希推出；T08 消费者归属失真、
  有图内消费者仍写 `not_consumed`。

本轮是**修复轮**，已产出 rev2 并注册（`drawing.validated` seq6，hash
`c118e677…`）。请只审“修订是否真的修掉上述问题”，不要把它当冷启动成败。

## 要读

- `E:\codist_run10b\drawings\DRW-0001.md`（rev2 当前文本与机器块）
- `E:\codist_run10b\drawings\DRW-0001.rev2.json`、`REGISTRY.json`、`ledger/current.jsonl`
- `E:\codist_run10b\reviews\DRW-0001.rev2.placeholder.json`
- `E:\codist_run10b\run\gates.log` 的 `RUN10B-REV2` 段
- `F:\codist\dispatch\RUN10B-REV2\worker-report.md`、`receipt.md`、`gates.log`、
  `DRW-0001.rev2.candidate.md`
- 原 findings：`F:\codist\dispatch\RUN10B\codex-post.md`
- 权威实现：`E:\codist_run10b\tool\src\codist\{ledger,ledger_store,ledger_core,canonical,drawing_artifact,drawing_selfproof,drawing_relations}.py`

## 必须回答

1. **P1 是否修掉**：W-05 是否从真正 append 入口到 `ledger_store#append`；W-09 是否从
   真正 rotate 入口到 `ledger_store#rotate`；W-08/W-11 是否只是只读验链/HEAD；
   正文是否不再声称 verify 触发写。给出入口 id / wiring id / 行号。
2. **P2-1 是否修掉**：W-04 是否用“hash 正确、payload 非法”事件并让 `ledger_shapes`
   先拒；W-11 是否把 `E_HEAD_MISMATCH` 归到验链/HEAD 边界；W-14 是否断言非法 SQL
   不进 render；W-01/02 的路径拒绝是否归到真实路径守卫。仍然只判“码在闭集里”还是
   真的区分了首拒点？
3. **P2-2 是否修掉**：T08 是否只消费真实产品依赖；已有图内消费者的交付物是否取消
   `not_consumed`；仅真正末端产物保留具名理由。
4. **注册与完整性**：rev2 的 `(id,rev,hash)` 在 registry、快照、placeholder、confirmation、
   `drawing.validated` seq6 是否一致；26 条原始 case 的命令与 `expect_exit` 是否逐条保留、
   是否仍在本任务 `expect` 点名；8 任务/36 交付物/13 AC 是否保持；新增 `C-08-20` 是否
   只是合法 SQL 正向 smoke，不是替换/删减。
5. **有没有新的 P0/P1/P2**：例如为了消 `E_ARTIFACT_UNUSED` 补的 consumes 是否把消费者
   硬塞给 `plan#main`；`E_WIRING_UNWALKED` 是否靠删边绕过；`E_STEP_INTENT` 的 red/green
   是否退化。
6. 残余 P0/P1/P2/P3；P3 可只记录。明确说明没有跑测试套件、没有改文件。
7. 最后一句：rev2 是否可作为“修掉 P1/P2 的样本”，还缺什么。

不要修改任何文件；不要运行 RUN10B 或冷启动。
