# 派工基线（督导写，worker 只读）

- 派工时刻：2026-11-14 08:0x +08:00；轮次：`M6-CONTRACT`（督导授权修复轮，非图纸任务）
- 依据：AC-141 判据落地（commit `3026929`）后，已注册 PRD rev31 出现 117 block；
  处置按 AGENTS.md R1 棘轮纪律（REQ-88 / REQ-63 既有实现）
- prompt：`dispatch/M6-CONTRACT/prompt.md`

## 派工时**不存在**的文件

- `dispatch/M6-CONTRACT/report.md`、`blocked.md`、`propose.md`、`codex-r*.md`、`run/gates.log`：均不存在
- `docs/prd-contract-baseline.json`：不存在
- `src/codist/prd_contract_baseline.py`：不存在
- `tests/test_prd_contract_baseline.py`：不存在

## 派工时的事实（督导实测）

- `py -m codist.prd check prd/PRD-0001.md` → exit 2；117 block（90 manual + 12 两判据 + 15 只读边界）+ 73 warn
- 全量套件：`Ran 2592 tests OK`（exit 0）
- 其他门禁全 exit 0：drawing pass / plan / claims / registry 108 / review_debt 22
- 工作树干净，HEAD = `3026929`

基线能证明"派工时这些文件不存在"，**不能**证明"之后没有短暂写过"。
