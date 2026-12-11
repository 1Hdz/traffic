# -*- coding: utf-8 -*-
"""智慧停车管理系统数据模型，共 7 张表。"""
from datetime import date

from django.db import models
from django.contrib.auth.models import User


class VehicleType(models.TextChoices):
    FUEL = "fuel", "燃油车"
    NEW_ENERGY = "new_energy", "新能源车"
    OTHER = "other", "其他"


class VehicleStatus(models.TextChoices):
    ENABLED = "enabled", "启用"
    DISABLED = "disabled", "停用"


class CardStatus(models.TextChoices):
    VALID = "valid", "有效"
    EXPIRED = "expired", "已过期"
    DISABLED = "disabled", "已停用"


class RecordStatus(models.TextChoices):
    IN = "in", "在场"
    PAID = "paid", "已收费"
    FREE = "free", "免费"
    MONTHLY = "monthly", "月卡"
    ANOMALY = "anomaly", "异常"


class AnomalyType(models.TextChoices):
    NO_ENTRY = "no_entry", "无入场记录"
    DUPLICATE_ENTRY = "duplicate_entry", "重复入场"
    OVERTIME = "overtime", "超时未出场"
    LOW_CONF = "low_conf", "识别低置信"
    LOT_FULL = "lot_full", "车位已满"


class SourceType(models.TextChoices):
    AUTO = "auto", "自动识别"
    MANUAL = "manual", "人工录入"


class HandleStatus(models.TextChoices):
    PENDING = "pending", "待处理"
    HANDLED = "handled", "已处理"


class ParkingLot(models.Model):
    """车场。"""
    name = models.CharField("车场名称", max_length=64)
    total_spaces = models.PositiveIntegerField("总车位", default=100)
    address = models.CharField("地址", max_length=255, blank=True, default="")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "车场"
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class Vehicle(models.Model):
    """车辆档案。"""
    plate_no = models.CharField("车牌号", max_length=16, unique=True)
    owner = models.CharField("车主", max_length=32)
    phone = models.CharField("手机号", max_length=20, blank=True, default="")
    vehicle_type = models.CharField(
        "车型", max_length=16, choices=VehicleType.choices, default=VehicleType.FUEL
    )
    photo = models.ImageField("车辆照片", upload_to="vehicle/", blank=True, null=True)
    status = models.CharField(
        "状态", max_length=16, choices=VehicleStatus.choices, default=VehicleStatus.ENABLED
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "车辆"
        verbose_name_plural = verbose_name
        ordering = ["-id"]

    def __str__(self):
        return self.plate_no

    def has_valid_card(self, on_date=None):
        """是否持有有效期内的月卡。"""
        on_date = on_date or date.today()
        return self.monthly_cards.filter(
            status=CardStatus.VALID,
            start_date__lte=on_date,
            end_date__gte=on_date,
        ).exists()


class MonthlyCard(models.Model):
    """月卡。"""
    vehicle = models.ForeignKey(
        Vehicle, verbose_name="车辆", on_delete=models.CASCADE, related_name="monthly_cards"
    )
    start_date = models.DateField("生效日期")
    end_date = models.DateField("到期日期")
    amount = models.DecimalField("金额", max_digits=10, decimal_places=2, default=0)
    status = models.CharField(
        "状态", max_length=16, choices=CardStatus.choices, default=CardStatus.VALID
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "月卡"
        verbose_name_plural = verbose_name
        ordering = ["-id"]

    def __str__(self):
        return f"{self.vehicle.plate_no} 月卡"

    def is_active_on(self, on_date=None):
        on_date = on_date or date.today()
        return (
            self.status == CardStatus.VALID
            and self.start_date <= on_date <= self.end_date
        )


class BillingRule(models.Model):
    """计费规则（单例）。"""
    free_minutes = models.PositiveIntegerField("免费时长(分钟)", default=15)
    billing_unit_minutes = models.PositiveIntegerField("计费单位(分钟)", default=15)
    first_hour_price = models.DecimalField(
        "首小时单价", max_digits=8, decimal_places=2, default=5
    )
    later_hour_price = models.DecimalField(
        "后续每小时单价", max_digits=8, decimal_places=2, default=2
    )
    daily_cap = models.DecimalField(
        "单日封顶", max_digits=8, decimal_places=2, default=30
    )

    class Meta:
        verbose_name = "计费规则"
        verbose_name_plural = verbose_name

    def __str__(self):
        return "计费规则"

    @classmethod
    def get_rule(cls):
        rule = cls.objects.first()
        if rule is None:
            rule = cls.objects.create()
        return rule


class ParkingRecord(models.Model):
    """停车记录。"""
    plate_no = models.CharField("车牌号", max_length=16, db_index=True)
    vehicle = models.ForeignKey(
        Vehicle, verbose_name="车辆", on_delete=models.SET_NULL,
        blank=True, null=True, related_name="records",
    )
    entry_time = models.DateTimeField("入场时间", db_index=True)
    exit_time = models.DateTimeField("出场时间", blank=True, null=True)
    duration_minutes = models.PositiveIntegerField("停车时长(分钟)", blank=True, null=True)
    amount = models.DecimalField(
        "金额", max_digits=10, decimal_places=2, blank=True, null=True
    )
    billing_detail = models.TextField("计费明细", blank=True, default="")
    status = models.CharField(
        "状态", max_length=16, choices=RecordStatus.choices,
        default=RecordStatus.IN, db_index=True,
    )
    entry_image = models.ImageField("入口抓拍图", upload_to="entry/", blank=True, null=True)
    exit_image = models.ImageField("出口抓拍图", upload_to="exit/", blank=True, null=True)
    confidence = models.FloatField("识别置信度", blank=True, null=True)
    source = models.CharField(
        "来源", max_length=16, choices=SourceType.choices, default=SourceType.AUTO
    )
    operator = models.ForeignKey(
        User, verbose_name="操作员", on_delete=models.SET_NULL,
        blank=True, null=True, related_name="parking_records",
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "停车记录"
        verbose_name_plural = verbose_name
        ordering = ["-entry_time"]

    def __str__(self):
        return f"{self.plate_no} {self.get_status_display()}"


class Anomaly(models.Model):
    """异常台账。"""
    record = models.ForeignKey(
        ParkingRecord, verbose_name="关联记录", on_delete=models.SET_NULL,
        blank=True, null=True, related_name="anomalies",
    )
    plate_no = models.CharField("车牌号", max_length=16, blank=True, default="")
    anomaly_type = models.CharField(
        "异常类型", max_length=24, choices=AnomalyType.choices, db_index=True
    )
    description = models.CharField("说明", max_length=255, blank=True, default="")
    handle_status = models.CharField(
        "处理状态", max_length=16, choices=HandleStatus.choices,
        default=HandleStatus.PENDING,
    )
    handler = models.ForeignKey(
        User, verbose_name="处理人", on_delete=models.SET_NULL,
        blank=True, null=True, related_name="handled_anomalies",
    )
    handle_time = models.DateTimeField("处理时间", blank=True, null=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "异常"
        verbose_name_plural = verbose_name
        ordering = ["-id"]

    def __str__(self):
        return f"{self.plate_no} {self.get_anomaly_type_display()}"


class OperationLog(models.Model):
    """操作日志。"""
    operator = models.ForeignKey(
        User, verbose_name="操作人", on_delete=models.SET_NULL,
        blank=True, null=True, related_name="operation_logs",
    )
    action = models.CharField("动作", max_length=32)
    target = models.CharField("对象", max_length=64, blank=True, default="")
    detail = models.CharField("明细", max_length=255, blank=True, default="")
    created_at = models.DateTimeField("时间", auto_now_add=True)

    class Meta:
        verbose_name = "操作日志"
        verbose_name_plural = verbose_name
        ordering = ["-id"]

    def __str__(self):
        return f"{self.action} {self.target}"
