# -*- coding: utf-8 -*-
"""通用辅助：分页、操作日志。"""
from django.conf import settings
from django.core.paginator import Paginator


def paginate(request, queryset, page_size=None):
    """返回分页对象，翻页参数由 querystring 保留。"""
    size = page_size or settings.PAGE_SIZE
    page_no = request.GET.get("page", 1)
    return Paginator(queryset, size).get_page(page_no)


def log_operation(user, action, target="", detail=""):
    """记录操作日志。"""
    from app01.models import OperationLog

    OperationLog.objects.create(
        operator=user if (user and user.is_authenticated) else None,
        action=action,
        target=target,
        detail=detail,
    )
