# 双机交接（codist）

> 更新时间：2026-10-20。当前分支 `main`；交接前最后一个功能提交是 `f9292ea`（PRD rev2 + 图纸 rev2）。
> 本文只写“换机后怎么继续”。历史设计见 `docs/HANDOFF.md`；那份文档含旧机器路径，只读，不要当运行说明。

## 0. 一分钟接续

```text
git clone git@github.com:zwc90418/Codist.git   # SSH；HTTPS 地址见 github.com/zwc90418/Codist
cd Codist
{python} -m pip install -e .
{python} -m unittest discover -s tests -t .
{python} -m codist.prd check prd/PRD-0001.md
{python} -m codist.drawing check drawings/DRW-0001.md
```

预期：

- 测试 `Ran 142 tests ... OK`；
- `prd check` 输出 `[]`，exit 0；
- `drawing check` 输出 `pass`，exit 0。

`{python}` 换成新机器上真实的 Python ≥3.12 解释器。当前仓库没有 `bin/codist` 启动器，`CODIST_PYTHON` 也还没实现，所以不要假定裸 `python` 一定可用；不行就用 `PYTHONPATH=src` 代替 `pip install -e .`。

## 1. 当前权威状态

| 对象 | 值 |
|---|---|
| PRD | `PRD-0001` rev2，`prd_hash = 904ce30519d2c9c1dba9744056c0b1fa318337211b996f1ab951daa3c40ff9f2` |
| 图纸 | `DRW-0001` rev2，`drawing_hash = c5f0978410468196b5a93f1b34e18a1a39f1dfbaf86d7837e49f09ad60229cfd` |
| PRD registry | 2 条：rev1、rev2 |
| 图纸 registry | 2 条：rev1、rev2 |
| 账本 | 4 条事件：PRD rev1 → 图纸 rev1 → PRD rev2 → 图纸 rev2 |
| 测试 | 142 个离线测试 |

不要用旧机器的缓存覆盖这些状态：`ledger/HEAD.json`、`ledger/snapshot.json`、`ledger/*.lock` 都是忽略文件，缺失按冷启动重建。

## 2. 换机后的第一批检查

```text
git status --short          # 应为空
git log --oneline -3
{python} -m unittest discover -s tests -t .
{python} -m codist.ledger verify --full   # 当前尚未实现，失败属已知缺口
```

第三行必须全绿；第四行如果报“未实现/未知命令”，不是环境坏了，是 M1 的账本 CLI 还没写（见 §6）。

再确认两个真值源：

```text
{python} -m codist.prd check prd/PRD-0001.md
{python} -m codist.drawing check drawings/DRW-0001.md
```

两者都通过，才说明 clone 没有缺文件、PRD/registry/账本/产物四方一致。

## 3. 两台机器的写规则

1. **同一时刻只让一台机器写账本**。`ledger/.lock` 是单机文件锁，不是跨机锁；两台同时 `register`/`drawing check` 会各写各的。
2. **写前先 `git pull --ff-only`，写后立即 push**。不要 force push，不要 rebase 已推送的账本事件。
3. **不要手改派生物**：`prd/*.rev*.json`、`drawings/*.rev*.json`、`prd/REGISTRY.json`、`drawings/REGISTRY.json` 由校验器写；手改会让 registry、账本、产物三方对不上。
4. **不要改已确认的内容**：PRD/图纸的 md 是源；内容变就升 revision、重新由 operator 确认，再跑 full。已落账事件不可 amend。
5. **不要把缓存带过去**：HEAD、snapshot、lock、`__pycache__`、`.venv` 都不入库；新机器按冷启动重建。
6. **不要把凭据写进仓库或 remote URL**：私有仓用 SSH 或凭据管理器；DSH 端点/令牌只走环境变量。

## 4. 目录与真值

| 路径 | 角色 |
|---|---|
| `prd/PRD-0001.md` | PRD 源（正文 + `codist-prd` 机器块） |
| `prd/PRD-0001.rev2.json` | PRD rev2 校验产物（派生物） |
| `prd/REGISTRY.json` | PRD 版本索引（派生物） |
| `drawings/DRW-0001.md` | 图纸源（正文 + `codist-drawing` 机器块） |
| `drawings/DRW-0001.rev2.json` | 图纸 rev2 校验产物（派生物） |
| `drawings/REGISTRY.json` | 图纸版本索引（派生物） |
| `ledger/current.jsonl` | 追加事件流水（真值） |
| `src/codist/` | PRD/图纸校验器、账本追加与锁 |
| `tests/` | 离线夹具；`tests/drawing_support.py` 是最小图纸 |
| `docs/TODO.md` | 已确认的下一批工作与已知缺口 |

原则：**事件流水是唯一真值**；registry 和 rev json 是可重建的索引/产物。

## 5. 新机器继续开发的最短路径

M1 剩余工作集中在 [drawings/DRW-0001.md](drawings/DRW-0001.md) 的 T01/T02：

- T01：`ledger_model.py` 的 `fold(events)`、`verify_events`、能力表；
- T02：`ledger_store.py` 的 append、HEAD、8 MiB/20000 条轮转、`archive/index.json`、`snapshot.json`、`recover()`；`ledger.py` 只留 CLI。

实现顺序按图纸的 `depends_on` 与 `steps` 走；每步先写能红的测试。不要先改图纸来迁就实现：图纸已经是 operator 确认的 rev2，改机器块要升 rev3。

下一批已记录项：

- T05 的 X-03 断言仍写 `rev1.json`，下一版图纸改成 `rev<n>.json`；
- 文档样例还在用 `PRD-0001` / `DRW-0001`，要换保留 id 并补新字段；
- 图纸 registry 与账本缺事件时当前会补事件，M2 前要定“拒绝还是冷启动缓存”；
- 写图 skill 仍是草稿，等开发进度上来、需要真实 agent 测试时按 `docs/TODO.md` 的验收条件完善。

## 6. 已知缺口（不要误判为环境问题）

- 没有 `bin/codist` / `bin/codist.cmd` 启动器；`CODIST_PYTHON` 仍是文档约定，代码未实现。用 `PYTHONPATH=src` 或 `pip install -e .`。
- `codist.ledger` 目前只有 append/链校验/HEAD 快路径；`verify --full`、`fold`、`rotate`、`archive`、`snapshot`、`recover` 尚未实现。
- `drawing check` 的 full 阶段要求 operator 确认；没有签名只跑 `--stage list`，不要自己签。
- 账本目前只有单段；轮转/归档/恢复是 T02 的施工内容。

## 7. 交接清单

旧机器：

- [ ] `git status --short` 为空；
- [ ] `git log -1` 记录当前提交；
- [ ] 确认没有未推送提交、没有把 token 写进 remote；
- [ ] push 完成后，新机器 clone。

新机器：

- [ ] Python ≥3.12；
- [ ] clone 后跑 142 个测试；
- [ ] 跑 `prd check` 与 `drawing check`；
- [ ] 记录 `git rev-parse HEAD`，与旧机器一致；
- [ ] 读 `docs/TODO.md` 再开工。

## 8. 故障排查

| 现象 | 先查 |
|---|---|
| `ModuleNotFoundError: codist` | 是否 `pip install -e .` 或 `PYTHONPATH=src` |
| `python` 命令不可用/是应用商店别名 | 换真实解释器；不要把它写进仓库脚本 |
| `prd check` 报 `E_CONFIRMATION_*` | 签名缺失/过期；不要自签，找 operator |
| `drawing check` 报 `E_REVISION_*` | 是否拿了旧 registry 或改了已签内容；不要删 registry 绕过 |
| 账本链校验失败 | 是否手改了 `current.jsonl`；用 git 恢复该文件，不要重写历史 |
| 两台机器状态不一致 | 先 `git pull --ff-only`；只允许一台机器写 |
