"""一次性诊断：直接跑一次 codex 探针，打印 ExecResult 全字段与输出文件内容。

只读、只探针，不改任何状态；用于判断 18:17 之后 15/15 探针失败是提示词矛盾还是通道真的坏了。
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import channel_adapter as ca  # noqa: E402


def main() -> int:
    cfg = json.loads(Path(".codist/agents.json").read_text(encoding="utf-8"))
    group = dict(cfg["review"][0])
    print("group:", json.dumps({k: group[k] for k in ("channel", "provider", "model", "effort")}, ensure_ascii=False))
    print("probe_prompt:", ca._PROBE_PROMPT)
    adapter = ca.ChannelAdapter(live_probe=True)
    with tempfile.TemporaryDirectory(prefix="probe-diag-") as d:
        req = ca.ExecRequest("probe-diag-1", ca._PROBE_PROMPT, Path(d), read_only=True)
        res = adapter.execute(group | {"project": str(Path(".").resolve()), "timeout_s": 120}, req)
        print("ok:", res.ok, "| terminal:", res.terminal, "| error:", res.error, "| exit:", res.exit_code)
        print("session_terminal:", getattr(res, "session_terminal", None), "| receipt_hash:", getattr(res, "receipt_hash", ""))
        lm = getattr(res, "last_message", None)
        print("last_message:", (lm[:400] if isinstance(lm, (bytes, str)) else lm))
        out = next(iter(Path(d).rglob("output.json")), None)
        if out is not None:
            print("output.json bytes:", out.read_bytes()[:800])
        for name in ("stdout.log", "stderr.log"):
            p = next(iter(Path(d).rglob(name)), None)
            if p is not None:
                print(name, ":", p.read_bytes()[:800])
        print("files:", [str(p.relative_to(d)) for p in Path(d).rglob("*")])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
