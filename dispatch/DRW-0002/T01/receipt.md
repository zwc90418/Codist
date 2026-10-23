# T01 收据：声明闭集、schema 升位与注册口

> 合同 `drawings/DRW-0002.md` rev14（`953991a6…`，账本 seq 60）；环境 `PYTHONPATH=F:\codist\src`、`PYTHONIOENCODING=utf-8`。
> 每条 C 一行：编号 | 命令 | 退出码 | 输出摘要。

C-01 | {python} -m codist.plan --write | 0 | 已写入 docs/PROGRESS.md；派生结果与现有字节一致（git 无改动）
C-02 | {python} -m codist.plan --check | 0 | docs/PROGRESS.md 与派生结果一致
C-03 | {python} -m unittest tests.test_declaration_model | 0 | Ran 8 tests：21 键闭集、三件套、@1 不判 / @2 forced 拒、未知 schema 拒
C-04 | {python} -m unittest tests.test_declaration_at2 | 0 | Ran 4 tests：隔离副本 @2 rev15 full 通过；真仓库 6 份字节 sha256 前后不变
C-05 | {python} -m codist.drawing check drawings/DRW-0002.md | 0 | pass（rev14 已注册，重复校验放行）
C-06 | {python} -m codist.drawing check drawings/DRW-0001.md | 0 | pass（@1 只读兼容，不判闭集）
C-07 | {python} -m unittest tests.test_drawing_codes_have_fix | 0 | Ran 7 tests：70 个 drawing 码 + 13 个其他入口码逐行派生，含 E_REGISTRY_MISMATCH
C-08 | {python} -m unittest tests.test_drawing_contract | 0 | Ran 38 tests：产物、确认、版本、kind 闭集（含 baseline）全绿
C-09 | {python} -m unittest discover -s tests -t . | 0 | Ran 470 tests：OK（补测后复跑；基线 446 + 本任务新增 24）
C-10 | {python} -m unittest tests.test_check_registry | 0 | Ran 6 tests：仅 registry 拒、默认首次注册缺检查器拒、仅事件放行、hash 冲突 E_REGISTRY_MISMATCH、同 rev 改内容 E_REVISION_REWRITTEN、--require-checks 缺一项退 2
C-11 | {python} -m unittest tests.test_registration_idempotent | 0 | Ran 2 tests：首次注册 +1、重复 +0、产物与 registry 字节不变；DRW-0002 rev1…14 仍在
T01-audit | C-01…C-11 复跑（CHECK_MODULES 归 CLI 层后） | 0 | 11 条全部退出 0；C-09 Ran 470 tests OK；工作树干净
