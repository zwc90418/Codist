结论: fail

P0: 无

P1:

- **评审结果被提前写成通过。** [评审记录](/F:/codist/reviews/DRW-0001.rev29.review.json:76) 已写 `findings: []`、`conclusion: pass` 和 r2 `exit: 0`；但核查时 `codex-r2.md` 不存在，r1 结论为 fail，本轮 r2 尚未结束。`records=ok` 只证明记录形状合法，不能证明评审通过。应在实际评审结束后据实生成记录，不能预填结果。r1 第一条尚未实质闭合。

P2:

- **“等 rev29 注册再复跑”的前提已被真账本推翻。** [账本 seq260](/F:/codist/ledger/current.jsonl:260) 已登记 rev29，`drawing_hash=82aad9cf…` 与当前稿一致，REGISTRY 也已有对应记录。[复跑表](/F:/codist/dispatch/DRW-0001/dry-run.md:439) 仍以“未注册”为挂起原因，因此 r1 第三条仅部分闭合。应更新注册事实并取得注册后的复跑收据；不能继续沿用此前归因。不推断注册由谁执行。

- **评审绑定的干跑材料不是当前版本。** [materials](/F:/codist/reviews/DRW-0001.rev29.review.json:35) 记录 `ed4bc94c…`，实际文件 SHA256 为 `8615a152ffb2ffff0a1bd22173145391da693ac0e0681208dc81a7cd3eeddd30`。当前补记未被该哈希覆盖，应冻结最终材料后重新绑定、复审。

- **新增步骤预期与实际证据不符。** [T03/C-20 的 expect](/F:/codist/drawings/DRW-0001.md:3716) 声称输出“rev33 与 61 条需求”；PRD rev33 实际为 **152 REQ / 178 AC**，[既有输出](/F:/codist/dispatch/A1-DRW-0001/run/dryrun/T03-C-28.out:4) 也明确写 152。测试按当前 PRD 动态断言，不能证明图纸写死的 61。应同步修正正文、X-07/X-12 与步骤预期。

P3/notes:

- r1 第二条已闭合：full-copy 收据已包含命令和退出码。
- 已复核 `review check`、`drawing --stage list` 通过；直接调用只读进度比对函数得到 `OK`。未跑测试套件、未修改文件。
- F-01～F-04 修法有对应静态证据；F-05 层名已对齐，依赖冲突仍属已登记待裁事项；F-06 按实际锁行为记录，符合原任务的例外约定。
- `@7` 差异除已说明迁移外，还新增了 [ledger → DRW-0014/T08 移交](/F:/codist/drawings/DRW-0001.md:4009)。因此不能断言“仅补迁移字段”；当前 diff 不足以认定写入者。