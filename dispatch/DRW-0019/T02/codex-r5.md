```text
P0: 0
P1: 1
P2: 1
P3: 0
verdict: fail
```

- **P1 — [review_channel.py:267](/F:/codist/src/codist/review_channel.py:267)：POSIX 租约未绑定已验证的目录身份。** `_bind_directory` 后，若目录临时换成外部目录的符号链接，`os.open` 会跟随链接取得外部 fd；随后恢复原目录，写前、写后的路径检查均可通过，但 `dir_fd` 创建仍落到外部目录。违反 T02 写入边界及 R20。r4 的 Windows 替换窗口已受租约保护，新增 POSIX 分支仍有缺口。**最小修法：**打开目录时禁止跟随链接，并用 `os.fstat(fd)` 核对绑定的 `(st_dev, st_ino)`；补“打开租约期间替换再恢复、外部目录零新增”的回归。

- **P2 — [review_channel.py:1303](/F:/codist/src/codist/review_channel.py:1303)：配置身份在选择最新失败记录时再次丢失。** 派发 ID 已包含配置摘要，但 `latest` 的键没有 `config_sha256`。配置 A、B 的失败记录若使用同一注入时点，1311 行按文件名遍历顺序决定胜者；当已派发的 A 排在后面时，B 被覆盖，到期仍返回 `due=[]`。违反 AC-28 及 R7；r4 的 ID 重用已修，但新配置漏派尚未完全关闭。现有回归推进了时钟，未覆盖此情况。**最小修法：**按配置身份分别选择失败链最新记录，补相同 `at`、旧配置已派发及两种文件排序的回归；无需修改 `review.py`。