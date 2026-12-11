# -*- coding: utf-8 -*-
"""停车计费纯函数：规则全部来自 BillingRule，视图层不写死。

规则：免费 N 分钟；首小时一个价；之后按小时计价；按计费单位向上取整；
单日封顶；跨天按自然日分别计算。
"""
import math
from datetime import datetime, timedelta, time as dtime
from decimal import Decimal

TWO_PLACES = Decimal("0.01")


def _round_up(minutes, unit):
    return math.ceil(minutes / unit) * unit


def _fee_for_day(day_minutes, rule):
    """计算单个自然日内的费用，返回 (费用, 取整后计费分钟)。"""
    if day_minutes <= 0:
        return Decimal("0.00"), 0
    rounded = _round_up(day_minutes, rule.billing_unit_minutes)
    if rounded <= 60:
        fee = Decimal(rule.first_hour_price)
    else:
        extra_minutes = rounded - 60
        extra_fee = (Decimal(extra_minutes) / Decimal(60)) * Decimal(
            rule.later_hour_price
        )
        fee = Decimal(rule.first_hour_price) + extra_fee
    cap = Decimal(rule.daily_cap)
    if fee > cap:
        fee = cap
    return fee.quantize(TWO_PLACES), rounded


def calculate_fee(entry_time, exit_time, rule):
    """按自然日切分计费，返回 (总金额 Decimal, 计费明细文本)。"""
    total_seconds = int((exit_time - entry_time).total_seconds())
    total_minutes = max(total_seconds // 60, 0)

    if total_minutes <= rule.free_minutes:
        return (
            Decimal("0.00"),
            f"停车 {total_minutes} 分钟，未超过免费时长 {rule.free_minutes} 分钟，免收停车费。",
        )

    details = []
    total_fee = Decimal("0.00")
    cursor = entry_time
    while cursor < exit_time:
        next_day = datetime.combine(cursor.date() + timedelta(days=1), dtime.min)
        seg_end = min(next_day, exit_time)
        seg_minutes = int((seg_end - cursor).total_seconds() // 60)
        fee, billed_minutes = _fee_for_day(seg_minutes, rule)
        details.append(
            f"{cursor.date()} {cursor:%H:%M}-{seg_end:%H:%M}，占用 {seg_minutes} 分钟，"
            f"按 {billed_minutes} 分钟计 {fee} 元"
        )
        total_fee += fee
        cursor = seg_end

    total_fee = total_fee.quantize(TWO_PLACES)
    detail = (
        f"共停车 {total_minutes} 分钟，超过免费时长 {rule.free_minutes} 分钟，"
        f"按自然日分别计费：" + "；".join(details) + f"；合计 {total_fee} 元。"
    )
    return total_fee, detail
