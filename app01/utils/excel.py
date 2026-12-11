# -*- coding: utf-8 -*-
"""Excel 导入导出（openpyxl）。"""
import io

from openpyxl import Workbook, load_workbook


def records_to_excel(records):
    """按当前筛选条件导出停车记录。"""
    wb = Workbook()
    ws = wb.active
    ws.title = "停车记录"
    ws.append(
        ["车牌号", "状态", "入场时间", "出场时间", "时长(分钟)", "金额(元)", "来源", "操作员"]
    )
    for record in records:
        ws.append(
            [
                record.plate_no,
                record.get_status_display(),
                record.entry_time.strftime("%Y-%m-%d %H:%M:%S") if record.entry_time else "",
                record.exit_time.strftime("%Y-%m-%d %H:%M:%S") if record.exit_time else "",
                record.duration_minutes or "",
                float(record.amount) if record.amount is not None else "",
                record.get_source_display(),
                record.operator.username if record.operator else "",
            ]
        )
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def parse_monthly_cards(data):
    """解析月卡导入文件，返回行列表：车牌、生效日期、到期日期、金额。"""
    wb = load_workbook(io.BytesIO(data), data_only=True)
    ws = wb.active
    return list(ws.iter_rows(min_row=2, values_only=True))
