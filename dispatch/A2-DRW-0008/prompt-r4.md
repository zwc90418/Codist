# DRW-0008 rev5 收尾：补注册回归收据 + P2 措辞 + 干跑哈希

`dispatch/A2-DRW-0008/review-r4.md`：P0=0，**P1=1**，P2=1。其余全部通过（9 closed / 1 open 属实、pin/scope 对、wiring 抽查对、无退步、impact minor 成立）。

督导已按评审要求**亲自跑了** PRD 明定的整模块回归，证据在 `dispatch/A2-DRW-0008/run/11-r3-register.out`
（第 1 行是命令、末行是 `[exit 0; expected 0]`，11 项 OK）。

## 授权与范围

只改：`drawings/DRW-0008.md`、`dispatch/DRW-0008/dry-run.md`、`dispatch/A2-DRW-0008/**`。
不改 `src/`、`arch/`、`prd/`、`ledger/`、`reviews/`、其它图纸。不注册/签字/rebuild/全量套件/codex。

## 修一（P1）：两处缺收据

- T01 的 `done_when.receipts` 增加 `"C-02": "dispatch/A2-DRW-0008/run/11-r3-register.out:1"`；
- T03 的 `done_when.receipts` 增加 `"C-01": "dispatch/A2-DRW-0008/run/11-r3-register.out:1"`；
- 删掉 T01、T03 的 `done_when.fail` 里那条 "PRD 指定的 ARCH 注册回归尚未产生本稿实跑收据。"（其余 fail 条目保留）。

## 修二（P2）：T05/D-01 的 shape 不许把未实现的能力写成现状

现在写的是「层闭集、允许清单、棘轮；上下文注入；每个边界一个反例」。实际 `arch_layers.check(block)` 与
`check_imports(block, root)` 都没有 ctx。改成把注入明确标成目标：
「层闭集、允许清单、棘轮、每个边界一个反例；上下文注入是 G-3 / M3 目标，本稿未实现，不得按此单读交付物判定注入已验」。

## 修三：干跑记录里的哈希前缀

改完图纸后重算 `drawing_hash`，把 `dispatch/DRW-0008/dry-run.md` 里 rev5 段的
「rev5 的 `drawing_hash` 前缀：`86a7dfcd`」替换成新的前 8 位（保留"rev5"字样与缺口 9–11 的处置表）。

## 验证与收据

- `python -m codist.drawing check drawings/DRW-0008.md --stage list`：应只剩 `E_PLACEHOLDER_MISSING` 一条（评审占位由督导补），
  把完整输出写进 `run/12-r3-check-list.out`；
- 逐条核对：T01/C-02 与 T03/C-01 的 receipts 指向的行，末段逐字等于 `python -m unittest tests.test_arch_register`；
- 报告写 `report-r4.md`：`STATUS`、三处改动、list 退出码与 finding 列表、新 drawing_hash。
