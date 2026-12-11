# -*- coding: utf-8 -*-
from app01.views.auth_view import captcha_image, login_view, logout_view
from app01.views.vehicle import (
    vehicle_delete,
    vehicle_detail,
    vehicle_list,
    vehicle_save,
    vehicle_table,
)
from app01.views.card import (
    card_delete,
    card_detail,
    card_import,
    card_list,
    card_save,
    card_table,
)
from app01.views.gate import gate_entry, gate_exit
from app01.views.record import record_export, record_list
from app01.views.anomaly import anomaly_handle, anomaly_list
from app01.views.dashboard import dashboard
