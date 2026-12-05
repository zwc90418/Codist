# DRW-0016 rev3 只读复审（r1）

你是只读评审者。只做静态复核，**不要运行测试套件**（`py -m unittest discover` 会挂很久）；
不要修改任何文件。仓库 `F:\codist`，HEAD 工作树包含 rev3。

## 背景

`DRW-0016` rev2 的 r3 复审（`dispatch/DRW-0016/rev2/codex-r3.md`）只剩一条 P1 和一条 P3：

- P1：T12 的三个消费者（dispatch / registration / closure）没有各自可解析的调用边；T12 交付物没有消费者
  改动归属，`registration` 只停在名字上；`C-06` 的 `expect` 还要求消费 `review_model#gates`，与 D-01/D-07
  写的 service 层 `review_checks#gates` 不一致。
- P3：正文把已有的 AC-140/c8 写成待补；T01 的 action 仍写 `c1…c7`。

本轮 rev3 只做 repair（`amend --reason repair --of 2`，seq231，`drawing_hash` 前 8 位 `32c48592`）。
scope（22 REQ / 22 AC）与 milestone M6 未动；`prd/`、`src/`、`tests/` 未改。

## 请回答

1. **r3 的 P1 是否真的关闭？**
   - 三条消费者边（`dispatch#once`、`prd_registration#write_confirmation`、`closure#run_cases`）是否
     各自独立、目标是否解析到 `review_checks#gates`，且 `review_checks#gates` 在某个任务的
     `declarations.authority_of` 里？
   - CLI 面 `entrypoint:EP-08 → review#gates` 与 `review#gates → review_checks#gates` 是否说明清楚？
   - `dispatch` 没有 CLI 时，`EP-09`（kind=api，invoke 是 T12 直接调 `once` 的消费者测试）是否
     足够诚实，还是仍在伪造入口？
   - `C-06` 的 `run` / `expect` / `do` 是否消费真实符号（`dispatch.once`、
     `prd_registration.write_confirmation`、`closure.run_cases`），不再要求消费 `review_model#gates`？
   - T12 的交付物（D-07…D-10）是否落到具体模块与符号，`registration` 是否落到
     `prd_registration#write_confirmation`？
   - 每条新/改 wiring 是否有 e2e 与带 `error_code` 的 negative？dispatch 边没有 CLI 时用
     green 测试内部断言拒绝，是否可接受？

2. **repair 有没有偷偷动 scope / milestone，或删断言？**
   - 对比 `drawings/DRW-0016.md`（rev3）与 HEAD 的 rev2；重点看 `scope`、`milestone`、`traces`、
     `expected`、`done_when`、`must_not`、已有 AC 的 case 点名。
   - rev3 是否新增了任务？是否改了已注册的 AC 认领？

3. **rev3 与 rev2 的差异是否只在修表达？**
   - 允许的差异：新增 dispatch 模块/EP-09、W-31/W-32/W-33 目标改写、W-34/W-35、T12 的 D-07 目标从
     `review_model.py` 统一到 `review_checks.py`（D-01/模块责任本来写的就是 `review_checks#gates`）、
     D-08…D-10、C-06 文本、P3 的正文。
   - 如果还有别的语义变化，请点名文件和字段。

## 输出

按 P0 / P1 / P2 / P3 列 findings；每条给文件:行、为什么、最小修法。P0/P1/P2 之外不要展开长文。
不要运行测试套件，不要改文件。
