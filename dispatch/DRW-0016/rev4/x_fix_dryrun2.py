import pathlib
p=pathlib.Path("dispatch/DRW-0016/dry-run.md")
t=p.read_text(encoding="utf-8")
old="`drawing check` 只认文件级覆盖；类是否存在靠 unittest 运行与 M6 逐 case 收口。已在 §5 与收据残留写明"
new="`drawing check` 只认文件级覆盖；类是否存在靠 unittest 运行与 M6 逐 case 收口。§5 已写明；注册收据与施工轮的逐 case 收据随后据实记录"
assert t.count(old)==1, t.count(old)
p.write_text(t.replace(old,new),encoding="utf-8")
print("dry-run row 11 updated")
