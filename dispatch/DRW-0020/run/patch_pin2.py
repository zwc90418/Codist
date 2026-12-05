"""One-off: pin the confirmation hash and document the mid-round re-pin (rev33/rev19)."""
from pathlib import Path

p = Path("dispatch/DRW-0020/run/build_drawing.py")
t = p.read_text(encoding="utf-8")

OLD_HASH = "0d308b29e6e0bf334b765a2dd4515e61f5dc852763e643ae52ab213772e98916"
NEW_HASH = "f5dda25df9044776c0aafd3f96904eb0e0ba8a345066795f4a568579f753d968"

OLD_PIN = """> 钉 **PRD-0001 rev32**（`ce1a577a…`）与 **ARCH-0001 rev18**（`fed7b623…`），两个值取自账本
> `prd.registered` 与 `arch.registered`（seq243）的注册产物，不凭记忆。"""
NEW_PIN = """> 钉 **PRD-0001 rev33**（`133accf1…`）与 **ARCH-0001 rev19**（`9377c816…`），两个值取自账本
> `prd.registered` 与 `arch.registered` 的注册产物，不凭记忆。
> **pin 在本轮中途换过一次，原因与证据写在 §2**：派工时的上游是 rev32/rev18，施工期间另一路把
> PRD 升到 rev33、ARCH 升到 rev19（`arch.registered` seq245），旧 pin 随即被 `E_ARCH_STALE` 判红。"""

OLD_SEC2 = """| 上游 | 版本 | hash |
|---|---|---|
| PRD-0001 | rev32 | `ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a` |
| ARCH-0001 | rev18 | `fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a` |

`arch/REGISTRY.json` 是旧投影（只到 rev3/rev4），**权威是账本 `arch.registered` seq243**；"""
NEW_SEC2 = """| 上游 | 版本 | hash |
|---|---|---|
| PRD-0001 | rev33 | `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
| ARCH-0001 | rev19 | `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` |

**为什么不是派工时给的 rev32/rev18**：派工写的是 `PRD rev32 / ARCH rev18`，本图按它开工；施工期间
（`arch.registered` seq245，2026-11-16T02:41:56+08:00）另一路把 PRD 升到 **rev33**、ARCH 升到 **rev19**，
`check` 随即报 `E_ARCH_STALE`（“pin 不是最新已注册版本”）。换 pin 之前先核对了 scope 面：

- `prd/PRD-0001.rev32.json` 与 `rev33.json` 的 `requirements` / `acceptance` **逐条相同**
  （152 条 REQ、178 条 AC 一条不差；差异只有 `revision` 与 `confirmation` 两处）；
- ARCH rev19 的标题自述“只跟 PRD rev33 重钉；**组件、模块、层、ADR 与 rev18 逐字相同**”，
  本图的三个模块与四层在 rev19 里一字未动。

所以换 pin 不改变本图任何一条判据；它是**同内容换版本号**，不是口径变化。如果督导认为本图必须钉
rev32/rev18，那就是另一件事：需要先把 ARCH rev19 回滚，或由督导判定“旧 pin 可豁免”。

`arch/REGISTRY.json` 是旧投影（只到 rev3/rev4），**权威是账本 `arch.registered`**；"""

subs = [
    (OLD_HASH, NEW_HASH),
    (OLD_PIN, NEW_PIN),
    (OLD_SEC2, NEW_SEC2),
]

for old, new in subs:
    if old not in t:
        print("MISS:", old[:60])
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("done")
