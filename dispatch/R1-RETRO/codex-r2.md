VERDICT: pass
P0=0 P1=0 P2=0 P3=0

r1 三条 P2 均已修复，本次静态复审未发现新增回归：

- `bytes_len=0` 被拒绝；工作稿身份不符、revision 缺失、非法或更低均返回 `unconsumed`。
- `superseded` 保留块哈希、记录 rev、coverage 和凭据形状校验，不用当前工作稿字节反推历史字节；`verified` 仍拒绝字节不符。
- 新增负例及四出口一致性断言有效，四个出口共用补审判定逻辑。

两条已知哈希数据阻塞仍应保持 `unconsumed`，不计代码 finding。所引 `blocked.md` 当前未找到，但现有 check、list 和哈希对照证据一致。

仅阅读代码与已有证据；未运行测试、未改文件、未操作 Git。