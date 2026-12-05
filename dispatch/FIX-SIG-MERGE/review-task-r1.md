你是 FIX-SIG-MERGE 的独立只读评审。只读、不改文件、不写账本、不跑测试套件；
输出由 `codex -o` 保存到指定原文。

## 对象

`git diff HEAD -- src/codist/drawing_relations.py tests/test_drawing_relations.py docs/DRAWING-CODES.md`，
以及 `dispatch/FIX-SIG-MERGE/report.md`、`receipt.md`、`run/01`–`07`。

## 背景

RUN10B 首轮 11 条 `E_STEP_USES_LATER_ENTRYPOINT`：10 条 `ledger verify` 家族 + 1 条
`plan --stdout`。旧 `_command_signature` 只取“模块 + 第一个非旗标 token”，不同旗标被
当成同一条边，早期任务跑任一 `verify` 都撞上后置入口。本轮改为保留模块后全部 token
（含旗标、按顺序），可选段 `[...]` 仍剥掉。

## 必须回答

1. 新签名是否真的消除“同子命令不同旗标”的误报，同时仍能抓住“同子命令同旗标”的后置入口；
   有无新的假阴性（例如步骤少写旗标、旗标顺序不同、可选段在步骤侧出现）。
2. `test_same_subcommand_different_flags_does_not_match` 与
   `test_same_subcommand_same_flags_still_matches` 是否真的分别覆盖这两个方向；
   `test_command_signature_strips_optional_segments` 是否仍成立。
3. 是否只改了这一条判定；`E_ENTRY_CREATED_TWICE`、`E_MODULE_UNREACHABLE`、
   `E_BASELINE_MUST_NOT`、dry-run 等判定有没有被连带改变。
4. `run/03` 的 EP-04 失败是 `docs/TODO.md:1070` 的绝对路径，与本改动无关；
   看 `run/06`/`run/07`（修 TODO 后 portability 与 contract e2e 是否转绿）再判。
5. 文档 fix 行是否与代码一致；有没有把“同签名”说成“同子命令”。
6. 残余 P0/P1/P2/P3；P3 可只记录。明确说明没有跑测试套件、没有改文件。
7. 最后一句：是否建议督导提交。

不要改任何文件；不要运行 RUN10B。
