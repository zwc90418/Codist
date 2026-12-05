import pathlib
p=pathlib.Path("dispatch/DRW-0016/dry-run.md")
t=p.read_text(encoding="utf-8")
old_prefix="56af4d14"
old_full="56af4d14f2a7207776f06a2afddbbe0e244478d17ce147a1645eec9ac95e0b20"
new_prefix="e1961339"
new_full="e1961339956fd001e502984574cc81e1a7c0f803278af1520abe55141f7b3017"
print(t.count(old_prefix), t.count(old_full))
t=t.replace(old_full,new_full).replace(old_prefix,new_prefix)
p.write_text(t,encoding="utf-8")
print("updated")
