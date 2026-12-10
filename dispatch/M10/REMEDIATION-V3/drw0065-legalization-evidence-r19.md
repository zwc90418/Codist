STATUS: done

# DRW-0065 第十九轮合法化证据与运行时闭包修复

第二轮独立审计的 1 项 P0 和 2 项 P1 已修复并通过离线回归。DRW-0065 仍是未签字候选。正式合法化和首钉证据待督导生成。

## 审计逐项结果

| 审计项 | 实现与验证 |
|---|---|
| P0 逐项原文证据 | 从原 Markdown 的唯一 `codist-prd` 机器块定位 214 个 `req_id`/`statement` 行对和 240 个 `ac_id`/`criterion` 行对，逐字段与注册快照比较。每项至少有一个连续区间同时覆盖自身两行。引用本项定义的区间碰到同组其他定义标记即拒绝。归一化编号、数字、大小写和空白后，整组理由相同即拒绝。离线正例使用原 PRD 定义区间，含非相邻的 `REQ-210` 第 2570–2578 行。负例覆盖纯 ID、纯定义、AC 交叉引用、跨条目、模板理由、定义值漂移和重复键。已更新 baseline 提示与候选正文。 |
| P1-1 运行时源码闭包 | 从同一九路径清单读取、密封并散列源码。按依赖顺序从已核对字节私有加载 runner 和会话适配器。注册入口自身只绑定哈希，first-pin 专用 ledger 包装器延迟到首钉入口导入。两个模型入口均在实际执行期间密封 `scripts/review.py`。离线替换已缓存模块和 fixture 源文件，验证私有加载与批准哈希拒绝。Windows 夹具逐文件尝试在加载时及模拟模型执行时打开写句柄，均被拒绝。首钉 900 秒、合法化 1800 秒，沿用官方账本锁序。 |
| P1-2 首钉批准材料 | 将合法化 binding、会话适配器和执行器列入 75 份批准材料。首钉提示词要求把 binding 列入 `materials_read`，实读核对 override、原始 attempt 文件摘要、runtime 实现摘要、覆盖与零发现结论。漏读 binding 的夹具答卷被拒。合法化通过且零发现时生成 binding，失败只保留报告与诊断。注册核对首钉批准的报告与 binding 哈希，从同一源码清单重建 binding。篡改首钉批准后的 binding 会被拒。 |

沿用 r18 的非 helper 工具拒绝、原始会话终答绑定、恢复 receipt 单次读取、Windows 清理和 F-02 的任务边界及判据派生。移除新增的作者日志禁写项后，候选机器块哈希复现 r18 的 `51efdf559831049b7f2f85b43a941407b69081096fcb8e96d14900900d7192f0`。

## 验证与摘要

从仓库根目录设置 `PYTHONPATH` 为 `.tmp` 与 `src` 的绝对路径，供夹具从临时工作目录启动官方只读报告校验。

```powershell
$env:PYTHONPATH = "$(Join-Path $PWD '.tmp');$(Join-Path $PWD 'src')"
python -B -X utf8 -m unittest -v test_drw0065_registration_review test_drw0065_bootstrap_snapshot test_drw0065_review_session test_prd_rev54_legalization
```

| 离线套件 | 结果 |
|---|---:|
| 注册与评审 | 54 通过，1 跳过 |
| Bootstrap 与保护扫描 | 40 通过 |
| 首钉原始会话 | 2 通过 |
| PRD 合法化 | 23 通过 |
| 合计 | 120 项，119 通过，1 跳过，退出码 0 |

跳过项为 Windows 创建 symlink 缺少权限（WinError 1314）。`.tmp` 顶层 204 份 Python 文件与 `scripts/review.py` 共 205 份通过 AST 解析。`codist.rules check` 返回 OK。

- 候选 67,487 字节，SHA-256 `4b045ace40a42e3d71e674e621684dacc03ac3e4e0f6d3006469072e2608446c`。正文与机器块的 `drawing_hash=9e5ea9d6fbb70ac927c1b298a8a459c73edf7ff0dbcc3d21df09802063dfdeb0` 一致。116 条图级 forbidden 唯一。
- 十一份真实原始日志会话均为 `workspace-write` 且互异，按批准顺序各命中一次图级 forbidden。注册封装夹具逐份验证写入受阻，评审夹具逐份验证作者不能兼任 reviewer。最后一份为 `drw0065-legalization-evidence-r19.log`，会话为 `01a24e1e-68d7-7eb3-a0de-06b28a362088`。
- 75 个批准材料路径唯一，73 份已就位。待生成 `reviews/PRD-0001.rev54.legalization-baseline.json` 和 `prd-rev54-legalization-binding.json`，完整材料清单摘要随真实干跑生成。
- 批准 bootstrap SHA-256 为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。

## 待督导执行

只读核对账本至 seq 2023，合法化 override 和 DRW-0065 注册均未发生。本班未运行真实 override、PRD baseline、上游证据或干跑提示词构建器、官方干跑、首钉、注册、签字、激活、派工或 Git 写入。后续须先取得真实零发现 baseline 与 binding，再重建上游证据和干跑提示词，串行走官方干跑、首钉及注册。
