# 评审任务：C8-B r4 复审（只看 P2-1/P3-1 是否关掉 + 有没有新 P0/P1）

先读 `dispatch/C8-B/codex-r1.md` 与 `report-r4.md`。只读；可跑单个测试模块；不跑全量。

本轮：把 `test_target_resolver`、`read_document` 从 `drawing_audit`(service) 搬到新 io 模块 `drawing_readers`；恢复 `drawing` 的 5 个兼容符号（`parse_document`/`TargetFile`/`TargetResolver`/`strings`/`unreachable_acs`）按对象重导出。

## 请只回答

1. P2-1 是否关掉：`drawing_audit` 里是否真的没有任何磁盘读取/目录枚举；`drawing_readers` 里是否只有事实读取、没有 finding 判定；`drawing_parse` 承接的解码是否改变了非法 UTF-8 的原错误码（`E_BLOCK_NOT_JSON`）。
2. P3-1 是否关掉：五个符号 `is` 同一对象；`from codist.drawing import ...` 五个都可用。
3. 有没有**新**的 P0/P1：搬动 `read_document`/`test_target_resolver` 后，`drawing check`/`audit`/`close` 的判定顺序或错误路径是否变化（例如原来「先解析再枚举」现在颠倒导致错误码不同）；`drawing_readers`(io) 是否 import 了 service/cli 模块（那是新越层）。
4. `arch check` 现在的 error 构成（应为「未归层」类 + 1 条 PRD pin），允许清单只少了 7 行，棘轮无增长。

P2/P3 合并成 ≤5 行，不再逐条展开。最后一行 `REVIEW: pass` 或 `REVIEW: blocked`（只有 P0/P1 才 blocked）。
