import pathlib,json
p=pathlib.Path("dispatch/DRW-0016/dry-run.md")
t=p.read_text(encoding="utf-8")
import re
old_full=re.search(r"全值 `([0-9a-f]{64})`",t).group(1)
old_prefix=re.search(r"前 8 位 \*\*`([0-9a-f]{8})`",t).group(1)
new_full="17433b5f00a88fb1d331c3b0abe482ce83f82ee2aad081f5de5e41e74238423c"
new_prefix=new_full[:8]
t=t.replace(old_full,new_full).replace(old_prefix,new_prefix)
p.write_text(t,encoding="utf-8")
print("bound",new_prefix)
