# FIX-UTF8：drawing 片补 UTF-8 写图硬规则

你是本仓施工 worker。只改 `skills/codist-drawing/SKILL.md` 与 C11 锁定词项；
不跑实验、不改工具/码表/图纸、不写 Git。修完写 `dispatch/FIX-UTF8/report.md` 与
`receipt.md`，停下等 astra 复审。

## 事实（可复核）

- RUN10B 首轮 76 条里 **64 条 `E_CHECKLIST_MISSING`**，原文把 `属主` 写成 `??`、
  `错误码` 写成 `???`：PowerShell 默认编码把中文写坏，工具按 UTF-8 读，八问全对不上。
  恢复 UTF-8 后第二次 `list` 直接 0（`dispatch/RUN10B/report.md` §2、
  `E:\codist_run10b\docs\progress.md` 的 RUN10B list 1 段）。
- RUN9/RUN10 也各有 64 条同类错误；这不是八问教学缺口，是写文件编码缺口。
- 操作员要求先修这个问题，并单独 astra 复审。

## 目标

`skills/codist-drawing/SKILL.md` 里明确一条**可执行**的写图编码规则，下一次冷启动
不再把中文写成 `?`。

## 合同

### 1. 位置与内容

放在「当前 `@7` 必读判据」小节内（或紧邻的“写图顺序/自检”段），正文增加 **2–3 行**，
必须包含以下语义且逐字出现 `UTF-8`、`BOM`、`Set-Content`：

- 图纸文件必须是 **UTF-8（无 BOM）**；
- PowerShell 5.1 不要用默认 `>` / `Out-File` 写中文（会变成 `?`）；
- 用 `Set-Content -Encoding utf8` 或 Python `write_text(..., encoding="utf-8")`；
- 八问的 `q` 是中文逐字比较，写坏编码会报 64 条 `E_CHECKLIST_MISSING`，先查编码再改内容。

不要复制码表/字段表/机器块；整片仍 ≤200 行。

### 2. 锁定测试

`tests/test_skills_inventory.py` 的 `test_c11_drawing_skill_carries_at7_criteria`
term 元组追加：`UTF-8`、`BOM`、`Set-Content`。
不改 C12、不改原有断言。

### 3. 验证（证据落 `dispatch/FIX-UTF8/run/`）

1. `py -m unittest tests.test_skills_inventory -v` → `01-skills-inventory.out`
2. `py -m codist.doctor --skills` → `02-doctor-skills.out`
3. 只读探针 `doctor._contract_offenders` 与行数 → `03-slice-contract.out`

`py` 不可用时用已安装 Python 3.12，`PYTHONPATH=src`，收据写明。

## 边界

只改 `skills/codist-drawing/SKILL.md`、`tests/test_skills_inventory.py`、
`dispatch/FIX-UTF8/**`；不写 Git、不跑实验、不发起评审。

## 报告与收据

- `report.md`：首行 `STATUS: done`；≤半屏；写清新增行、C11 词项、3 条命令退出码、行数。
- `receipt.md`：逐条命令 + 退出码 + 行号。
