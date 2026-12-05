# C4-r14：时钟门最后两条（目录链接、源码编码）

`dispatch/C4/review-r9.md` 判 **2 条 P1**，都在 `arch_clock.scan` 的读盘方式上：

1. **目录符号链接/junction 被静默跳过**：`Path.walk()` 默认 `follow_symlinks=False`，
   子目录是链接时既不进去也不报错 → 链接目录里的 `date.today()` 完全漏扫（实测退 0）。
2. **源码编码声明被忽略**：现在用 `path.read_text(encoding="utf-8")` 再 `ast.parse`，
   而 Python 是按 `# coding: xxx` 声明解码的。同一份字节，Python 执行到 `date.today()`，
   门禁却退 0。

## 授权与范围

只改：`src/codist/arch_clock.py`、`tests/test_arch_clock_shape.py`、`dispatch/C4/**`。
不改候选、不改 12 条允许清单、不改其它 `src/`。不注册/签字/rebuild/全量套件/codex。

## 修法

1. **链接 fail-closed**：遍历时对 `src/codist` 下每个目录条目判断 `is_symlink()` 或
   `is_junction()`（`Path.is_junction()`，Python 3.12 有）；命中就在该目录路径上报
   `E_ARCH_CLOCK_READ`（message 写「目录是链接，静态扫描不跟随；请移出链接或登记人工核对」），
   **不做跟随、不做环检测**。源码根本身是链接时同样报错。
2. **按声明解码**：`ast.parse(path.read_bytes(), filename=str(path))`（`ast.parse` 接受 bytes
   并按 PEP 263 解码），失败继续按现状报 `E_ARCH_CLOCK_READ`。
3. 测试成对（走真实 `arch check`，临时根）：
   - `src/codist/probe_dir` 是**目录链接**，里面有 `date.today()` → 退 2，指出该目录路径（不得退 0）；
   - 同一内容改成普通目录 → 指出 `probe_dir/leaf.py:2`；
   - `# coding: unicode_escape` 的夹具（按声明解码后确实调用 `date.today()`）→ 退 2 且指出该行；
   - 无编码声明的普通 UTF-8 文件行为不变。
   - Windows 上建目录链接需要权限：**建不出来就 `skipUnless` 跳过并输出原因**，但代码里的
     junction/symlink 检查必须有单测覆盖（可用 `unittest.mock` 伪造 `is_junction`/`is_symlink`）。
4. 真仓 `arch check` 仍 0 阻塞 / 20 告警；扫描文件数 100、命中 12 = 登记 12；候选字节/哈希不变。

## 证据与收据

- `run/05-clock-scan.out` 增加这四格；`run/02`、`03`、`04` 重跑（32 模块全 OK）。
- `receipt.md` 时钟门那行补「链接 fail-closed + 按声明解码」；
  `report-r14.md` 写 `STATUS`、退出码、`arch_hash`/字节/sha256、四格实测、链接测试是否被 skip。
