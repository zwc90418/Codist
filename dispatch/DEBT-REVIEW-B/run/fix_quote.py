from pathlib import Path

p = Path("dispatch/DEBT-REVIEW-B/run/make_prompts.py")
text = p.read_text(encoding="utf-8")
bad = '    anchors = "\\n".join(f"  - `reqdiscuss/{a}`" for a in info["anchors\'])'
# rebuild the exact bad line from the file itself to avoid quote mismatch
lines = text.splitlines()
for index, line in enumerate(lines):
    if line.strip().startswith('anchors = "\\n".join('):
        lines[index] = '    anchors = "\\n".join(f"  - `reqdiscuss/{a}`" for a in info.get("anchors", []))'
        print("fixed line", index + 1, "->", lines[index])
p.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
