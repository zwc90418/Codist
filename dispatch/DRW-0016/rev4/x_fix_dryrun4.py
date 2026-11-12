import pathlib
p=pathlib.Path("dispatch/DRW-0016/dry-run.md")
t=p.read_text(encoding="utf-8")
rev3_old="本记录绑定 **rev3** 与 `drawing_hash` 前 8 位 **`17433b5f`**（全值 `17433b5f00a88fb1d331c3b0abe482ce83f82ee2aad081f5de5e41e74238423c`）。"
rev3_new="本记录绑定 **rev3** 与 `drawing_hash` 前 8 位 **`32c48592`**（全值 `32c4859231b8cef36dd0f9d5b84ca9a0a5a426afcd4c177589b0b623546d3447`）。"
rev4_old="绑定 **rev4** 与 `drawing_hash` 前 8 位 **`e1961339`**（全值 `e1961339956fd001e502984574cc81e1a7c0f803278af1520abe55141f7b3017`）。"
rev4_new="绑定 **rev4** 与 `drawing_hash` 前 8 位 **`17433b5f`**（全值 `17433b5f00a88fb1d331c3b0abe482ce83f82ee2aad081f5de5e41e74238423c`）。"
assert t.count(rev3_old)==1, ("rev3",t.count(rev3_old))
assert t.count(rev4_old)==1, ("rev4",t.count(rev4_old))
t=t.replace(rev3_old,rev3_new).replace(rev4_old,rev4_new)
p.write_text(t,encoding="utf-8")
print("dry-run bindings fixed")
