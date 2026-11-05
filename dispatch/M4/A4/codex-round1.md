P0=0 P1=0 P2=2

**P2-1 — W-12 的 negative 不能证明入口断线。**  
证据：候选机器块 `/architecture/wiring/W-12`（`dispatch/M4/A4/DRW-0014.candidate.md:747-752`）运行 `tests.test_drawing_codes_have_fix`；该测试只检查码表的 fix/severity/document projection（`tests/test_drawing_codes_have_fix.py:33-43`），没有调用 `codist.drawing check` 或 `drawing#check_file`。  
修法：改为运行真实 drawing check 反例，例如 `python -m codist.drawing check tests/fixtures/declarations/unknown-key.md --stage list`，并断言退出码及 finding。

**P2-2 — ceilings 的 `method_lines=80` 与现有实现不符。**  
证据：候选声明 `architecture.ceilings`（`DRW-0014.candidate.md:153-156`）；`src/codist/drawing.py:1640` 的 `main()` 延续至约 1847 行，单方法约 200 行，另有 `impact.py:42` 等方法也超过 80 行。当前校验器只校验 ceilings 字段形状（`src/codist/drawing_arch.py:71-81`），不会发现实际超限。  
修法：按实际快照提高 ceiling，或登记带 owner/due 的 ratchet 例外并补对应检查收据。

其余核查均未发现 P0/P1：

- 17 条 AC 均在 scope 与任务 traces 中覆盖；AC-91 逐字执行 `unittest tests.test_artifact_review`，测试文件存在且覆盖四项断言（`tests/test_artifact_review.py:120-157,186-205,268-343,346-359`）。
- 12 条 REQ 均有任务 traces，交付物均回指 `req_refs`。
- A2 文件均为 `materialized`；`created` 仅为 `tests/test_artifact_review.py` 与 T01–T08 收据。
- machine expected 均绑定真实 unittest 或 `codist.*` 命令，evidence 覆盖全部 run。
- pin `14a5004f…` 与 ARCH rev4 registry 一致；22 个模块和层均为 ARCH rev4 子集。`drawing_arch_pin.py` 缺口已在正文和 T05 交付物中明确登记（`DRW-0014.candidate.md:35-37,2053-2095`）。
- T08 命令均对应真实入口；13 个入口的 e2e 命令均出现，T08 只有 AC-125 覆盖性复跑。
- `prd_revision.review_gate` 确实要求缺失 PRD rev19 评审记录；rev19 为 seq 169，ARCH rev4 adoption/注册为 seq 171，`blind_extraction.at` 事后无法合规补造。A4 无权限内解法。

**是否可以进入注册：** `blocked-confirmed`。图纸本身无 P0/P1，但 PRD rev19 的历史评审门阻塞成立。需要 supervisor/operator 决定采用 `blocked.md` 的 A、B 或 C 路径；推荐由有权限者处理历史生效点例外，或先完成合规的 PRD 评审决策，再由督导注册图纸。