# .tmp-secret.txt 删除记录（P2）

- 位置：仓库根 `.tmp-secret.txt`，43 字节，形态为 base64 的 32 字节密钥（按 DSH `browser-session` 密钥副本处理）。
- 跟踪状态：**从未被 git 跟踪**（`.gitignore:10` 的 `.tmp-*` 覆盖；`git log --all` 无记录）。
- 处置：2026-10-23 21:50 +08:00 从工作树删除；不含密钥内容。
- 后续：若该密钥仍可用，operator 在 DSH 侧重新签发一次（旧密钥作废）；本文件只证明"文件已删、历史里没有过"。
