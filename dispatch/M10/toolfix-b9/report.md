STATUS: done

# toolfix-b9 · 注册端生效点与收据门

外审 T03 的 P0、P1-1、P1-2 均有定向回归证据。C-1 至 C-3、C-5 至 C-10 通过。C-4 实跑退出 1，剩余 49 个 M10 派发断言失败均在未修改的 HEAD `c87e2ca3` 复现。

## 实现与判据

| 外审项 | 改动与依据 | 临时根实跑 |
|---|---|---|
| P0 | 外审指出 ARCH 可「完全跳过收据门」。`arch_register.py:390` 在写锁内取时钟并检查收据，生效后关闭门的请求返回 `E_REVIEW_RECORD_MISSING`。督导直达提交函数时也核验生效收据（`arch_register.py:405`）。`codes.py:60` 和 `tests/fixtures/emitted-codes.json:273` 登记拒绝码，CLI 向生效前的调用返回「生效前夹具通道」警告。 | 生效事件与本次注册时刻相等时返回 2，账本无 `arch.registered`。同一开关在生效前返回 0，追加一条事件并报告警告。生效后走默认入口且缺收据也拒绝。 |
| P1-1 | 外审指出 PRD 和图纸在首条 `codist/arch@3` 前会跳过共享门。PRD 和图纸分别在 `prd.py:402` 和 `drawing_arch_pin.py:497` 按文档生效点启用共享门。沿用 REQ-100 的历史占位入口以保留 REQ-187 指定的生效前行为，原 ARCH 影响面检查继续单独判定。 | 临时账本只录入文档生效事件。PRD 和图纸都返回收据路径的 `E_REVIEW_RECORD_STALE`，账本无对应注册事件。图纸夹具同时命中其他正式门，本用例直接断言收据码。 |
| P1-2 | 外审指出「按历史时点判门、按当前时点入账」。`prd.py:434` 在锁内取受信时点，传给共享门和 `prd.registered.at`（`prd.py:490`、`prd.py:498`、`prd.py:328`）。注册 CLI 兼容接收旧 `--now` 参数并忽略它，只读 `check` 仍支持注入时钟。 | 以生效前时点和合法旧占位调用 PRD CLI，受信时钟在生效后，退出 2 且未入账。生效前正例同时断言门收到的 `now` 与账本事件 `at` 字符串完全相等。 |

`review_inputs.py:133` 的入口复用 T03 的 `resolve_document_policy`。正式门沿用该解析器对事件角色、形状和时点的判定。督导预检在 `doctor.py:350` 调用 `review_record_gate.py:370`，文档生效后扫描 Git 枚举到的源码、脚本和文档命令。静态检查发现调用时给出文件行号和 fix。离线用例覆盖 PowerShell 命令、Python 参数列表和 Markdown 命令，并验证帮助中的可选参数写法不触发警告。

## 临时放宽则变红

在独立 Python 进程中用 `unittest.mock` 逐项放宽，继续走真实 CLI 或注册入口与临时账本。每项均命中目标业务断言，导入和运行错误为零。正式判据复跑见 `run/toolfix-b9/C01-C03.out`。

| 放宽 | 结果 |
|---|---|
| 给 ARCH 夹具开关强制走生效前分支 | C-1 的生效时点反例变红，CLI 错误放行 |
| 在 PRD 和图纸接线处抑制文档生效信号 | C-2 两条反例均变红，收据拒绝消失 |
| 只向 PRD 评审门注入历史时点，保留提交点的锁内时钟 | C-3 变红，旧占位错误放行 |

## 验收

以下证据均在 `run/toolfix-b9/`。Python 命令使用派工指定的解释器和 `-X utf8`。

| 判据 | 实跑命令与结果 | 原始输出 |
|---|---|---|
| C-1 至 C-3 | `-m unittest -v tests.test_document_registration_cutover`，8 项通过，退出 0 | `C01-C03.out` |
| C-4 | `-m unittest tests.test_arch_register tests.test_drawing_arch_pin tests.test_m10_dispatch_wiring`，74 项，退出 1。`tests.test_prd` 不存在。另跑 101 项直接相关测试，含实际存在的 PRD 注册和评审门模块，退出 0。 | `C04.out`、`C04-module-inventory.out`、`direct.out` |
| C-5 | `-m codist.arch check arch/ARCH-0001.md --root .`，退出 0，报预算未校准警告 | `C05.out` |
| C-6 | `-m codist.drawing check drawings/DRW-0056.md --stage full --root .`，`pass`，退出 0 | `C06.out` |
| C-7 | `-m codist.doctor --preflight supervisor`，退出 0，包含 `arch-fixture-option`。首跑使用仓内临时目录被现有 temp 检查拒绝，仅为复跑将 TEMP、TMP 和 TMPDIR 指到仓外目录。 | `C07.out`、`C07-workspace-temp.out` |
| C-8 | `git diff --check -- src/codist tests`，退出 0 | `C08.out` |
| C-9 | 按 `splitlines()` 实测，全部在硬顶内 | `C09.out` |
| C-10 | `git status --porcelain` 核对 §5 路径，命中 0 项。开工时已存在未跟踪的 `dispatch/M10/toolfix-b9/codex.md`。 | `C10.out` |

C-4 通过 `git archive HEAD` 在临时根复跑。HEAD 退出 1，共 50 个失败和 1 个错误。当前 49 个失败名全在该基线内，主要报「existing bundle unaccounted for by host admission state」。仓外 TEMP 的代表用例重跑也复现。补跑的广口径相关套件与 HEAD 均为 27 个失败和 2 个错误，失败名一致。基线、对照和外部 TEMP 探针见 `HEAD-C04.out`、`C04-baseline-diff.out`、`M10-external-temp-probe.out`、`related.out` 和 `HEAD-related.out`。ARCH 账本损坏测试的夹具码改为已注册码，使该测试能进入原先要验证的损坏段断言。

| 文件 | HEAD | 实测 | 硬顶 |
|---|---:|---:|---:|
| `prd.py` | 816 | 804 | 816 |
| `arch_register.py` | 489 | 488 | 489 |
| `drawing_arch_pin.py` | 713 | 702 | 713 |
| `arch_impact.py` | 1571 | 1571 | 1571 |
| `arch.py` | 182 | 182 | 400 |
| `doctor.py` | 1380 | 1380 | 1380 |
| `review_inputs.py` | 377 | 382 | 400 |
| `review_record_gate.py` | 279 | 396 | 400 |

## 待裁定

- C-4 的派发侧失败仍需单独处理。当前完成的是本班三条注册端修复，C-4 保留实际的失败判定。
- 图纸入口的时钟贯穿需要另行授权 `drawing.py`。P1-1 已接通图纸的文档收据门。图纸写入口仍可把调用者的 `--now` 传给校验，提交时另取时间（`drawing.py:383`、`drawing.py:493`、`drawing.py:839`、`drawing.py:880`），因此调用方时钟与入账时点的统一只在本班点名的 PRD 写路径完成。
- 本仓注册命令均在临时根和临时账本内验证。无 Git 提交、stash 或 checkout。

## 证据指纹

| 文件 | SHA-256 |
|---|---|
| `C01-C03.out` | `5638728a0719370b76bf851044f088001ba9d085e7750bb6fca1d76df12cab4f` |
| `C04.out` | `e6518fe84976b6e28f19e7f5aab9391f1de6fa4f0465929bfe24d83ce8c02227` |
| `C05.out` | `387e98c68b751bfa7e70e10fecfcdaae283b10541262203c212b53b76930e1a9` |
| `C06.out` | `f749920e379f8ea27200c490272247f14ebe6bdb515a73ae6bd0e5a057042eb5` |
| `C07.out` | `5509ab911fc2b5c65558aad1e17e08234c36676949181c09c2e52439395b6580` |
| `C08.out` | `2095d5302e465922147e220c0389f7a923ea0c1509a23097f04b3c220798aef8` |
| `C09.out` | `d76c105b09e7cd7d2fd1de4759252ccd578d36cf222c82ece88fee79ba7f8bd3` |
| `C10.out` | `110c5e7a732b64468eb240ed4e273f0d70df029b4776ad9d3316c1f13162bb62` |
| `direct.out` | `6070a2ccb508ccabff97d732d8cc35b2b8f94a3b9a251079e8586c59958317b4` |
| `mutation.out` | `ca5bedd167eb948f65504b2d09b6c4521cdfbf2f4a93d11dfb26baeee7f14429` |
