from pathlib import Path

md = Path("drawings/DRW-0014.md")
text = md.read_text(encoding="utf-8")
marker = "```codist-drawing"
i = text.index(marker)
prose = Path("dispatch/A1-DRW-0014/run/prose.md").read_text(encoding="utf-8")
md.write_text(prose + text[i:], encoding="utf-8", newline="\n")
print("bytes", md.stat().st_size)
