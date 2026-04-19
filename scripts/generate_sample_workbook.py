from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.hyperlink import Hyperlink


def build_sample_workbook(output_path: str | Path) -> Path:
    wb = Workbook()

    ws1 = wb.active
    ws1.title = "Exam1"

    # Title
    ws1.merge_cells("A1:H2")
    ws1["A1"] = "试题一 - 示例工作表"
    ws1["A1"].font = Font(size=16, bold=True)
    ws1["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws1["A1"].fill = PatternFill(fill_type="solid", fgColor="D9EAF7")

    # Instructions
    ws1.merge_cells("A4:H5")
    ws1["A4"] = "请根据下方信息完成操作。此区域模拟说明文字。"
    ws1["A4"].alignment = Alignment(wrap_text=True, vertical="center")

    # Button-like nav
    ws1["J2"] = "下一题"
    ws1["J2"].font = Font(bold=True)
    ws1["J2"].fill = PatternFill(fill_type="solid", fgColor="C6E0B4")
    ws1["J2"].hyperlink = Hyperlink(ref="J2", location="'Exam2'!A1", display="下一题")

    # Simulated flow region
    ws1.merge_cells("B10:C11")
    ws1["B10"] = "开始"
    ws1["B10"].alignment = Alignment(horizontal="center", vertical="center")
    ws1["B10"].fill = PatternFill(fill_type="solid", fgColor="FFF2CC")

    ws1.merge_cells("E10:F11")
    ws1["E10"] = "输入信息"
    ws1["E10"].alignment = Alignment(horizontal="center", vertical="center")
    ws1["E10"].fill = PatternFill(fill_type="solid", fgColor="FFF2CC")

    ws1.merge_cells("H10:I11")
    ws1["H10"] = "提交"
    ws1["H10"].alignment = Alignment(horizontal="center", vertical="center")
    ws1["H10"].fill = PatternFill(fill_type="solid", fgColor="FFF2CC")

    # Hidden / grouped details
    for row in range(20, 25):
        ws1[f"A{row}"] = f"详细说明第 {row - 19} 行"
        ws1.row_dimensions[row].hidden = True
        ws1.row_dimensions[row].outline_level = 1

    # Freeze panes
    ws1.freeze_panes = "A6"

    # Second sheet
    ws2 = wb.create_sheet("Exam2")
    ws2.merge_cells("A1:H2")
    ws2["A1"] = "试题二 - 示例工作表"
    ws2["A1"].font = Font(size=16, bold=True)
    ws2["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws2["A1"].fill = PatternFill(fill_type="solid", fgColor="FCE4D6")

    ws2["J2"] = "返回试题一"
    ws2["J2"].font = Font(bold=True)
    ws2["J2"].fill = PatternFill(fill_type="solid", fgColor="C6E0B4")
    ws2["J2"].hyperlink = Hyperlink(ref="J2", location="'Exam1'!A1", display="返回试题一")

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_file)
    return output_file


if __name__ == "__main__":
    out = build_sample_workbook("samples/input/sample_exam_workbook.xlsx")
    print(f"Sample workbook created at: {out}")
