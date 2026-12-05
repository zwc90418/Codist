# DRW-0020/T06 · §5.2 跨图改动核对

命令从仓库根目录运行，`{python}` 使用 Python 3.12+，源码检出环境设置 `PYTHONPATH=src`。退出码取自 T06 实跑，前后 SHA-256 取自各施工任务的快照。

| # | 改动 | 交付物 | 原属主 | 施工任务 | 验收命令 | T06 退出码与日志 | 改前 → 改后 SHA-256 |
|---|---|---|---|---|---|---|---|
| 1 | `dispatch.requested` 的可选字段 `worker_type`、`artifact_kind`、`stage`、`worker_md`、`config_digest` | `src/codist/ledger_shapes.py` | DRW-0016/T03 | T01 | `{python} -m unittest tests.test_worker_contract.Types` | 0，[C-01](../../C10-M7/T06/run/C-01.out) | `c1b484b365c17cc6f5a447677fcc68e8f68329ebef4c49c236eb407bfcdb74d8` → `defa63f5353a85dec02471c2f061ea11452842a696ce7d3b9449a6b533fb9e6f` |
| 2 | `started` / `deferred` 事件和形状、`ended` 必须已有 `started`、督导派发写权 | `src/codist/ledger_core.py`、`src/codist/ledger_shapes.py` | DRW-0016/T03 | T03 | `{python} -m unittest tests.test_worker_contract.Events` | 0，[Events](../../C10-M7/T06/run/5.2-Events.out) | core `7d78036255e4f40ca0802b68ac29cbe35a8f1e34c98bf6d62c73545b9e695650` → `0dfb3eb18c8dbebaed9b04260e32b9803f9cc1c2fff07cb90eebcf2efba242c8`；shapes `defa63f5353a85dec02471c2f061ea11452842a696ce7d3b9449a6b533fb9e6f` → `9620b2743761d05ecec2eb73ae2bc8a16879149b0b7f1c14db810cee405db374` |
| 3 | `parse_spec` 三轴与派发角色判定 | `src/codist/dispatch.py` | DRW-0016/T12 | T02 | `{python} -m unittest tests.test_worker_contract.Stage` | 0，[C-03](../../C10-M7/T06/run/C-03.out) | `6fa885c64bb60616c2ef64fd0369b596ef3085490695e4e865406ff74f06c5fe` → `47bb81b58dd8be9078cab6108909c3f66ab71051d97b5d9486348237cb49bbe7` |
| 4 | `once` 在 runner 前后写 `started` / `ended` 并接单轮超时 | `src/codist/dispatch.py` | DRW-0016/T12 | T03 | `{python} -m unittest tests.test_worker_contract.Events` | 0，[Events](../../C10-M7/T06/run/5.2-Events.out) | `47bb81b58dd8be9078cab6108909c3f66ab71051d97b5d9486348237cb49bbe7` → `ef783711dcf944c7c5fd42049cc1f11864dff42ba527a2ac3a38f8b2133eab91` |
| 5 | doctor 接入 worker 类型漂移检查 | `src/codist/doctor.py` | DRW-0019/T03 | T01 | `{python} -m unittest tests.test_worker_contract.Types` | 0，[C-01](../../C10-M7/T06/run/C-01.out) | `95a2a9da16ab322d1db8d8e08fd3a25c6fb93bff0ac8f650616df54f965f3137` → `2369b8263b16cb2c5750cc4521970d88814f91a95d9f7aac53a9e0470398719a` |

- 第 1、5 行取自 [T01 收据](../../C10-M7/T01/receipt.md)。第 5 行的前后值另与 `f64c9d1` 的父提交及该提交的原始文件字节核对一致。T06 工作区的 doctor 摘要为 `422996e175d40315e877b465021a00d993942d0b9c107b9cb527933561359378`，与 T01 提交相比差异仅为 `check_skills` 的 docstring。
- 第 3 行取自 [T02 收据](../../C10-M7/T02/receipt.md)「文件摘要与未证明项」。第 2、4 行取自 [T03 收据](../../C10-M7/T03/receipt.md)「SHA-256」，与 T06 工作区读到的 core、shapes、dispatch 三个末态摘要一致。T02 r3 收据没有另记末态摘要，第 4 行沿用 T03 收据采用的 T02 记录值作为基线。
- **督导豁免**：第 3 行改后值与第 4 行改前值 `47bb81b5…` 是 T02 记录值，T02 r3 未再留快照，事后无法重建。operator 2026-11-20 16:57 授权直接豁免推进 M7 收口；替代证据与边界见 [C10-M7 豁免](../C10-M7/WAIVER.md)。上述值按原文保留，不冒充「从 r3 快照计算」。
