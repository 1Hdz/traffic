# -*- coding: utf-8 -*-
from django.urls import path

from app01 import views

urlpatterns = [
    # 认证
    path("login/", views.login_view),
    path("logout/", views.logout_view),
    path("captcha/image/", views.captcha_image),
    # 看板
    path("", views.dashboard),
    # 车辆档案
    path("vehicle/", views.vehicle_list),
    path("vehicle/table/", views.vehicle_table),
    path("vehicle/detail/", views.vehicle_detail),
    path("vehicle/save/", views.vehicle_save),
    path("vehicle/delete/", views.vehicle_delete),
    # 月卡
    path("card/", views.card_list),
    path("card/table/", views.card_table),
    path("card/detail/", views.card_detail),
    path("card/save/", views.card_save),
    path("card/delete/", views.card_delete),
    path("card/import/", views.card_import),
    # 入场 / 出场
    path("gate/entry/", views.gate_entry),
    path("gate/exit/", views.gate_exit),
    # 记录台账
    path("record/", views.record_list),
    path("record/export/", views.record_export),
    # 异常台账
    path("anomaly/", views.anomaly_list),
    path("anomaly/handle/", views.anomaly_handle),
]
