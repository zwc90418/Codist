import json
import sys

sys.path.insert(0, "src")
from codist.drawing import read_document  # noqa: E402

block, prose = read_document("drawings/DRW-0002.md")

out = []
out.append(f"revision={block['revision']} schema={block['schema']} milestone={block['milestone']}")
out.append(f"prd={block.get('prd')}")
out.append(f"arch={block.get('architecture', {}).get('arch')}")
out.append(f"confirmation={block.get('confirmation')}")
out.append(f"scope={block.get('scope')}")
out.append("keys=" + ",".join(sorted(block)))
out.append("arch.keys=" + ",".join(sorted(block["architecture"])))
for t in block["tasks"]:
    out.append("")
    out.append("=" * 100)
    out.append(
        f"TASK {t.get('task_id')} kind={t.get('kind')} depends={t.get('depends_on')} "
        f"entry={t.get('entry')} traces={t.get('traces')}"
    )
    out.append(f"touches={t.get('touches')}")
    out.append(f"decl_keys={list(t.get('declarations', {}))}")
    for d in t.get("deliverables", []):
        out.append(f"  DEL {json.dumps(d, ensure_ascii=False)}")
    for i, s in enumerate(t.get("steps", [])):
        run = s.get("run", {})
        out.append(
            f"  STEP[{i}] n={s.get('n')} run_id={run.get('id')} exit={run.get('expect_exit')} "
            f"intent={s.get('intent')!r}"
        )
        out.append(f"    cmd={run.get('cmd')}")
        for k in ("do", "expect", "action", "setup", "cwd", "skip_reason", "why"):
            if k in s:
                out.append(f"    {k}={s.get(k)!r}")
        extra = sorted(set(s) - {"n", "do", "intent", "expect", "action", "run", "setup", "cwd"})
        if extra:
            out.append(f"    extra={ {k: s[k] for k in extra} }")
    out.append(f"  done_when={json.dumps(t.get('done_when'), ensure_ascii=False)}")
    dec = t.get("declarations", {})
    for key in dec:
        out.append(f"  DECL.{key}={json.dumps(dec[key], ensure_ascii=False)}")

out.append("")
out.append("=" * 100)
out.append("ENTRYPOINTS")
for e in block["architecture"].get("entrypoints", []):
    out.append(json.dumps(e, ensure_ascii=False))
out.append("")
out.append("MODULES")
for m in block["architecture"].get("modules", []):
    out.append(json.dumps(m, ensure_ascii=False))
out.append("")
out.append("LAYERS")
for layer in block["architecture"].get("layers", []):
    out.append(json.dumps(layer, ensure_ascii=False))
out.append("")
out.append("WIRING")
for i, w in enumerate(block["architecture"].get("wiring", [])):
    out.append(f"[{i}] " + json.dumps(w, ensure_ascii=False))
out.append("")
out.append("forbidden_edges=" + json.dumps(block["architecture"].get("forbidden_edges"), ensure_ascii=False))
out.append("ceilings=" + json.dumps(block["architecture"].get("ceilings"), ensure_ascii=False))

with open("dispatch/A1-DRW-0002/tools/dump.txt", "w", encoding="utf-8") as fh:
    fh.write("\n".join(out))
print("lines", len(out))
