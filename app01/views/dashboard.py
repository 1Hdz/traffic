# -*- coding: utf-8 -*-
"""数据看板：指标卡 + ECharts 图表，数据全部来自数据库聚合。"""
import datetime as dt

from django.db.models import Count, Sum
from django.shortcuts import render

from app01.models import (
    Anomaly,
    HandleStatus,
    ParkingLot,
    ParkingRecord,
    RecordStatus,
    Vehicle,
    VehicleType,
)


def dashboard(request):
    today = dt.date.today()
    day_start = dt.datetime.combine(today, dt.time.min)
    day_end = dt.datetime.combine(today, dt.time.max)

    lot = ParkingLot.objects.first()
    total_spaces = lot.total_spaces if lot else 0
    in_count = ParkingRecord.objects.filter(status=RecordStatus.IN).count()
    entry_today = ParkingRecord.objects.filter(
        entry_time__gte=day_start, entry_time__lte=day_end
    ).count()
    exit_today = ParkingRecord.objects.filter(
        exit_time__gte=day_start, exit_time__lte=day_end
    ).count()
    income_today = (
        ParkingRecord.objects.filter(exit_time__date=today).aggregate(
            total=Sum("amount")
        )["total"]
        or 0
    )
    pending_anomaly = Anomaly.objects.filter(
        handle_status=HandleStatus.PENDING
    ).count()
    occupancy = round(in_count / total_spaces * 100, 1) if total_spaces else 0

    metrics = [
        ("今日入场", entry_today),
        ("今日出场", exit_today),
        ("在场车辆", f"{in_count}/{total_spaces}"),
        ("占用率", f"{occupancy}%"),
        ("今日收入(元)", float(income_today)),
        ("待处理异常", pending_anomaly),
    ]

    # 近 7 日收入趋势
    income_7d = []
    for i in range(6, -1, -1):
        day = today - dt.timedelta(days=i)
        total = (
            ParkingRecord.objects.filter(exit_time__date=day).aggregate(
                total=Sum("amount")
            )["total"]
            or 0
        )
        income_7d.append({"date": day.strftime("%m-%d"), "income": float(total)})

    # 车型分布
    type_rows = Vehicle.objects.values("vehicle_type").annotate(total=Count("id"))
    type_label = dict(VehicleType.choices)
    vehicle_pie = [
        {"name": type_label.get(row["vehicle_type"], row["vehicle_type"]),
         "value": row["total"]}
        for row in type_rows
    ]

    # 近 7 日 24 小时进场分布
    hour_data = [0] * 24
    week_ago = day_start - dt.timedelta(days=7)
    for row in ParkingRecord.objects.filter(
        entry_time__gte=week_ago
    ).values("entry_time"):
        hour_data[row["entry_time"].hour] += 1

    return render(
        request,
        "app01/dashboard.html",
        {
            "metrics": metrics,
            "income_7d": income_7d,
            "vehicle_pie": vehicle_pie,
            "hour_data": hour_data,
        },
    )
