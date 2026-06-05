#!/usr/bin/env python3
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
import re
from typing import Iterable


SOURCE = Path("rule.html")
OUTPUT = Path(".")
GENERATED = "<!-- Generated from rule.html by extract-accessibility-rules.py -->"

VOID_TAGS = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}

CODE_RE = re.compile(r"^[A-Z]{2}\d{7}[CE]$")


@dataclass
class Element:
    tag: str
    attrs: dict[str, str] = field(default_factory=dict)
    children: list[Element | str] = field(default_factory=list)


class FragmentParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Element("root")
        self.stack = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        node = Element(tag.lower(), {k: v or "" for k, v in attrs})
        self.stack[-1].children.append(node)
        if tag.lower() not in VOID_TAGS:
            self.stack.append(node)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data: str) -> None:
        if data:
            self.stack[-1].children.append(data)


@dataclass
class RuleCode:
    code: str
    title: str
    kind: str
    detail_url: str | None
    guideline_number: str
    guideline_title: str
    criterion_number: str
    criterion_title: str
    level: str
    source_note: str | None = None


@dataclass
class Criterion:
    number: str
    title: str
    level: str
    html_id: str
    description: list[str] = field(default_factory=list)
    check_codes: list[RuleCode] = field(default_factory=list)
    audit_codes: list[RuleCode] = field(default_factory=list)


@dataclass
class Guideline:
    number: str
    title: str
    html_id: str
    summary: list[str] = field(default_factory=list)
    detail: list[str] = field(default_factory=list)
    criteria: list[Criterion] = field(default_factory=list)


def parse_html(path: Path) -> Element:
    parser = FragmentParser()
    html = expose_commented_rule_items(path.read_text(encoding="utf-8"))
    parser.feed(html)
    return parser.root


def expose_commented_rule_items(html: str) -> str:
    def replace(match: re.Match[str]) -> str:
        item = match.group(1)
        return re.sub(
            r"<li\b",
            '<li data-source-note="原始 HTML 註解項目"',
            item,
            count=1,
        )

    return re.sub(
        r"<!--\s*(<li\b[^>]*\bid=\"[A-Z]{2}\d{7}[CE]\"[\s\S]*?</li>)\s*-->",
        replace,
        html,
    )


def class_names(node: Element) -> set[str]:
    return set(node.attrs.get("class", "").split())


def text_of(node: Element | str, *, include_links: bool = False) -> str:
    parts: list[str] = []

    def walk(item: Element | str) -> None:
        if isinstance(item, str):
            parts.append(item)
            return
        if item.tag in {"script", "style"} or "hide" in class_names(item):
            return
        if item.tag == "br":
            parts.append("\n")
            return
        if item.tag == "img":
            alt = item.attrs.get("alt", "").strip()
            if alt:
                parts.append(f"Image: {alt}")
            return
        if include_links and item.tag == "a":
            label = clean_text(text_of_children(item, include_links=False))
            href = item.attrs.get("href", "")
            if label and href:
                parts.append(f"[{label}]({href})")
                return
        for child in item.children:
            walk(child)

    walk(node)
    return clean_text("".join(parts))


def text_of_children(node: Element, *, include_links: bool = False) -> str:
    parts = [text_of(child, include_links=include_links) for child in node.children]
    return clean_text(" ".join(part for part in parts if part))


def clean_text(value: str) -> str:
    value = value.replace("\xa0", " ")
    value = value.replace("\u3000", " ")
    value = value.replace("●", "")
    value = re.sub(r"[ \t\r\f]+", " ", value)
    value = re.sub(r" *\n *", "\n", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def iter_elements(node: Element, tag: str | None = None) -> Iterable[Element]:
    for child in node.children:
        if isinstance(child, Element):
            if tag is None or child.tag == tag:
                yield child
            yield from iter_elements(child, tag)


def direct_elements(node: Element, tag: str | None = None) -> list[Element]:
    return [
        child
        for child in node.children
        if isinstance(child, Element) and (tag is None or child.tag == tag)
    ]


def find_by_id(root: Element, element_id: str) -> Element:
    for node in iter_elements(root):
        if node.attrs.get("id") == element_id:
            return node
    raise KeyError(element_id)


def first_link(node: Element) -> str | None:
    for link in iter_elements(node, "a"):
        href = link.attrs.get("href", "")
        if href.startswith("http"):
            return href
    return None


def first_strong_text(node: Element) -> str:
    for strong in iter_elements(node, "strong"):
        value = text_of(strong)
        if value:
            return value
    return text_of(node)


def render_node(node: Element, heading_shift: int = 1) -> list[str]:
    if node.tag in {"script", "style"} or "hide" in class_names(node):
        return []
    if node.tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
        text = text_of(node, include_links=True)
        if not text:
            return []
        level = min(6, int(node.tag[1]) + heading_shift)
        return [f"{'#' * level} {text}"]
    if node.tag == "p":
        plain_text = text_of(node, include_links=False)
        text = text_of(node, include_links=True)
        if not text or plain_text.startswith("返回"):
            return []
        if text in {"|", ":::|"}:
            return []
        return [text]
    if node.tag in {"ul", "ol"}:
        ordered = node.tag == "ol"
        lines: list[str] = []
        for index, item in enumerate(direct_elements(node, "li"), start=1):
            text = text_of(item, include_links=True)
            if not text:
                continue
            prefix = f"{index}. " if ordered else "- "
            item_lines = text.splitlines()
            lines.append(prefix + item_lines[0])
            for extra in item_lines[1:]:
                lines.append("  " + extra)
        return lines
    if node.tag == "table":
        return render_table(node)
    if node.tag == "div" and node.attrs.get("style", "").find("height: 1px") >= 0:
        return []

    rendered: list[str] = []
    for child in node.children:
        if isinstance(child, Element):
            block = render_node(child, heading_shift)
            if block:
                rendered.extend(block)
                rendered.append("")
    while rendered and rendered[-1] == "":
        rendered.pop()
    return rendered


def render_table(table: Element) -> list[str]:
    rows: list[list[str]] = []
    for tr in iter_elements(table, "tr"):
        cells = [
            text_of(cell, include_links=True).replace("\n", "<br>")
            for cell in direct_elements(tr)
            if cell.tag in {"th", "td"}
        ]
        if cells:
            rows.append(cells)
    if not rows:
        return []
    width = max(len(row) for row in rows)
    rows = [row + [""] * (width - len(row)) for row in rows]
    header = rows[0]
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(["---"] * width) + " |",
    ]
    for row in rows[1:]:
        lines.append("| " + " | ".join(row) + " |")
    return lines


def blocks_to_markdown(blocks: list[str]) -> str:
    out: list[str] = []
    previous_blank = False
    for block in blocks:
        if not block:
            if not previous_blank:
                out.append("")
            previous_blank = True
            continue
        out.append(block.rstrip())
        previous_blank = False
    while out and out[-1] == "":
        out.pop()
    return "\n\n".join(split_blocks(out)).strip() + "\n"


def split_blocks(lines: list[str]) -> list[str]:
    blocks: list[str] = []
    current: list[str] = []
    for line in lines:
        if line == "":
            if current:
                blocks.append("\n".join(current))
                current = []
            continue
        current.append(line)
    if current:
        blocks.append("\n".join(current))
    return blocks


def parse_guideline_title(value: str) -> tuple[str, str]:
    match = re.search(r"指引\s*([0-9]+\.[0-9]+)[：:]\s*(.+)$", value)
    if not match:
        raise ValueError(f"Cannot parse guideline title: {value}")
    return match.group(1), match.group(2).strip()


def parse_criterion_title(value: str) -> tuple[str, str, str]:
    match = re.search(
        r"成功準則\s*([0-9]+\.[0-9]+\.[0-9]+)[：:]\s*(.*?)\s*\((?:檢測)?等級\s*([A-Z]+)\)",
        value,
    )
    if not match:
        match = re.search(
            r"成功準則\s*([0-9]+\.[0-9]+\.[0-9]+)[：:]\s*(.*?)\s*\(等級([A-Z]+)\)",
            value,
        )
    if not match:
        raise ValueError(f"Cannot parse criterion title: {value}")
    return match.group(1), match.group(2).strip(), match.group(3).strip()


def parse_page7_guideline_details(page7: Element) -> dict[str, list[str]]:
    details: dict[str, list[str]] = {}
    current: str | None = None
    for child in direct_elements(page7):
        if child.tag == "h3" and child.attrs.get("id", "").startswith("指引"):
            number, _ = parse_guideline_title(text_of(child))
            current = number
            details[current] = []
            continue
        if current is None:
            continue
        if child.tag == "div" and "height: 1px" in child.attrs.get("style", ""):
            continue
        if child.tag == "p" and text_of(child, include_links=False).startswith("返回"):
            continue
        rendered = render_node(child, heading_shift=2)
        if rendered:
            details[current].extend(rendered)
    return details


def parse_code_li(
    li: Element,
    *,
    kind: str,
    guideline: Guideline,
    criterion: Criterion,
) -> RuleCode | None:
    code = li.attrs.get("id", "").strip()
    if not CODE_RE.match(code):
        return None
    title = first_strong_text(li)
    if title.startswith(code):
        title = title[len(code) :].strip()
    return RuleCode(
        code=code,
        title=title,
        kind=kind,
        detail_url=first_link(li),
        guideline_number=guideline.number,
        guideline_title=guideline.title,
        criterion_number=criterion.number,
        criterion_title=criterion.title,
        level=criterion.level,
        source_note=li.attrs.get("data-source-note") or None,
    )


def extract_guidelines(root: Element) -> tuple[list[Guideline], list[RuleCode]]:
    page7_details = parse_page7_guideline_details(find_by_id(root, "page7"))
    page8 = find_by_id(root, "page8")
    guidelines: list[Guideline] = []
    codes: list[RuleCode] = []
    current_guideline: Guideline | None = None
    current_criterion: Criterion | None = None
    pending_code_kind: str | None = None

    for child in direct_elements(page8):
        if child.tag == "h3" and child.attrs.get("id", "").startswith("Guideline"):
            number, title = parse_guideline_title(text_of(child))
            current_guideline = Guideline(
                number=number,
                title=title,
                html_id=child.attrs.get("id", ""),
                detail=page7_details.get(number, []),
            )
            guidelines.append(current_guideline)
            current_criterion = None
            pending_code_kind = None
            continue

        if current_guideline is None:
            continue

        if child.tag == "h4" and child.attrs.get("id", "").startswith("sc"):
            number, title, level = parse_criterion_title(text_of(child))
            current_criterion = Criterion(
                number=number,
                title=title,
                level=level,
                html_id=child.attrs.get("id", ""),
            )
            current_guideline.criteria.append(current_criterion)
            pending_code_kind = None
            continue

        text = text_of(child)
        if text == "相關檢測碼":
            pending_code_kind = "檢測碼"
            continue
        if text == "相關稽核評量碼":
            pending_code_kind = "稽核評量碼"
            continue

        if current_criterion is None:
            rendered = render_node(child, heading_shift=2)
            if rendered:
                current_guideline.summary.extend(rendered)
            continue

        if pending_code_kind and child.tag == "ul":
            parsed: list[RuleCode] = []
            for item in direct_elements(child, "li"):
                code = parse_code_li(
                    item,
                    kind=pending_code_kind,
                    guideline=current_guideline,
                    criterion=current_criterion,
                )
                if code:
                    parsed.append(code)
                    codes.append(code)
            if pending_code_kind == "檢測碼":
                current_criterion.check_codes.extend(parsed)
            else:
                current_criterion.audit_codes.extend(parsed)
            pending_code_kind = None
            continue

        if pending_code_kind:
            continue

        rendered = render_node(child, heading_shift=2)
        if rendered:
            current_criterion.description.extend(rendered)

    return guidelines, codes


def reset_markdown_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    for markdown in path.glob("*.md"):
        markdown.unlink()


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(GENERATED + "\n\n" + content.rstrip() + "\n", encoding="utf-8")


def guideline_path(number: str) -> Path:
    return Path("guidelines") / f"g{number.replace('.', '-')}.md"


def criterion_path(number: str) -> Path:
    return Path("success-criteria") / f"sc{number.replace('.', '-')}.md"


def code_path(code: str) -> Path:
    return Path("codes") / f"{code}.md"


def md_link(label: str, path: Path) -> str:
    return f"[{label}]({path.as_posix()})"


def write_meta_pages(root: Element) -> None:
    pages = [
        ("00-introduction.md", "背景與目的", "page1"),
        ("01-design-process.md", "網站無障礙設計與標章流程", "page2"),
        ("02-conformance-levels.md", "檢測等級", "page3"),
        ("03-principles.md", "四大原則", "page4"),
        ("04-version-diff.md", "110.07 增修差異", "page5"),
        ("05-code-numbering.md", "檢測碼與稽核評量碼編碼規則", "page6"),
    ]
    for filename, title, page_id in pages:
        page = find_by_id(root, page_id)
        body = render_node(page, heading_shift=1)
        write_file(OUTPUT / filename, f"# {title}\n\n{blocks_to_markdown(body)}")


def write_readme(guidelines: list[Guideline], codes: list[RuleCode]) -> None:
    criteria = [criterion for guideline in guidelines for criterion in guideline.criteria]
    check_count = sum(1 for code in codes if code.kind == "檢測碼")
    audit_count = sum(1 for code in codes if code.kind == "稽核評量碼")
    linked_count = sum(1 for code in codes if code.detail_url)
    commented_count = sum(1 for code in codes if code.source_note)

    lines = [
        "# 網站無障礙標章規範整理",
        "",
        f"來源：`rule.html`。產生日期：{date.today().isoformat()}。",
        "",
        "這份資料把官方文件 HTML 拆成可逐項處理的 Markdown：從總覽、13 指引、78 成功準則，到每個檢測碼與稽核評量碼的獨立索引頁。",
        "",
        "## 結構",
        "",
        "- `00-introduction.md`：背景與目的。",
        "- `01-design-process.md`：網站設計、檢測、自評、認證與稽核流程。",
        "- `02-conformance-levels.md`：A、AA、AAA 檢測等級定義。",
        "- `03-principles.md`：可感知、可操作、可理解、穩健性四大原則。",
        "- `04-version-diff.md`：110.07 版增修差異。",
        "- `05-code-numbering.md`：檢測碼與稽核評量碼編碼規則。",
        "- `guidelines/`：13 個指引。",
        "- `success-criteria/`：78 個成功準則。",
        "- `codes/`：每個檢測碼與稽核評量碼的單項處理頁。",
        "- `official-detail-template.md`：官方細節頁欄位模板與補齊方式。",
        "",
        "## 統計",
        "",
        f"- 指引：{len(guidelines)}",
        f"- 成功準則：{len(criteria)}",
        f"- 檢測碼：{check_count}",
        f"- 稽核評量碼：{audit_count}",
        f"- 有官方細節連結的項目：{linked_count}",
        f"- 沒有官方細節連結的項目：{len(codes) - linked_count}",
        f"- 原始 HTML 註解項目：{commented_count}",
        "",
        "## 使用方式",
        "",
        "1. 先從 `01-design-process.md` 確認申請與稽核流程。",
        "2. 依目標等級讀 `02-conformance-levels.md`，再逐項處理 `success-criteria/`。",
        "3. 每個 `codes/*.md` 都有處理狀態勾選區，可用來補檢測結果、修正紀錄、截圖或驗證證據。",
        "4. 官方細節頁若需要完整規則說明、檢測說明與範例，依 code 頁的「官方細節頁」連結補齊。",
        "",
        "## 指引索引",
        "",
    ]
    for guideline in guidelines:
        lines.append(
            f"- {md_link(f'指引 {guideline.number}：{guideline.title}', guideline_path(guideline.number))}"
        )
    write_file(OUTPUT / "README.md", "\n".join(lines))


def write_skill(guidelines: list[Guideline], codes: list[RuleCode]) -> None:
    criteria = [criterion for guideline in guidelines for criterion in guideline.criteria]
    content = f"""---
name: accessibility-rules
description: Use when preparing, auditing, organizing, or documenting a Taiwan website accessibility badge application from rule.html, including accessibility guidelines, success criteria, detection codes, audit evaluation codes, official detail pages, and evidence checklists.
metadata:
  short-description: Taiwan web accessibility badge rules
---

# 網站無障礙標章規範處理 Skill

## 使用時機

當需要依 `rule.html` 整理、檢查、稽核或準備網站無障礙標章申請資料時，使用本資料夾。

## 工作流程

1. 讀 `README.md` 確認文件結構與統計。
2. 讀 `01-design-process.md` 確認規劃、設計、檢測、自評、認證、稽核流程。
3. 依申請目標等級讀 `02-conformance-levels.md`，確認 A、AA、AAA 的處理範圍。
4. 逐項處理 `success-criteria/` 內的成功準則，先判斷是否適用，再處理相關檢測碼與稽核評量碼。
5. 在 `codes/` 的單項頁補上官方細節、檢測結果、修正紀錄、截圖或其他證據。
6. 使用 `official-detail-template.md` 補齊官方 Detail 頁的欄位；官方主標題與「訊息」欄位請分開保留。

## 資料範圍

- 指引：{len(guidelines)}
- 成功準則：{len(criteria)}
- 檢測碼與稽核評量碼：{len(codes)}
- 原始 HTML 註解項目：{sum(1 for code in codes if code.source_note)}

## 注意事項

- `codes/` 中標示為「原始 HTML 註解項目」的項目需先確認是否仍適用，不要直接當作啟用項目。
- 官方 Detail 頁可能有空欄位、省略欄位、多段範例或官方文字差異。
- 一般 `curl` 與 Chrome headless 目前會被官方站 Cloudflare 驗證頁擋住；需用可讀取頁面的瀏覽工具或人工開頁補齊細節。
"""
    (OUTPUT / "SKILL.md").write_text(content, encoding="utf-8")


def write_guidelines(guidelines: list[Guideline]) -> None:
    index_lines = ["# 指引索引", ""]
    for guideline in guidelines:
        index_lines.append(
            f"- {md_link(f'指引 {guideline.number}：{guideline.title}', Path(f'g{guideline.number.replace('.', '-')}.md'))}"
        )
    write_file(OUTPUT / "guidelines" / "README.md", "\n".join(index_lines))

    for guideline in guidelines:
        lines = [
            f"# 指引 {guideline.number}：{guideline.title}",
            "",
            "## 摘要",
            "",
            blocks_to_markdown(guideline.summary).strip() or "尚無摘要。",
            "",
            "## 詳細說明",
            "",
            blocks_to_markdown(guideline.detail).strip() or "尚無詳細說明。",
            "",
            "## 成功準則",
            "",
            "| 成功準則 | 等級 | 檢測碼 | 稽核評量碼 |",
            "| --- | --- | --- | --- |",
        ]
        for criterion in guideline.criteria:
            lines.append(
                "| "
                + md_link(
                    f"{criterion.number} {criterion.title}",
                    Path("..") / criterion_path(criterion.number),
                )
                + f" | {criterion.level} | {len(criterion.check_codes)} | {len(criterion.audit_codes)} |"
            )
        write_file(OUTPUT / guideline_path(guideline.number), "\n".join(lines))


def write_criteria(guidelines: list[Guideline]) -> None:
    criteria = [criterion for guideline in guidelines for criterion in guideline.criteria]
    index_lines = ["# 成功準則索引", ""]
    for criterion in criteria:
        index_lines.append(
            f"- {md_link(f'{criterion.number}：{criterion.title} ({criterion.level})', Path(f'sc{criterion.number.replace('.', '-')}.md'))}"
        )
    write_file(OUTPUT / "success-criteria" / "README.md", "\n".join(index_lines))

    guideline_by_criterion = {
        criterion.number: guideline for guideline in guidelines for criterion in guideline.criteria
    }

    for criterion in criteria:
        guideline = guideline_by_criterion[criterion.number]
        lines = [
            f"# 成功準則 {criterion.number}：{criterion.title}",
            "",
            f"- 檢測等級：{criterion.level}",
            f"- 所屬指引：{md_link(f'{guideline.number} {guideline.title}', Path('..') / guideline_path(guideline.number))}",
            "",
            "## 準則內容",
            "",
            blocks_to_markdown(criterion.description).strip() or "尚無準則內容。",
            "",
            "## 相關檢測碼",
            "",
        ]
        lines.extend(code_table(criterion.check_codes))
        lines.extend(
            [
                "",
                "## 相關稽核評量碼",
                "",
            ]
        )
        lines.extend(code_table(criterion.audit_codes))
        lines.extend(
            [
                "",
                "## 申請處理清單",
                "",
                "- [ ] 已確認本成功準則是否適用於網站。",
                "- [ ] 已完成相關檢測碼的工具檢測。",
                "- [ ] 已完成相關稽核評量碼的人工評量。",
                "- [ ] 已修正不符合項目。",
                "- [ ] 已保存檢測結果、截圖或其他證據。",
            ]
        )
        write_file(OUTPUT / criterion_path(criterion.number), "\n".join(lines))


def code_table(codes: list[RuleCode]) -> list[str]:
    if not codes:
        return ["無。"]
    lines = [
        "| 項目 | 狀態 | 說明 | 官方細節頁 |",
        "| --- | --- | --- | --- |",
    ]
    for code in codes:
        detail = f"[開啟]({code.detail_url})" if code.detail_url else "原始 HTML 未提供連結"
        lines.append(
            "| "
            + md_link(code.code, Path("..") / code_path(code.code))
            + f" | {code.source_note or '啟用'} | {code.title} | {detail} |"
        )
    return lines


def write_codes(codes: list[RuleCode]) -> None:
    index_lines = [
        "# 檢測碼與稽核評量碼索引",
        "",
        "| 項目 | 類型 | 成功準則 | 等級 | 狀態 | 說明 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for code in codes:
        index_lines.append(
            "| "
            + md_link(code.code, Path(f"{code.code}.md"))
            + f" | {code.kind} | {code.criterion_number} | {code.level} | {code.source_note or '啟用'} | {code.title} |"
        )
    write_file(OUTPUT / "codes" / "README.md", "\n".join(index_lines))

    for code in codes:
        detail = f"[{code.detail_url}]({code.detail_url})" if code.detail_url else "原始 `rule.html` 未提供官方細節連結。"
        lines = [
            f"# {code.code} {code.title}",
            "",
            f"- 類型：{code.kind}",
            f"- 檢測等級：{code.level}",
            f"- 所屬指引：{md_link(f'{code.guideline_number} {code.guideline_title}', Path('..') / guideline_path(code.guideline_number))}",
            f"- 對應成功準則：{md_link(f'{code.criterion_number} {code.criterion_title}', Path('..') / criterion_path(code.criterion_number))}",
            f"- 官方細節頁：{detail}",
        ]
        if code.source_note:
            lines.append(f"- 狀態：{code.source_note}")
        lines.extend(
            [
                "",
                "## 處理狀態",
                "",
                "- [ ] 已讀官方細節頁。",
                "- [ ] 已確認此項目是否適用。",
                "- [ ] 已完成檢測或人工稽核。",
                "- [ ] 已修正問題。",
                "- [ ] 已保存證據。",
                "- [ ] 已複驗通過。",
                "",
                "## 官方細節待補欄位",
                "",
                "請依 `../official-detail-template.md` 補入完整規則說明、檢測說明、範例與說明。",
                "",
                "## 整理筆記",
                "",
                "_待補。_",
            ]
        )
        write_file(OUTPUT / code_path(code.code), "\n".join(lines))


def write_official_detail_template() -> None:
    content = """# 官方細節頁欄位模板

官方 `Download/Detail/...` 頁面是每個檢測碼或稽核評量碼的細項說明。一般 `curl` 與 Chrome headless 目前會被 Cloudflare 驗證頁擋住；產生的 code 頁先保留官方連結，後續可用瀏覽器或可讀取頁面的工具補齊以下欄位。

## 檢測碼 Category=63

- 內容主標題：`成功準則號碼 + 檢測碼 + 中文訊息`
- 檢測碼
- 對應成功準則
- 對應認證等級
- 對應國際技術碼
- 類別
- 訊息
- 英文訊息
- 規則說明
- 檢測說明：可能省略，若官方頁沒有此欄可標 `(無)` 或省略。
- 範例
- 說明

## 稽核評量碼 Category=64

- 內容主標題：`成功準則號碼 + 稽核評量碼 + 中文標題`
- 稽核評量碼
- 對應成功準則
- 對應認證等級
- 對應國際技術碼
- 類別
- 訊息
- 英文訊息
- 規則說明
- 檢測說明
- 說明

## 已知例外

- 官方頁的瀏覽器 `<title>` 是通用站名；單筆規則名稱在內容主標題。
- 官方內容主標題不一定等於「訊息」欄位，兩者請分開保留。
- 官方欄位可能存在但值為空，例如部分檢測碼的「對應國際技術碼」「類別」「英文訊息」。
- `範例` 欄可能為 `無`，也可能包含多段 HTML/CSS 或程序說明。
- 稽核評量碼的 `英文訊息` 可能列出多筆國際技術碼，且可能和「對應國際技術碼」欄不完全一致。
- 不要只用 `Category=63/64` 判斷頁面格式；同一分類底下可能有非規範碼的下載頁。
- 本機 `rule.html` 與官方 Detail 頁文字可能有細微差異，後續補齊時應保留「官方標題」與「本機索引標題」。

## 建議補齊格式

```markdown
## 官方細節

- 對應國際技術碼：
- 類別：
- 英文訊息：

### 訊息

### 規則說明

### 檢測說明

### 範例

### 說明
```
"""
    write_file(OUTPUT / "official-detail-template.md", content)


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit("rule.html not found")

    root = parse_html(SOURCE)
    guidelines, codes = extract_guidelines(root)

    reset_markdown_dir(OUTPUT)
    reset_markdown_dir(OUTPUT / "guidelines")
    reset_markdown_dir(OUTPUT / "success-criteria")
    reset_markdown_dir(OUTPUT / "codes")

    write_meta_pages(root)
    write_readme(guidelines, codes)
    write_skill(guidelines, codes)
    write_guidelines(guidelines)
    write_criteria(guidelines)
    write_codes(codes)
    write_official_detail_template()

    criteria_count = sum(len(guideline.criteria) for guideline in guidelines)
    linked_count = sum(1 for code in codes if code.detail_url)
    print(f"wrote {OUTPUT}")
    print(f"guidelines={len(guidelines)} criteria={criteria_count} codes={len(codes)} detail_links={linked_count}")


if __name__ == "__main__":
    main()
