P0=0 / P1=4 / P2=2

模块集合核对通过：67 个现有模块 + `flow_model`/`flow`/`dispatch`/`note`/`evaluate`，无漏项、重复或不存在模块；13 组件、6 层及 §9 行数与实测一致；PRD rev17 hash 正确；未发现对 `drawings/`、`prd/`、`reqdiscuss/` 或账本的改动。

[P1] arch/ARCH-0001.md:1020-1024；src/codist/arch_evidence.py:36-45 `current_state` 第 8 条证据没有 `line`，校验器也允许无行号 → 为该证据补真实行号，并强制现状证据带 `file+line`。

[P1] arch/ARCH-0001.md:7-18,758-820 正文驱动表与机器块中 D3–D7 的 scenario/budget 对不上 → 统一正文与机器块字段，避免注册后产生两套驱动契约。

[P1] arch/ARCH-0001.md:46-114；src/codist/drawing_checks.py:20,48 `drawing_checks` 标成 domain，却导入 `pathlib` 和 ownership service，违反层规则且未列入 V1–V12 → 重分类/拆依赖，或补明确 owner、due 的违规记录。

[P1] arch/ARCH-0001.md:1037-1043 以 `docs/TODO.md:134` 作为“42→67 模块覆盖”现状证据；该文档只能证明缺口/计划，不能证明实现清单 → 缩窄断言，改用可复核的实际文件/机器块收据。

[P2] src/codist/arch_register.py:28-29 `arch check/register` 未接线 drivers、layers、ADR、ratchet；§12 G-2 已声明该差距 → 后续里程碑接线，或在门禁说明中持续标为延期项。

[P2] src/codist/arch_model.py:1 模块 docstring 仍写“42 模块”，与 rev3 的 72 条 modules 不一致 → 更新说明文字。

本环境执行 `py -m codist.arch check ...` 失败，原因是系统没有可用 Python 安装；静态核对未发现证据行越界。存在阻断项：上述 4 个 P1。