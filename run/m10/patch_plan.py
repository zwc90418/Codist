from pathlib import Path

p = Path("run/m10/plan_rev32.py")
t = p.read_text(encoding="utf-8")
t = t.replace('        "scope": ', '        "_scope": ')
t = t.replace('"target": 16,', '"target": 15,')
t = t.replace('"derived_count": 16,', '"derived_count": 15,')
t = t.replace("227 条 AC / 16 个里程碑", "227 条 AC / 15 个里程碑")
t = t.replace("与 16 个里程碑对齐", "与 15 个里程碑对齐")
t = t.replace("`target_count=13` 改为 `16`", "`target_count=13` 改为 `15`")
t = t.replace(
    '{"id": key, **{f: value for f, value in spec.items()}}',
    '{k: v for k, v in {"id": key, **spec}.items() if not k.startswith("_")}',
)
t = t.replace("len(block[\"milestones\"]), \"个里程碑\"", "len(block[\"milestones\"]), \"个里程碑\"")
p.write_text(t, encoding="utf-8", newline="\n")
print("patched")
