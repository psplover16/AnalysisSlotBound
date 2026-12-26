#!/usr/bin/env python3
"""把 docs/*.md 章節產生單檔閱讀網頁 index.html（含書籤、搜尋、續讀）。"""
import html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
ORDER = [
    ("前言", ["00-結論先行.md", "01-官方中文用詞表.md", "01-系統大綱.md"]),
    ("第一篇 局前與局外框架", ["02-主選單教學存檔.md", "03-開局前選擇.md"]),
    ("第二篇 局內備戰：老虎機", ["04-老虎機本體.md", "05-兩台機台-微調與爆破.md", "06-核心.md", "07-命運石.md", "08-商店與物品.md"]),
    ("第三篇 局內成長構築：單位", ["09-單位本體.md", "10-吸收-轉職與覺醒.md", "11-刻印與特性.md", "12-陣營羈絆.md", "13-佈陣與單位上限.md"]),
    ("第四篇 局內戰鬥與波次", ["14-自動戰鬥.md", "15-關卡與難度.md", "16-無盡模式.md"]),
    ("第五篇 經濟與資源", ["17-經濟與資源.md"]),
    ("第六篇 局外永久成長與收集", ["18-升級樹.md", "19-圖鑑成就排行榜.md"]),
    ("統整", ["20-系統關係圖.md", "21-來源衝突與未確認.md", "22-結語與後續問題.md"]),
    ("附錄", ["00-寫作規範與章節範本.md"]),
]

def inline(s):
    s = html.escape(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r"\1", s)
    return s

def md_to_html(md):
    lines, out, i = md.split("\n"), [], 0
    in_code = False
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            out.append("</code></pre>" if in_code else "<pre><code>")
            in_code = not in_code; i += 1; continue
        if in_code:
            out.append(html.escape(line)); i += 1; continue
        if not line.strip():
            i += 1; continue
        if re.match(r"^\s*\|.*\|\s*$", line) and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i+1]):
            head = [c.strip() for c in line.strip().strip("|").split("|")]
            out.append('<div class="tbl"><table><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>")
            i += 2
            while i < len(lines) and re.match(r"^\s*\|.*\|\s*$", lines[i]):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells) + "</tr>"); i += 1
            out.append("</tbody></table></div>"); continue
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        if m:
            lvl = len(m.group(1)); txt = m.group(2).strip()
            hid = "h-" + re.sub(r"[^\w\u4e00-\u9fff]+", "-", txt).strip("-")[:60]
            out.append(f'<h{lvl} id="{hid}">{inline(txt)}<button class="bm-h" data-bm-heading="{html.escape(txt)}" title="把這一節加入書籤">🔖</button></h{lvl}>')
            i += 1; continue
        if re.match(r"^\s*---+\s*$", line):
            out.append("<hr>"); i += 1; continue
        if line.lstrip().startswith(">"):
            buf = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                buf.append(lines[i].lstrip()[1:].strip()); i += 1
            out.append("<blockquote>" + inline(" ".join(buf)) + "</blockquote>"); continue
        if re.match(r"^\s*[-*]\s+", line):
            out.append("<ul>")
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                item = re.sub(r"^\s*[-*]\s+", "", lines[i])
                out.append(f"<li>{inline(item)}</li>"); i += 1
                while i < len(lines) and re.match(r"^\s{2,}\S", lines[i]) and not re.match(r"^\s*[-*]\s+", lines[i]):
                    out[-1] = out[-1][:-5] + "<br>" + inline(lines[i].strip()) + "</li>"; i += 1
            out.append("</ul>"); continue
        if re.match(r"^\s*\d+[.、]\s*", line):
            out.append("<ol>")
            while i < len(lines) and re.match(r"^\s*\d+[.、]\s*", lines[i]):
                item = re.sub(r"^\s*\d+[.、]\s*", "", lines[i])
                out.append(f"<li>{inline(item)}</li>"); i += 1
            out.append("</ol>"); continue
        buf = [line.strip()]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,6}\s|[-*]\s|\d+[.、]\s*>|\||```)", lines[i].strip()):
            buf.append(lines[i].strip()); i += 1
        out.append("<p>" + inline(" ".join(buf)) + "</p>")
    if in_code: out.append("</code></pre>")
    return "\n".join(out)

chapters = []
for group, files in ORDER:
    for fn in files:
        md = (ROOT / "docs" / fn).read_text(encoding="utf-8")
        title = md.split("\n", 1)[0].lstrip("# ").strip()
        chapters.append({"id": fn[:-3], "group": group, "title": title,
                         "html": md_to_html(md), "text": re.sub(r"[#>*|`-]", " ", md)})

template = (ROOT / "tools" / "reader_template.html").read_text(encoding="utf-8")
data = json.dumps(chapters, ensure_ascii=False).replace("</", "<\\/")
(ROOT / "index.html").write_text(template.replace("/*__CHAPTERS__*/[]", data), encoding="utf-8")
print(f"index.html 產生完成：{len(chapters)} 章，{(ROOT/'index.html').stat().st_size//1024} KB")
