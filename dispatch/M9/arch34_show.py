"""Show the trailing part of the ARCH machine block (read-only)."""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8")
text = io.open("arch/ARCH-0001.md", encoding="utf-8").read()
fence = "`" * 3
i = text.index(fence + "codist-arch")
j = text.index('"confirmation"', i)
print(text[j - 60 : j + 900])
