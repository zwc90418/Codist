# 修一个工具缺陷：`prd register` 不认契约债基线

## 现象（已复现，2026-11-16）

真实仓库 F:\codist 里 `docs/prd-contract-baseline.json` 已重钉到 PRD rev32（hash 63f66fb8…，117 条 `E_AC_UNVERIFIABLE` 存量债在 items 里）。

- `py -m codist.prd check prd/PRD-0001.md` → exit 0，117 条降级为 warn `E_PRD_CONTRACT_DEBT`。
- `py -m codist.prd confirm prd/PRD-0001.md --by agent` → 通过（发布依据/review 门都过）。
- `py -m codist.prd register prd/PRD-0001.md` → **exit 2**，117 条 `E_AC_UNVERIFIABLE` 仍是 block。

根因：`src/codist/prd.py` 只有 `check_file` 调用 `prd_contract_baseline.evaluate` 做降级；`register_file` 直接调 `validate_machine`，完全没走基线。结果是「基线存在的意义（允许带着已冻结的存量债升版）」在注册这一步失效——任何有存量契约债的 PRD 都无法注册新版本。

## 要做的改动（只有这一处语义）

让注册与校验共用**同一个**判定，不许复制第二套基线逻辑：

1. 在 `prd.py` 里把「validate_machine + glossary + 基线降级 + warning 过滤」抽成一个函数（例如 `_verdict(path, root, *, stage, include_warnings, today)`），`check_file` 与 `register_file` 都调它。
2. `register_file` 的失败判据改为：抽出的函数返回的 findings 非空即拒（保持现有 `{"ok": False, "findings": [...]}` 形状）。
3. 基线语义必须原样保留：
   - 命中 items 的债降级为 warn（`E_PRD_CONTRACT_DEBT`），不阻塞注册；
   - 基线外的**新债**仍是 block，注册拒绝；
   - 基线 pin 与文件 revision/hash 不一致 → 仍 block `E_PRD_BASELINE_PIN`（升版必须重新冻结，不许复用旧 pin）；
   - 基线条目对应的 finding 消失 → 仍 block `E_PRD_BASELINE_STALE`；`due` 早于今天 → 仍 block `E_PRD_BASELINE_OVERDUE`。
4. 不得改 PRD 正文、不得改基线文件的语义、不得降低任何既有判定。`check` 的行为与退出码必须逐字节不变。

## 测试（必须新增，且必须真跑）

放在 `tests/test_prd_register_baseline.py`（新文件；若已有更合适的测试文件按既有归属放）：

- t1 基线命中可注册：临时根里放一份带 1 条 manual-debt 的 PRD + 与该版本 pin 一致的基线（items 覆盖该债）→ `register` 成功，且账本只多一条 `prd.registered`。
- t2 基线外新债拒绝：同上，但 PRD 里再加一条不在 items 里的债 → `register` 拒绝，码是 `E_AC_UNVERIFIABLE`，账本没有新事件。
- t3 旧 pin 拒绝：基线 pin 指 rev N-1 → `register` 拒绝，码 `E_PRD_BASELINE_PIN`。
- t4 校验与注册同源：同一份 PRD 上 `check_file(include_warnings=False)` 的 findings 集合与 `register` 拒绝时的 findings 集合一致（同一函数，不许两套）。

要求：测试用临时目录与假账本，**不得**写真实仓库的 `ledger/`、`prd/REGISTRY.json`、`docs/prd-contract-baseline.json`。

## 验收命令（把输出贴进 report）

```
{py} -m unittest tests.test_prd_register_baseline
{py} -m unittest discover -s tests -t .
{py} -m codist.doctor --skills
{py} -m codist.ledger verify --full
```

（`{py}` 用本机 `py`；`PYTHONPATH=src`、`PYTHONIOENCODING=utf-8`。真仓库的 `prd register` 由督导在验收后自己跑，worker 不要跑。）

## 硬规矩

- 只改 `src/codist/prd.py` 与新增测试；不改 PRD/ARCH/图纸/基线/账本。
- 既有测试一条都不许放宽或删除；`git diff` 里 `tests/` 旧文件只允许必要的 import 行变化。
- 报告（`report.md`）与 `gates.log` 只在本任务目录；证据只写相对路径。
- 自评审：`codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o self-review.md -`，把 P0/P1/P2 修到 0 再交。

## 回执

`report.md`：改了什么、为什么、四个验收命令的退出码、`git diff --stat`、自评审轮次与结论。
