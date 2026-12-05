from pathlib import Path

path = Path(r"F:\codist\docs\HANDOFF-C10.md")
text = path.read_text(encoding="utf-8")
pairs = [
    (r"C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe", "{python}"),
    (r"F:\codist", "<仓库根>"),
]
for old, new in pairs:
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="\n")
print("done")
