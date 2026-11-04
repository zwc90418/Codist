"""需求讨论的条款切分：列表项、表格行、规范性句子（REQ-76）。

每个 ``##``–``####`` 小节至少产出 1 条：正文里有可判条款就逐条切；只有标题、没有
正文（或正文全是代码围栏）的小节产出一条“节标题”条款。否则空小节既不能逐条判定，
也不能被原子节豁免——它连锚点都不会出现在条款清单里，回指它的 REQ 永远无人认领。
"""

from __future__ import annotations

import hashlib
import re

SECTION = re.compile(r"^#{2,4}\s+(.+?)\s*$")
BULLET = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+(.+)$")
TABLE = re.compile(r"^\s*\|(.+)\|\s*$")
NORMATIVE = ("必须", "不得", "一律", "至少", "最多", "才算", "禁止", "不许", "只能")


def digest(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:16]


def _candidate(line: str) -> str | None:
    bullet = BULLET.match(line)
    if bullet:
        return bullet.group(1).strip()
    if TABLE.match(line):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and not all(set(cell) <= set("-: ") for cell in cells):
            return " | ".join(cells)
        return None
    stripped = line.strip()
    if stripped and not stripped.startswith(("#", ">", "```", "~~~")):
        if any(word in stripped for word in NORMATIVE):
            return stripped
    return None


def _sections(text: str) -> list[dict[str, object]]:
    """按 ``##`` 切小节；围栏内的标题与内容都不算。行号保留原文行号。

    ``body`` 只放围栏外的行（用于切条款）；``raw`` 放本节全部行（含围栏内容），
    供标题 fallback 的 ``body_digest`` 绑定整节正文，避免代码块改动不漂移。
    """
    sections: list[dict[str, object]] = []
    fence: str | None = None
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            if sections:
                sections[-1]["raw"].append((number, line))
            continue
        if stripped.startswith("```") or stripped.startswith("~~~"):
            fence = "```" if stripped.startswith("```") else "~~~"
            if sections:
                sections[-1]["raw"].append((number, line))
            continue
        heading = SECTION.match(line)
        if heading:
            sections.append({"title": heading.group(1).strip(), "line": number,
                             "body": [], "raw": []})
        elif sections:
            sections[-1]["body"].append((number, line))
            sections[-1]["raw"].append((number, line))
    return sections


def _starts_block(line: str) -> bool:
    """下一行是否开启新的条款块（列表项 / 表格行）。"""
    return bool(BULLET.match(line) or TABLE.match(line))


def split(text: str) -> list[dict[str, object]]:
    """返回条款列表：``id`` 为 ``<节序号>#c<节内序号>``，同一输入逐字节稳定。

    条款号只在本节内递增：前一小节新增/删除条款不会改动后续小节的 id，
    既有判定不会因为别处改文档而集体失配。

    每条条款额外带 ``full_digest``：把该列表项/段落后面紧邻的续行（到空行或
    下一个块标记为止）一起纳入摘要。``text`` 仍是块的首行，``digest`` 仍只绑
    首行，保持与 v1 claims.json 的兼容；``full_digest`` 用来抓“首行没变、续行
    被改写”的漂移。
    """
    claims: list[dict[str, object]] = []
    for index, section in enumerate(_sections(text), start=1):
        anchor = f"#{index:02d}"
        position = 0
        body_lines = section["body"]
        section_text = f"{section['title']}\n" + "\n".join(
            content for _, content in section.get("raw", [])
        )
        section_digest = digest(section_text)
        header_lines: set[int] = set()
        for pos, (candidate_line, candidate_text) in enumerate(body_lines):
            if not TABLE.match(candidate_text):
                continue
            nxt = body_lines[pos + 1][1] if pos + 1 < len(body_lines) else ""
            if "-" in nxt and set(nxt.replace("|", "").strip()) <= set("-: "):
                header_lines.add(candidate_line)
        for offset, (number, line) in enumerate(body_lines):
            body = _candidate(line)
            if body is None:
                continue
            position += 1
            if number in header_lines:
                kind = "table_header"
            elif TABLE.match(line):
                kind = "table_row"
            elif BULLET.match(line):
                kind = "bullet"
            else:
                kind = "sentence"
            full_parts = [body]
            if not TABLE.match(line):
                # 段首/段中：把同一段落在本行之前的非空行也算进来，否则只改
                # 段落首行（不含规范词）时，摘要不会漂移。
                before: list[str] = []
                back = offset - 1
                while back >= 0:
                    previous = body_lines[back][1]
                    if not previous.strip() or _starts_block(previous):
                        break
                    before.insert(0, previous)
                    back -= 1
                follow = offset + 1
                while follow < len(body_lines):
                    content = body_lines[follow][1]
                    if not content.strip():
                        # 空行后若是缩进续段（Markdown 列表项里的第二段），仍属于
                        # 同一个条目；空行后若是顶格新段落，则到此为止。
                        nxt = follow + 1
                        while nxt < len(body_lines) and not body_lines[nxt][1].strip():
                            nxt += 1
                        if nxt < len(body_lines):
                            candidate = body_lines[nxt][1]
                            if candidate[:1].isspace() and not _starts_block(candidate):
                                follow = nxt
                                continue
                        break
                    if _starts_block(content):
                        break
                    full_parts.append(content)
                    follow += 1
                full_parts = before + full_parts
            claims.append({
                "id": f"{anchor}#c{position:02d}",
                "anchor": anchor,
                "text": body,
                "line": number,
                "kind": kind,
                "digest": digest(body),
                "full_digest": digest("\n".join(full_parts)),
                "section_digest": section_digest,
            })
        if position == 0:
            # 只有标题（或正文全在围栏里、或正文是不含规范词的整段叙述）：用标题
            # 本身作为该节唯一一条，保证锚点可被逐条判定或被原子节豁免。正文若
            # 存在，额外用 body_digest 绑定整节正文，避免“只签标题、正文漂走”。
            title = str(section["title"])
            body_text = "\n".join(content for _, content in section.get("raw", []))
            full_text = f"{title}\n{body_text}" if body_text.strip() else title
            claims.append({
                "id": f"{anchor}#c01",
                "anchor": anchor,
                "text": title,
                "line": section["line"],
                "kind": "heading",
                "digest": digest(title),
                "full_digest": digest(full_text),
                "body_digest": digest(body_text) if body_text.strip() else "",
                "section_digest": section_digest,
                "empty": True,
            })
    return claims
