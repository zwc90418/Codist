# B32：零改动受管派工显式采纳宿主累计 bundle

你是本仓施工 worker。本班只修 B32，允许写：

- `src/codist/supervisor_bundle.py`
- `tests/test_supervisor_bundle.py`
- 证据与说明只写 `dispatch/M10/toolfix-b32/`

不碰 `src/codist/supervisor_bundle_state.py`、其它源码、`prd/ arch/ drawings/ ledger/ reviews/ .codist/`，不写 Git，不跑全仓套件，不起督导进程，不调用 codex/agy 自评审。

## 事实

- 当前 `BundleProducer._extract_snapshot` 在零改动时无条件抛 `E_FIELD_OUT_OF_RANGE: no real workspace changes since round baseline`。
- T02 已由宿主发布五文件累计 bundle，SHA-256 `0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152`；正式累计复审已 pass-with-notes，但零改动收尾轮无法生成受管 receipt。
- 独立调查见 `dispatch/M10/investigation-b32.md`；督导裁定见 `dispatch/M10/toolfix-b32/design.md`。采用“一项宿主签名授权 + 一项一次消费记录”，不实现调查中的四记录方案。

## 要做的事

1. 在 `supervisor_bundle.py` 增加宿主侧累计包授权 API：验证 canonical bundle、权威 declared、活动 drawing pin 与完整工作树指纹，使用现有 `HostBundleState` 签名原语写仓外授权记录。授权绑定 task、bundle SHA、完整 workspace fingerprint、declared、drawing pin；同内容幂等，冲突拒绝。
2. 修改 `BundleProducer` 的 snapshot 路径：有真实 delta 保持原行为；零 delta 时才允许显式授权采纳。无授权的零改动必须保持原错误码/原文。
3. 采纳时重新验证 bundle/diff/材料字节与完整工作树指纹；用确定的 adopted snapshot 进入原 material key、只读快照门禁、admission、publish、round claim 链。
4. 门禁必须在只读快照中实跑，且结果与被采纳 bundle 的 `code_facts` 一致（排除 `diff_path/undeclared` 派生字段）；不得相信预置绿。
5. 以原 bundle 的 `at` 与 `code_facts` 重发布，保证 canonical `code-bundle.json` 逐字节不变。已有 `pub-*` 不得被覆盖或伪造。
6. 增加一次消费签名记录：同一 `(task,bundle,dispatch_id,run_id)` 可幂等冷重放；其它 dispatch/run 不得重复利用同一授权。
7. 保持现有请求首绑、同请求字节幂等、未知轮次禁重跑、真实桥回执和 worker 自动 receipt 语义不变。

## 测试要求

在 `tests/test_supervisor_bundle.py` 增加离线用例，至少覆盖：

- 授权后零改动受管派工成功，评审精确调用 1 次，bundle 字节/SHA 不变，真实 receipt 链可走通。
- 无授权普通零改动仍拒绝，评审调用 0 次。
- 跨任务、跨 dispatch/run 重复消费拒绝。
- 授权后源码、未绑定基线文件、task.diff、code-bundle.json 任一漂移拒绝。
- drawing pin、declared、gate 漂移拒绝；预置假绿但真实门禁红拒绝。
- 同请求重放与冷重放幂等；未知结果仍拒绝自动重跑。

不得删除或弱化既有测试。`src/codist/supervisor_bundle.py` 必须保持 ≤400 行；用现有紧凑风格做等价替换，不新增模块，不改 state 文件。

## 证据命令

在仓库根执行并保留原始输出：

```bat
set PYTHONPATH=src
python -m unittest tests.test_supervisor_bundle -v > dispatch/M10/toolfix-b32/run/01-unittest-bundle.out 2>&1
python -m unittest tests.test_supervisor_bundle_state -v > dispatch/M10/toolfix-b32/run/02-unittest-bundle-state.out 2>&1
python -c "from pathlib import Path; print(len(Path('src/codist/supervisor_bundle.py').read_text(encoding='utf-8').splitlines()))" > dispatch/M10/toolfix-b32/run/03-line-count.out 2>&1
python -m codist.arch check > dispatch/M10/toolfix-b32/run/04-arch-check.out 2>&1
```

只跑上述套件/门禁，不跑 `unittest discover` 全仓。所有命令退出码与原始输出写入 `dispatch/M10/toolfix-b32/implementation.md`。

## 交付

写 `dispatch/M10/toolfix-b32/implementation.md`：

- 首行 `STATUS: done` 或 `STATUS: blocked`；
- 改动文件、关键 `file:line`、授权/消费记录形状；
- 每个证据命令、退出码、输出路径；
- 为什么普通零改动仍拒绝、为什么不会跨派发复用；
- 明确没碰的目录与“没写 Git”。

**不要创建 `report.md`，不要自评审。** 督导随后用 codex `gpt-6.2-astra/high` 独立评审；评审落盘后才安排正式 report。
