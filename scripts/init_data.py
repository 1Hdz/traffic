# -*- coding: utf-8 -*-
"""初始化基础数据：超级用户、车场、计费规则。可重复执行。"""
from django.contrib.auth.models import User
from app01.models import ParkingLot, BillingRule

# 1. 超级用户
if not User.objects.filter(username="admin").exists():
    User.objects.create_superuser("admin", "admin@example.com", "admin123")
    print("创建超级用户 admin / admin123")
else:
    print("超级用户 admin 已存在")

# 2. 车场
lot, created = ParkingLot.objects.get_or_create(
    name="中心停车场",
    defaults={"total_spaces": 50, "address": "成都市"},
)
print(("创建" if created else "已存在") + "车场："
      + lot.name + "，总车位 " + str(lot.total_spaces))

# 3. 计费规则（不存在则按默认值创建）
rule = BillingRule.get_rule()
print("计费规则就绪：免费%d分钟，首小时%s元，后续%s元/小时，日封顶%s元" % (
    rule.free_minutes, rule.first_hour_price,
    rule.later_hour_price, rule.daily_cap,
))
