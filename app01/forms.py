# -*- coding: utf-8 -*-
"""ModelForm 表单：车辆、月卡。"""
import re

from django import forms

from app01.models import Vehicle, MonthlyCard, CardStatus

# 中国车牌：普通 7 位 / 新能源 8 位
PLATE_PATTERN = re.compile(
    r"^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领]"
    r"[A-Z]([A-Z0-9]{5}|[A-Z0-9]{6})$"
)


class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ["plate_no", "owner", "phone", "vehicle_type", "photo"]
        widgets = {
            "plate_no": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "如 川A12345 / 川AD12345"}
            ),
            "owner": forms.TextInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "vehicle_type": forms.Select(attrs={"class": "form-select"}),
            "photo": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def clean_plate_no(self):
        plate = self.cleaned_data["plate_no"].strip().upper()
        if not PLATE_PATTERN.match(plate):
            raise forms.ValidationError("车牌号不符合中国车牌格式")
        return plate


class MonthlyCardForm(forms.ModelForm):
    class Meta:
        model = MonthlyCard
        fields = ["vehicle", "start_date", "end_date", "amount", "status"]
        widgets = {
            "vehicle": forms.Select(attrs={"class": "form-select"}),
            "start_date": forms.DateInput(
                attrs={"class": "form-control date-picker", "autocomplete": "off"}
            ),
            "end_date": forms.DateInput(
                attrs={"class": "form-control date-picker", "autocomplete": "off"}
            ),
            "amount": forms.NumberInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "到期日期不能早于生效日期")
        return cleaned
