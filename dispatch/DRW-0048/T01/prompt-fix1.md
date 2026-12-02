# 紧急修复：`worker._protected` 被不可读的 `run/` 临时目录卡死派工

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。本班职责：修 `src/codist/worker.py` 的受保护路径扫描，让它在遇到 **`run/` 下 ACL 不可读的 sandbox 临时目录**时不拒派，同时保持对真正受保护树的 fail-closed。**不改图纸、账本、评审、PRD、ARCH、计划、队列，不写 Git。**

## 现场（已复现，可直接验）

- 常驻督导第 3 个 tick 被拒：`run/supervisor/wake_packet.json` 的 `reason` 是两个 `WinError 5` 路径：
  - `run/t05-tmp-fa24038f/tmpssbavykk`
  - `run/workers/fa24038f6e434504b89c216b534b7cae/gate-temp/tmpa859i3dr`
  两者 owner 是 `cuiqiyu\CodexSandboxOff`，当前用户非管理员、无权限改 ACL 或删除。
- 只读复现（本机必现）：
  ```bat
  py -X utf8 -c "from pathlib import Path; from codist import worker; p,e=worker._protected(Path('.').resolve(), []); print(len(p)); print({str(k):v for k,v in e.items()})"
  ```
  当前输出 `282` 条路径 + **2 条错误**。
- 根因：`src/codist/worker.py:_protected` 用 `os.walk(root, followlinks=False, onerror=walk_error)` 走**整个仓库根**，`walk_error` 把任意 `OSError` 记进 `errors`；上层把非空 `errors` 映射成 `BLOCK_WORKER_DENYLIST` 并拒绝派工。`run/` 是运行时目录（sandbox 每次运行都可能留下不可读临时目录），不属于受保护事实源。

## 要做的事

1. **`src/codist/worker.py`**：让 `_protected` 的扫描**不进入 `run/` 子树**，或等价地：只忽略「路径在 `root/run` 之下」的 `walk_error`。两种做法都行，但要满足：
   - `run/` 下的任何 `OSError`（拒绝访问、消失、链接等）**不再进入** `errors`；
   - `ledger/`、`reviews/`、`dispatch/`、`drawings/`、`arch/`、`prd/` 等其余位置的可读性错误**仍必须**进入 `errors`（fail-closed 不能放宽）；
   - 不改变 `paths` 的内容（受保护对象清单与之前逐条相同）；
   - 不改函数签名、不改调用方。
2. **`tests/test_m10_preflight.py`**（T04 声明新建的测试文件，你的写集包含它）：新增两条离线用例。
   - 用例 A：模拟 `run/` 下的 `OSError`（monkeypatch `worker.os.walk`，对 `root/run/...` 触发 `onerror`）→ `_protected` 的 `errors` 为空、`paths` 与正常扫描一致；并在真实仓库上跑一次 `worker._protected(Path('.').resolve(), [])`，断言 `errors == {}` 且 `paths` 非空（这条是本修复的生产证据）。
   - 用例 B：模拟 `ledger/`（或 `dispatch/`）下的 `OSError` → `errors` **非空**且能定位到该路径（证明没有把 fail-closed 放宽）。
   - 二者都必须离线、确定性、不读墙钟、不依赖那两个真实目录是否存在。
3. **不要**顺手改 `worker.py` 的其他行为（选组、探通道、TEMP、`--dispatch-target` 属 T04 正式施工，不在本轮）。

## 写集（只许这些）

- `src/codist/worker.py`
- `tests/test_m10_preflight.py`

## 证据（全部要跑，退出码写进 `dispatch/DRW-0048/T01/run/run-fix1-*.out`）

```bat
py -X utf8 -m unittest tests.test_m10_preflight -v
py -X utf8 -m unittest tests.test_worker_contract -v
py -X utf8 -c "from pathlib import Path; from codist import worker; p,e=worker._protected(Path('.').resolve(), []); print(len(p)); print({str(k):v for k,v in e.items()})"
git status --porcelain -- src/codist/worker.py tests/test_m10_preflight.py
```

最后一条命令的输出必须只剩 2 个目标路径，且 `_protected` 的 `errors` 为空、`paths` 仍是 282 条。

## 回执

写 `dispatch/DRW-0048/T01/worker-denylist-fix.md`（**不要**写 `report.md`）：改了哪几行（`file:line`）、两条用例的断言、四条证据命令的退出码、以及「为什么这不是放宽 fail-closed」的一段说明。写完即收尾。
