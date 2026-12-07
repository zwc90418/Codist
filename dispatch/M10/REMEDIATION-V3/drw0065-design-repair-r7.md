# DRW-0065 第七轮设计链修复报告

## 结论

第七轮恢复答卷的 4 项设计链缺口已由操作员授权的 `gpt-6.2-sol` worker 修复。督导已独立复跑离线测试并核对候选、脚本、材料清单与上游证据哈希：46 项测试通过，1 项因 Windows 缺少 symlink 特权跳过；当前候选可提交下一轮官方只读干跑。

本报告不声称官方干跑、首钉评审或注册已经通过。

## 4 项缺口处置

| # | 缺口 | 处置与证据 |
|---|---|---|
| 1 | override 窄窗口跨进程重试被 PID 变化误拒 | `.tmp/run_drw0065_bootstrap_with_snapshot.py` 将稳定前置条件与 `bootstrap_process` 分开；首跑进程原样保存在 @3 快照，重试进程单列在收据。重试仍要求同授权未消费 override 恰为物理头，并按原物理头重放、核对 `override.prev_hash`。测试 `test_new_process_does_not_change_stable_preconditions`、`test_resume_requires_physical_head_and_unconsumed_override`。 |
| 2 | 宿主零错误证明可被缺失字段绕过，校验与哈希不同字节，且无法识别受保护路径漂移 | 新增 `.tmp/drw0065_protected_snapshot.py`，调用官方 `worker._protected/_snapshot` 并保存完整路径集合与指纹映射；扫描升级 @3。两处 `errors` 必须显式等于 `[]`。扫描与 impact r2 各只读一次原始字节，解析与 SHA-256 同源。bootstrap 锁内重算并精确比较；Windows `ledger/.lock` 用只读映射读取实际字节。测试覆盖缺失/null/假值、路径/指纹漂移、同字节读取与精确 override 后缀回放。 |
| 3 | 干跑未绑定候选全文与材料清单 | `.tmp/run_drw0065_dry_run.py` 在官方 `dry_run.run` 成功返回且 `gaps=[]` 后，才原子写 `dispatch/DRW-0065/dry-run-candidate-binding.json`。sidecar 绑定候选全文 SHA-256/bytes_len、机器块 drawing_hash、prompt SHA-256、66 份材料路径/长度/哈希、原始答卷 SHA-256、正式 `dry-run.md` SHA-256。评审 prompt、评审启动与注册入口均先复核绑定；注册期间密封证据实际路径。测试覆盖正文变化、材料变化、缺 sidecar、非零 gap、记录被换与 sidecar 写入时序。 |
| 4 | 上游证据候选与脚本哈希过时 | `.tmp/build_drw0065_upstream_evidence.py` 已重建；`dispatch/DRW-0065/upstream-evidence.json` 覆盖 25 条当前文件事实，候选全文/机器块、@3 wrapper、扫描适配器、干跑/评审/注册入口与测试均为当前字节。保留真实账本头、seq 2021–2023 和只读 list 诊断。 |

## 实际修改文件

- `.tmp/register_drw0065.py`
- `.tmp/run_drw0065_bootstrap_with_snapshot.py`
- `.tmp/check_drw0065_host_scan.py`
- `.tmp/drw0065_host_identity.py`
- `.tmp/drw0065_protected_snapshot.py`（新增）
- `.tmp/drw0065_test_scratch.py`（新增，离线夹具私有目录）
- `.tmp/run_drw0065_dry_run.py`
- `.tmp/build_drw0065_upstream_evidence.py`
- `.tmp/build_drw0065_dry_run_prompt.py`
- `.tmp/build_drw0065_review_prompt.py`
- `.tmp/run_drw0065_review.py`
- `.tmp/test_drw0065_bootstrap_snapshot.py`
- `.tmp/test_drw0065_registration_review.py`
- `drawings/DRW-0065.md`
- `dispatch/DRW-0065/dry-run-gap-closure.md`
- `dispatch/DRW-0065/dry-run-prompt.md`
- `dispatch/DRW-0065/upstream-evidence.json`
- `dispatch/M10/REMEDIATION-V3/status.md`
- `docs/TODO.md`
- `.tmp/remediation-v3-safe-commit-files.txt`

批准的 `.tmp/remediation_v3_bootstrap.py` 字节未改；未修改 `src/**`、既有 `tests/**`、PRD/ARCH/账本/注册表/DRW-0064，未执行 Git 写操作。

## 独立验证

| 命令/检查 | 结果 |
|---|---|
| `python -X utf8 .tmp/test_drw0065_registration_review.py -v` | 25 项通过，1 项 symlink 权限跳过 |
| `python -X utf8 .tmp/test_drw0065_bootstrap_snapshot.py -v` | 21 项通过 |
| 13 个修改 Python 文件 `ast.parse` | 全部通过 |
| `drawings/DRW-0065.md` 机器块解析 | findings=[]；forbidden=103，无重复 |
| 新增宿主路径与 `.tmp/**` forbidden 匹配 | 全部命中 |
| 批准 bootstrap SHA-256 | `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`，未变 |
| 66 份材料清单与 dry-run prompt | 逐项一致 |
| 25 条上游文件事实 | 全部与当前字节一致 |

## 当前候选绑定

- 文件：`drawings/DRW-0065.md`
- bytes_len：53457
- SHA-256：`debd916095d0a6f464fb9b9a4ba88bd9dc395084c844078fc883e9103101e7c9`
- drawing_hash：`f57719124848742f18f55a0b1269cb2c489567345d29007645da96fd8a26cbe7`
- wrapper SHA-256：`5004eab084b82a65cc89f660ea98de5381fb5608a6836c2bbdf4a73eacd820bc`
- register SHA-256：`07c7b4a9a89f0cc59c96f565bf334d366a9211c83729a591b46200eb660566ff`

## 待督导执行

1. 重建并封存最终上游证据与干跑 prompt 后，运行下一轮官方只读干跑；期间不得并行运行任何会写仓库的扫描自测。
2. `gaps=[]` 后生成候选绑定 sidecar，再生成首钉评审 prompt 并运行独立全量评审。
3. 评审通过后持租约执行官方注册，写 impact@2 r2，生成同令牌 @3 宿主扫描，再执行批准 bootstrap。
4. 若下一轮仍有问题，按操作员 2026-12-06 后续授权派 agy 调查 worker，先复盘七轮未收敛根因并给出修复方案，不继续盲修。
