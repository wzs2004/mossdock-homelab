
# -*- coding: utf-8 -*-
"""CSV -> 文献矩阵表 xlsx（含冻结、富文本、分类列、图片列）。

用法:
  python build_matrix_xlsx.py rows.csv out.xlsx [images.json]

rows.csv 需含以下列（顺序不限）:
  编号, 分类, 文献类型, 年份, 期刊/来源, 作者, 英文题名, 中文题名, DOI,
  材料, 制作方法, 刚度设置, 细胞模型, 实验方法, 实验结果, 结论,
  刚度—衰老方向, 方向说明, 局限, 备注
images.json: {"A1-01": "/path/to/A1-01.jpg", ...}（可选）
"""
import sys, os, csv, re, json, math, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.drawing.image import Image as XLImage

FONT = "微软雅黑"; NAVY = "1F3864"; RED = "C00000"; ZEBRA = "F7F9FC"; GRAY = "D9D9D9"
thin = Side(style="thin", color=GRAY)
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)

COLS = ["编号","分类","文献类型","年份","期刊/来源","作者","英文题名","中文题名","DOI",
        "材料","制作方法","刚度设置","细胞模型","实验方法","实验结果","结果图","结论",
        "刚度—衰老方向","方向说明","局限","备注"]
W = {"编号":8,"分类":18,"文献类型":8,"年份":6,"期刊/来源":18,"作者":20,"英文题名":30,"中文题名":22,
     "DOI":18,"材料":20,"制作方法":36,"刚度设置":26,"细胞模型":22,"实验方法":44,"实验结果":42,
     "结果图":34,"结论":46,"刚度—衰老方向":12,"方向说明":16,"局限":20,"备注":18}
DIRFILL = {"硬促衰老":("FCE4E4","9C0006"),"软促衰老":("DDEBF7","1F4E79"),
           "双向或非单调":("FFF2CC","7F6000"),"黏弹性主导":("E2EFDA","375623"),"其他":("FCE4D6","833C00")}
RICH = {"材料","制作方法","刚度设置","实验方法","实验结果","结论","局限","备注","方向说明"}
NUM = re.compile(r"(\d+(?:\.\d+)?\s*(?:kPa|Pa|MPa|GPa|%|倍|h|小时|天|min|分|μm|µm))")
MARK = re.compile(r"([①②③④⑤⑥])")

def cw(s): return sum(2 if ord(c) > 127 else 1 for c in str(s))
def nl(t, w):
    if not t: return 1
    return sum(max(1, math.ceil(cw(p) / max(w - 1.5, 4))) for p in str(t).split("\n"))

def rich(text):
    out = []
    for seg in re.split(r"([①②③④⑤⑥])", str(text)):
        if not seg: continue
        if MARK.fullmatch(seg):
            out.append(TextBlock(InlineFont(rFont=FONT, sz=9, b=True, color=NAVY), seg)); continue
        pos = 0
        for m in NUM.finditer(seg):
            if m.start() > pos:
                out.append(TextBlock(InlineFont(rFont=FONT, sz=9), seg[pos:m.start()]))
            out.append(TextBlock(InlineFont(rFont=FONT, sz=9, b=True, color=RED), m.group(0)))
            pos = m.end()
        if pos < len(seg):
            out.append(TextBlock(InlineFont(rFont=FONT, sz=9), seg[pos:]))
    return CellRichText(out) if out else text

def main(csv_path, out_path, img_path=None):
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8-sig")))
    imgs = json.load(open(img_path, encoding="utf-8")) if img_path and os.path.exists(img_path) else {}
    wb = Workbook()
    ws = wb.active; ws.title = "汇总表"
    n = len(COLS)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n)
    c = ws.cell(row=1, column=1, value="文献汇总表 · %d 篇" % len(rows))
    c.font = Font(name=FONT, size=15, bold=True, color=NAVY)
    c.alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[1].height = 34
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n)
    s = ws.cell(row=2, column=1, value="一行一篇。蓝色①②③④为实验步骤，红色加粗为原文关键数值。")
    s.font = Font(name=FONT, size=9, color="595959")
    s.alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[2].height = 20
    for j, h in enumerate(COLS, start=1):
        cell = ws.cell(row=3, column=j, value=h)
        cell.font = Font(name=FONT, size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[3].height = 42
    for i, r in enumerate(rows):
        rr = 4 + i; hmax = 1
        for j, h in enumerate(COLS, start=1):
            if h == "结果图":
                continue
            val = r.get(h, "")
            if h == "年份":
                try: val = int(val)
                except Exception: pass
            elif h in RICH and val:
                val = rich(val)
            cell = ws.cell(row=rr, column=j, value=val)
            cell.font = Font(name=FONT, size=9)
            cell.alignment = Alignment(vertical="top", wrap_text=True,
                horizontal="center" if h in ("编号","文献类型","年份","刚度—衰老方向") else "left")
            cell.border = BORDER
            if i % 2 == 1: cell.fill = PatternFill("solid", fgColor=ZEBRA)
            hmax = max(hmax, nl(r.get(h, ""), W[h]))
        ws.row_dimensions[rr].height = min(320, max(40, hmax * 11.5 + 8))
        ws.cell(row=rr, column=1).font = Font(name=FONT, size=10, bold=True)
        dc = ws.cell(row=rr, column=COLS.index("刚度—衰老方向") + 1)
        k = r.get("刚度—衰老方向", "")
        if k in DIRFILL:
            fa, fc = DIRFILL[k]
            dc.fill = PatternFill("solid", fgColor=fa)
            dc.font = Font(name=FONT, size=10, bold=True, color=fc)
        p = imgs.get(r.get("编号"))
        if p and os.path.exists(p):
            try:
                im = XLImage(p)
                w0 = 232.0
                im.width = w0
                im.height = im.height * (w0 / im.width) if im.width else im.height
                ws.add_image(im, get_column_letter(COLS.index("结果图") + 1) + str(rr))
                ws.row_dimensions[rr].height = max(ws.row_dimensions[rr].height, im.height * 0.75 + 14)
            except Exception:
                pass
    for j, h in enumerate(COLS, start=1):
        ws.column_dimensions[get_column_letter(j)].width = W[h]
    ws.freeze_panes = "B4"
    ws.auto_filter.ref = "A3:%s%d" % (get_column_letter(n), 3 + len(rows))
    ws.sheet_view.zoomScale = 85
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.print_title_rows = "1:3"
    wb.properties.creator = ""
    wb.properties.lastModifiedBy = ""
    wb.properties.title = ""
    wb.properties.description = ""
    wb.save(out_path)
    print("saved", out_path, "rows", len(rows), "images", len(ws._images))

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
