"""One-off read-only investigation dispatch over the agy channel (runtime helper, not repo source)."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "src"))
from codist import channel_adapter as ca  # noqa: E402

base = Path(__file__).resolve().parent
prompt = (base / "prompt.txt").read_text(encoding="utf-8")
group = {"channel": "agy", "provider": "google", "model": "gemini-4-carbon", "effort": "high",
         "project": str(root), "timeout_s": 1500, "priority": 2}
result = ca.execute(group, ca.ExecRequest(request_id="T01-R6-INV-20261127-0040", prompt=prompt,
                                          log_dir=base, read_only=True))
(base / "result.json").write_text(json.dumps({
    "ok": result.ok, "terminal": result.terminal, "error": result.error, "exit_code": result.exit_code,
    "session_terminal": result.session_terminal, "receipt_hash": result.receipt_hash,
    "stdout": str(result.stdout), "stderr": str(result.stderr)}, ensure_ascii=False, indent=1), encoding="utf-8")
if result.last_message:
    (base / "result.md").write_bytes(result.last_message)
print(f"ok={result.ok} terminal={result.terminal} error={result.error!r} last_message={len(result.last_message or b'')}B")
sys.exit(0 if result.ok else 2)
