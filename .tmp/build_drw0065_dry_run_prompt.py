"""Build a compact official DRW-0065 dry-run prompt with read-only material loading."""

from __future__ import annotations

import hashlib
import json

import register_drw0065 as REG
import run_agy_review_evidence as carbon

ROOT = REG.ROOT
OUT = ROOT / REG.DRY_RUN_PROMPT


def build_prompt(block: dict, manifest: list[dict]) -> bytes:
    answer = REG.dry_run._report('{"gaps":[]}', block)
    answer["materials_read"] = [row["path"] for row in manifest]
    answer_example = json.dumps(answer, ensure_ascii=False, indent=2)
    author_count = len(REG.AUTHOR_LOGS)
    author_logs = "\n".join(f"- `{path}`" for path in REG.AUTHOR_LOGS)
    carbon_contract = f"""核对第九轮 F1–F3 的修复及第二十三轮 Carbon 协议。PRD 合法化 baseline 和首钉均由共享宿主以 agy `{carbon.MODEL}` 启动。
PRD baseline 外层 {REG.PRD_BASELINE_BUDGET_S} 秒，首钉外层 {REG.REVIEW_BUDGET_S} 秒，覆盖材料轮、{carbon.PART_COUNT} 个评审部分和宿主重放。Windows Job 在恢复执行器前覆盖进程树，超时终止与收尾有界且不会发布报告或绑定。
批准材料原字节写入 input.ndjson 分块 stdin，每条消息内容上限 {carbon.MAX_MESSAGE_BYTES:,} UTF-8 字节。每次会话有唯一 init，每条 stdin 消息对应唯一 SUCCESS result，全程零工具调用。
核对同一 conversation、完整 argv、CLI promptLength=0、逐条 stdin 发送记录、plan/terminal sandbox/always-proceed、各块 request_hash 以及绑定全部前序消息摘要的逐部分 request_hash。各部分严格限定注册 PRD 派生的键集、part_index、materials_read 与字段，最终元数据只在第 {carbon.PART_COUNT} 部分。宿主按部分顺序确定性合并 answer.json。
九件 attempt 原件依次为 {', '.join(carbon.ATTEMPT_FILES)}。重放核对 terminal.jsonl、{carbon.REVIEW_PARTS_FILE}、各 structured_output 摘要及正式合并答卷摘要。
重放时逐字节核对 stdin 及宿主生成的行号补充视图 `{carbon.LINE_COUNTS_PATH}`、`{carbon.DEFINITION_LINES_PATH}`，并核对三个干跑补充文件原字节和摘要。
首钉答卷须有 rev54 全量逐项判断、独立四问和 AC-238 判级，宿主从原始 stream 取得会话独立性证据。
V3 执行基线 §3 所记的首钉预算属于历史进度。现行预算与协议见候选 §2。"""
    prompt = """你是独立只读代码 worker。请对 drawings/DRW-0065.md 做注册前干跑：核对真实 PRD/ARCH pin、上游注册事实、scope、任务/步骤、AC-238 c1-c5 覆盖、红绿配对与收据形状、写集与禁写集、依赖、自移交、首钉评审字节绑定和关图停点。不得修改任何文件，不得运行测试，不得注册或派工。

当前工作目录就是仓库根。下列材料是强制通读文件及授权、交接、冻结裁决、上游证据和官方契约。禁止写入、重定向、格式化、测试、注册、派工或 Git 写操作。若某项无法读取，在 gaps 中明确报告。
""" + REG.READ_INSTRUCTIONS + """

本次官方干跑使用 agy `gemini-4-neon-high`、3600 秒预算和上文 8192 原始字节上限的只读 helper。8 KiB 只读探针的首段回执已通过宿主校验，正式调用须覆盖全部材料，并保留官方零写入检查和候选绑定。agy 进程退出失败、终态、CLI 模式、答卷或实读回执校验失败时，宿主以唯一文件名在仓外 OS TEMP 保留当次原始 stream-json，向 stderr 输出保存路径和字节数。日志仅由宿主保留，仓库内无失败日志落盘。

授权文件原有的单处损坏字节已恢复为 `effort high`。宿主先按原材料字节校验回执 JSON、区间、总长度和 SHA-256，并要求区间完整覆盖原材料。比对 agy 工具输出正文时，按既有 CRLF 换行处理，对两侧每行先移除完整的 ESC 起始 ANSI 序列（含 CSI、OSC、DCS、PM、APC 和 `ESC f` 等两字节序列），再移除剩余的 C0 控制字符（保留 TAB、LF、CR）和 DEL。规范化后每行须完全相等，任意可见文字增删或行变化均拒绝。Codex 正文比对沿用原规则。请原样调用 helper，直接使用其原始回执。

保护扫描必须区分身份：官方 worker 的 _protected/_snapshot 由宿主督导 Python 在启动模型前执行。请完整阅读 dispatch/DRW-0065/protected-scan-host.json、worker.py 与图纸“保护扫描身份”段，核对宿主证据、调用顺序和 bootstrap 前复核要求。历史 Codex 只读沙箱的 DACL 差异另有记录。快照包装器须保持批准 bootstrap 字节不变，并在锁内固定 DRW-0064 rev3 原活动 pin；override 重试只允许物理头窄窗口。

核对宿主扫描的原始字节、显式零错误、路径集合与指纹映射，以及 override 后跨进程重试的锁内复核。核对候选全文、材料清单、答卷与正式干跑记录的绑定逻辑。候选绑定 sidecar 由宿主在本次官方干跑成功返回且 gaps=[] 后落盘，本轮只读执行期间不应产生该文件。

""" + carbon_contract + """

核对第十轮 F1/F2、第十三轮宿主修复、第十四至十五轮终端可见文本比对、第十八至十九轮合法化审计修复与本轮作者链。批准材料须包含合法化报告、合法化 binding、Carbon 原始 stream 证据宿主与运行时源码。按以下顺序核对 """ + str(author_count) + """ 份原始作者日志，其顺序须与评审绑定、注册封装和图级禁写集一致。各 workspace-write 会话均须非空、彼此互异且与只读评审不同。当前候选仍待正式干跑结果和候选绑定。

""" + author_logs + """

首钉报告按实际路径和 reviews 父目录密封，从锁外官方 CLI 读取一直覆盖到锁内输入复核和绑定发布。核对释封后身份与原字节复核，以及失败清理在封装范围之外执行。

bootstrap 窄窗口须分别核对官方 HEAD 的 segment/last_seq/last_hash 与物理尾，以及首次扫描 `ledger/current.jsonl` 的原始指纹与唯一授权 override 规范单行追加的字节证明。检查物理段均有保护指纹，轮转新增的唯一归档由保护路径差集与官方 `_segments()` 清单交集识别，按官方段序将该归档与 current 交给 `matches_append_bytes`。核对其余保护路径和指纹逐项相等，最多允许新增该归档与必要目录。核对离线证据中扫描前已有归档时的三例：一次轮转通过，两次轮转拒绝，两份指纹表都漏掉既有归档时拒绝。锁外验链、采集身份、运行官方评审检查，锁内复核 HEAD/物理尾和绑定。核对 D-09、W-02、C-06/C-10/C-17 的两种真实 CLI 提前拒绝子例及退出码、stderr 首行和既有 stdout。核对 X-07/X-08/X-09 各自的收据边界。修复 V3 合法化基线向 main 创建 GitHub PR 后即停，未来 T01 施工仍待独立推进。

T01 的 task_boundaries 与 criteria_map 只取自候选机器块。逐字段沿用下方机器派生值。基线 PR、PRD 合法化与首钉评审及密封、宿主保护扫描、bootstrap 及重试、督导派发或关图均为阶段门，禁止写入 T01 边界或判据。阶段门有问题时只在 gaps 中报告，并注明对应阶段。

仅输出一个合法 JSON 对象，不要 Markdown 围栏：
""" + answer_example + """
materials_read 必须与下方清单的 path 值逐路径精确一致。沿用上面的完整路径数组，每份恰一次，保留原拼写、大小写和斜杠，不加别名、绝对路径或额外路径。原始字节区间及哈希由宿主核验。gaps 必须列出所有未解决缺口；没有则为空数组。未来步骤按图纸顺序审查，指出无法按顺序成立的缺口。

""" + REG.prompt_manifest(manifest)
    return prompt.encode("utf-8")


def main() -> int:
    candidate_raw = (ROOT / REG.CANDIDATE_PATH).read_bytes()
    block, findings = REG.drawing.parse_document_bytes(candidate_raw)
    if block is None or findings:
        raise REG.RegistrationError("E_CANDIDATE_PARSE", "candidate does not parse")
    manifest = REG.approved_manifest(ROOT, candidate_raw=candidate_raw)
    raw = build_prompt(block, manifest)
    REG.check_prompt_manifest(raw, manifest)
    OUT.write_bytes(raw)
    print(json.dumps({"path": OUT.relative_to(ROOT).as_posix(), "bytes_len": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "materials": len(manifest)}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
