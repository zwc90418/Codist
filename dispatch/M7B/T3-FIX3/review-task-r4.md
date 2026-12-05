# T3-FIX3 独立只读复审（r4）

仓库 `F:\codist`。只读，不改文件，不跑全量套件，不改 Git。

## 输入

- r3 评审：`dispatch/M7B/T3-FIX3/review/codex-r3.md`（1 P1 / 1 P3）
- 本轮修复：`src/codist/impact_cone.py` 的 `write_record` 现先 `verify_record`，校验失败不落盘；测试夹具改用 `_write_record_unchecked`，生产入口仍严格。
- 当前树：`impact_cone.py`（≤300）、`impact_cone_inputs.py`、`impact_points.py`、`arch_impact.py`、`tests/test_impact_cone.py`

## 必须核对

1. `write_record` 是否真的先校验再落盘；缺省/回退 `ledger_seq`、低于前序 `@2` 的序号是否在写入前拒绝；CLI/脚本是否共用该入口。
2. 测试夹具改用 unchecked 是否只用于构造坏记录，生产路径未被放宽；是否有对应生产入口拒绝断言。
3. 行数 285/198/345；`arch_impact` 净增 ≤0。
4. 真实 `impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` 是否 0。

## 输出

按 P0/P1/P2/P3 分组，逐条 `file:line`、证据、最小修法；最后 `P0=n P1=n P2=n P3=n` + `CONCLUSION: pass|pass-with-notes|fail`。
