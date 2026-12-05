"""把 T04 的裁定九摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定九（先读 dispatch/DRW-0024/T04/ruling-9.md）

1. **支持面**：Windows NTFS、Linux ext4/xfs/btrfs/tmpfs、macOS APFS——判据是**启动时探测**
   （同目录临时文件 → `os.link` 到目标 → 读 `st_nlink` → 清理，三步任一不成立即不支持）；
   网络共享、FAT/exFAT、不保证硬链接语义的 overlay **明确不支持**。
2. **原语不可用 → 直接拒绝**：`E_CAPABILITY`（`/publish`），写清失败点与 fix；**禁止**降级 copy+rename、
   禁止"尽力而为"、禁止重试到超时。
3. **已可见 = 已提交，不许回滚**：回滚只允许发生在正式 JSON 可见**之前**；可见之后不许删/替换那份报告，
   只能返回非 0 并显式标记不一致，或成功返回。
4. **`run` 返回 0 前必须自检**：读回已发布报告核字节、断言无残留临时文件/硬链接、断言 `reviews/` 无半成品；
   任一不成立即返回非 0。
5. 补发布边界回归（提交点前/后、残留、原语不可用各一条），自评审 **0 P1**；其余签收条件不变。
"""

prompt = Path("dispatch/DRW-0024/T04/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定九" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
