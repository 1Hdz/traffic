# -*- coding: utf-8 -*-
"""查看当前各表数据量与样例。"""
from django.db.models import Count

from app01.models import (
    ParkingLot, Vehicle, MonthlyCard, BillingRule,
    ParkingRecord, Anomaly, OperationLog,
)

print("车场:", ParkingLot.objects.count(),
      list(ParkingLot.objects.values_list("name", "total_spaces")))
print("计费规则:", BillingRule.objects.count())
print("车辆:", Vehicle.objects.count(),
      list(Vehicle.objects.values_list("plate_no", flat=True)[:20]))
print("月卡:", MonthlyCard.objects.count())
print("停车记录:", ParkingRecord.objects.count())
print("异常:", Anomaly.objects.count())
print("操作日志:", OperationLog.objects.count())

print("\n记录状态分布:")
for row in ParkingRecord.objects.values("status").annotate(total=Count("id")):
    print(row)
