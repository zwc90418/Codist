STATUS: done

- **失败数**：0。全量 `py -m unittest discover -s tests -t .` → **2497 tests OK**（基线 2494 + A2 新增 3 条）。
- **A1 成立**：`tests.test_review_record` 由修复前 1 failed / 14 转为 **14 OK**；rev17 临时根改为按图自身 `prd.rev <= 17` 过滤（不再维护文件名列表），`machine.failed=0`、`passed=8`、`pending=[]`。未动 evaluate/drawings/prd/ledger/REVIEW-DEBT，未放宽 `assertEqual(..., 0)`。
- **A2 成立**：`REF_TOKEN` 与 manual `AC_ID_PATTERN` 改为复用 `prd_schema` 的 REQ/AC 模式串（2–3 位）；`AC-101`/`REQ-100`/`DEC-16` 可解析，`AC-1`/`AC-1234`/`AC-abc` 仍拒，`AC-800` 仍因不在 scope 判悬空；解析判据本身未动。新增 3 条 case，且已用 monkeypatch 验证回退/放宽正则会红。
- **A3 成立**：`skills/codist-flow/SKILL.md:143` 已如实写成 `full` 校验结构、签名、六项检查器与注册门，**不执行证据命令**；证据执行与逐 case 留痕属于收口。
- **证据命令**：前四条均 exit 0（drawing check 输出 `pass`，本机需 `PYTHONPATH=src`，因未安装包）；全量 exit 0。
- **自评审最终**：`codex-r2.md` **PASS**；**P0/P1/P2/P3 均无**。r1 的 P2（反例无法区分正则退化）已修；r1 的 P1（`decision.py` 仍 `DEC-\d{2}`）按任务边界不采纳（会判红既有 `DEC-001` 契约测试，且三位 DEC 仍必须解析到真实 decision），r2 确认。
- 未 `git commit`。收据见 `receipt.md`。
