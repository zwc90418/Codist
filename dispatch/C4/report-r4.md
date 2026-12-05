# C4-r4 交接：ARCH-0001 rev20

STATUS: done

- 退出码：真实 `arch check` 为 0（0 阻塞、19 告警）；`--placeholder` 为 2，唯一阻塞 `E_PLACEHOLDER_MISSING`；指定 19 个测试模块为 0（180 项通过）。49 个临时根负例双入口阻塞码和告警一致，零事件、零快照。
- `arch_hash`: `546f9ec6b5f7d352eae822cb30af72a7cd00653f76f7fc23e6158002ab2f7a9a`
- 文件大小：104289 bytes；SHA-256: `2bbce66c7ce2ee103fc2ffd9bb42f40b564485b17276d10ce4a5dc276ed183fd`
- 16 个组件；107 个模块映射（99 existing、8 planned）。告警为 14 个 PRD REQ 未承载、4 个规模增长获批、1 个预算未校准。
- `code_registry` 映射到 `cli`（delivery）：它为交付入口汇总并查询拒绝码，实际取用 service 层的 `closure`、`milestones` 和交付层的 `plan`（`src/codist/code_registry.py:34`）。不能归 domain 或 service；后者不得 import CLI。未伪造源码依赖变更。

## 记一笔（未关）

- AC-104.3：`CheckContext`/时钟注入仍为 G-3/S3/M3，V5 的 M2 原期限已逾期。按指定种子实测闭包 53 个模块。独立图纸调用支路 `src/codist/drawing_checks.py:61` → `drawing_task` 不在此闭包；该支路的现存时钟回退仍需迁移。
- 通用 ADR 接线仍按 G-2/S2/A5，不转到 M3。
- `arch_model` 与 `arch_ratchet` 直接读盘各登记一条 gap；真实源码导入是否越层仍无机器门。三条均为 supervisor/M3，不因自报 `violations` 被拦而视为已实现。
- ARCH minimal 形状门已实测；下游如何核对模式选择的权威记录未改。注册 API 和 JSON 分栏已验证，既有注册 CLI 文本分支仍不消费 `warnings`（`src/codist/arch.py:85`），本轮白名单未授权该文件。

本轮未改 confirmation，未在真实工作区签字、注册、重建或启动评审，未跑全量套件。逐项判据见 `receipt.md`；复跑入口为 `run/probe_r4.py`（从仓库根运行，`PYTHONPATH=src;.`）。下一步是督导独立复核，不以本收据代签。
