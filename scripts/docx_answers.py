#!/usr/bin/env python3
"""從「單位知識」Word 檔（source/docx/*.docx）抽出每題的答案，轉成 source/answers.tsv 的格式。

Word 檔的數學式是結構化的方程式，pandoc 轉成 markdown 時會變成 $LaTeX$，所以答案不必再看圖轉寫。
題目 id 依 Word 的標題（知識點、子知識點、題型）與題號計算，與 scripts/import_pdf.py 從 PDF 算出的 id 相同。

用法：
  python3 scripts/docx_answers.py <docx> [...]            # 印出 id<TAB>答案
  python3 scripts/docx_answers.py --merge <docx> [...]    # 只把 answers.tsv 還沒有的題目補進去（人工轉寫的不覆蓋）
需要 pandoc。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANSWERS = ROOT / "source" / "answers.tsv"
CN = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def cn_num(t: str) -> int:
    if "十" in t:
        a, _, b = t.partition("十")
        return (CN.get(a, 1) if a else 1) * 10 + (CN.get(b, 0) if b else 0)
    return CN.get(t, 0)


def chapter_id(path: Path) -> str:
    m = re.search(r"(高[一二三][上下])\s*第\s*([一二三四五六七八九十]+)\s*章", path.name)
    if not m:
        raise SystemExit(f"檔名看不出章節：{path.name}")
    return f"{m.group(1)}-{cn_num(m.group(2))}"


def to_markdown(docx: Path) -> str:
    return subprocess.run(["pandoc", str(docx), "-t", "markdown", "--wrap=none"], check=True, capture_output=True, text=True).stdout


# ── 文字 → answers.tsv 的 LaTeX ──
SYMBOLS = {"－": "-", "−": "-", "＋": "+", "＝": "=", "＜": "<", "＞": ">", "≦": r"\leq ", "≧": r"\geq ", "≤": r"\leq ", "≥": r"\geq ",
           "≠": r"\neq ", "±": r"\pm ", "×": r"\times ", "÷": r"\div ", "·": r"\cdot ", "∈": r"\in ", "π": r"\pi ", "（": "(", "）": ")",
           "，": r"\text{，}", "、": r"\text{、}", "；": r"\text{；}", "：": r"\text{：}", "∞": r"\infty ", "∠": r"\angle ", "°": r"^{\circ}",
           "θ": r"\theta ", "α": r"\alpha ", "β": r"\beta ", "Δ": r"\Delta ", "△": r"\triangle ", "%": r"\%", "％": r"\%"}


def clean_md(s: str) -> str:
    s = re.sub(r"\\$", "", s.rstrip())                        # 行尾換行記號
    s = re.sub(r"\[([^\]]*)\]\{\.[^}]*\}", r"\1", s)           # [文字]{.underline}（只認 {.屬性}，不要吃到 \sqrt[3]{…}）
    return s


def tex_of(raw: str) -> str:
    """markdown 片段（$數學$ 與一般文字混合）→ 一整段 LaTeX；中文包進 \\text{}"""
    out = []
    for i, seg in enumerate(re.split(r"\$([^$]*)\$", raw)):
        if i % 2:   # 數學
            seg = re.sub(r"\\text\{([\d.]+)\}", r"\1", seg)     # pandoc 把數字包成 \text{13}
            seg = re.sub(r"\\mathrm\{([^}]*)\}", r"\1", seg)
            seg = re.sub(r"\\ ", " ", seg)                          # 方程式裡的空白
            seg = re.sub(r"\\text\{[－−]\}|[－−]", "-", seg)                # 方程式裡的全形減號
            for a, b in (("＝", "="), ("＋", "+"), ("≧", r"\geq "), ("≦", r"\leq "), ("＜", "<"), ("＞", ">"), ("（", "("), ("）", ")")):
                seg = seg.replace(a, b)
            seg = re.sub(r"-\s+(\d)", r"-\1", seg)
            out.append(seg.strip())
            continue
        seg = seg.replace("**", "").replace("*", "")              # 粗體、斜體（只在數學式外）
        seg = re.sub(r"\^([^^\s]+)\^", r"^{\1}", seg)              # 上標 x^2^
        seg = re.sub(r"~([^~\s]+)~", r"_{\1}", seg)                # 下標
        seg = re.sub(r"\\([()\[\]'*^~<>|#_.\-])", r"\1", seg)       # markdown 跳脫（\< \> \. …）
        buf = ""
        for ch in seg:
            if ch in SYMBOLS:
                buf += SYMBOLS[ch]
            elif re.match(r"[\u3400-\u9fff\uff01-\uff5e「」『』]", ch):
                buf += r"\text{" + ch + "}"
            elif ch == "√":
                buf += r"\sqrt "
            else:
                buf += ch
        out.append(buf)
    s = "".join(out)
    s = re.sub(r"\\text\{([^}]*)\}\\text\{([^}]*)\}", r"\\text{\1\2}", s)
    while re.search(r"\\text\{([^}]*)\}\\text\{([^}]*)\}", s):
        s = re.sub(r"\\text\{([^}]*)\}\\text\{([^}]*)\}", r"\\text{\1\2}", s)
    s = re.sub(r"\\text\{\s*或\s*\}", r"\\text{ 或 }", s)      # 與 build_fill 的「或」寫法一致
    while re.search(r"_\{([^{}]*)\}_\{([^{}]*)\}", s):                 # L_{n}_{-1} → L_{n-1}
        s = re.sub(r"_\{([^{}]*)\}_\{([^{}]*)\}", r"_{\1\2}", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s*([=+<>,()])\s*", r"\1", s)
    return re.sub(r"(\\\s*)+$", "", s).strip()


LABEL = re.compile(r"\((\d{1,2})\)")


def split_parts(tex: str) -> str:
    """「(1)0.6 (2)5.16」→「(1) 0.6 ;; (2) 5.16」。小題標號要在開頭，之後的標號要遞增（可以跳號、可以從 (1) 重新開始）；
    整段只有「(1)(2)(3)」這種選項編號時是選項答案，不切"""
    if re.fullmatch(r"(\(\d\))+", tex):
        return r"\text{選項 " + tex.replace("(", "(}").replace(")", r"\text{)") + "}"
    hits = [m for m in LABEL.finditer(tex)]
    seq: list = []
    for m in hits:
        n = int(m.group(1))
        if not seq:
            if m.start() == 0:
                seq.append(m)
            continue
        if n > int(seq[-1].group(1)) or n == 1:
            seq.append(m)
    if len(seq) == 1:                                        # 只有「(1)」一個標號：當成標號，不要變成數字格
        return f"({seq[0].group(1)}) " + tex[seq[0].end():].strip()
    if len(seq) < 2:
        return tex
    parts = []
    for i, m in enumerate(seq):
        end = seq[i + 1].start() if i + 1 < len(seq) else len(tex)
        body = tex[m.end():end].strip()
        body = re.sub(r"(\\text\{[；，、 ]*\}|[;,\s\\])+$", "", body).strip()
        body = re.sub(r"[；，、]\}$", "}", body)                       # \text{奇函數；} 的尾端標點
        parts.append(f"({m.group(1)}) {body}")
    return " ;; ".join(parts)


def extract(docx: Path) -> dict[str, str]:
    ch = chapter_id(docx)
    md = to_markdown(docx).splitlines()
    kp, sub, typ, qno = None, None, None, None
    types_seen: dict = {}
    out: dict[str, str] = {}
    i = 0
    while i < len(md):
        line = md[i]
        h = re.match(r"^#\s+(.*)$", line)
        if h:
            t = clean_md(h.group(1)).strip()
            if m := re.match(r"^知識點\s*([A-Z])", t):
                kp, sub, typ = m.group(1), None, None
            elif m := re.match(r"^([A-Z])\s*-\s*(\d+)\s*[：:]", t):
                sub, typ = f"{m.group(1)}-{m.group(2)}", None
            elif m := re.match(r"^題型\s*([一二三四五六七八九十]+)\s*[：:]", t):
                if not sub and kp:                                  # 知識點底下直接分題型：同 import_pdf.py，先補「F-0」
                    sub = f"{kp}-0"
                typ = f"T{cn_num(m.group(1))}"
                seen = types_seen.setdefault(sub, [])
                if typ in seen:                                    # 題型編號重複：同 import_pdf.py，改成最大編號＋1
                    typ = f"T{max(int(x[1:]) for x in seen) + 1}"
                seen.append(typ)
            i += 1; continue
        if m := re.match(r"^(\d{1,3})\.\s+", line):
            qno = int(m.group(1))
            if not sub and kp:                                  # 知識點底下直接出題：同 import_pdf.py 的「E-0」
                sub = f"{kp}-0"
        if "【答案】" in line and sub and qno:
            body = line.split("【答案】", 1)[1]
            j = i + 1
            while "【詳解】" not in body and "【證明】" not in body and "【解題】" not in body and j < len(md) and md[j].strip() and not re.match(r"^(\d{1,3})\.\s+|^#", md[j]):
                body += " " + md[j]; j += 1
            body = re.split(r"【詳解】|【證明】|【解題】", body)[0]
            if "![" in body:                                        # 舊式方程式圖片（wmf），抽不到文字
                i += 1; continue
            ans = split_parts(tex_of(clean_md(" ".join(clean_md(x) for x in body.split("\\\n")))))
            if r"\begin{" in body or r"\begin{" in ans:             # 方程組、陣列（例：遞迴式）轉出來的 LaTeX 不可靠：不收，畫面顯示答案圖、自評
                i += 1; continue
            # 有任何一小題沒有數字可填（奇偶函數、甲乙丙丁、無解…）就整題維持自評
            if any(not re.search(r"\d", re.sub(r"\\text\{[^}]*\}", "", re.sub(r"^\(\d+\)\s+", "", p))) for p in ans.split(" ;; ")):
                ans = "!" + ans
            qid = f"{ch}_{sub}_{typ or 'T0'}_{qno}"
            if ans and qid not in out:
                out[qid] = ans
        i += 1
    return out


def main():
    args = sys.argv[1:]
    merge = "--merge" in args
    files = [Path(a) for a in args if a != "--merge"]
    found: dict[str, str] = {}
    for f in files:
        found.update(extract(f))
    if not merge:
        for k, v in found.items():
            print(f"{k}\t{v}")
        return
    have = {l.split("\t", 1)[0] for l in ANSWERS.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")}
    new = {k: v for k, v in found.items() if k not in have}
    with ANSWERS.open("a", encoding="utf-8") as fh:
        for k, v in new.items():
            fh.write(f"{k}\t{v}\n")
    print(f"補進 {len(new)} 題（{len(found) - len(new)} 題已有人工轉寫，保留不動）")


if __name__ == "__main__":
    main()
