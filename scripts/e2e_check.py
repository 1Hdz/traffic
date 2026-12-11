# -*- coding: utf-8 -*-
"""端到端验证：登录拦截、各页面路由与模板渲染（使用 Django test client）。"""
from django.test import Client
from django.contrib.auth.models import User

client = Client()

# 1. 未登录访问首页应重定向到登录
r = client.get("/")
print("未登录首页 ->", r.status_code, "->", r.url if r.status_code == 302 else "")

# 2. 登录页可访问
r = client.get("/login/")
print("登录页 ->", r.status_code)

# 3. 登录后访问各页面
user = User.objects.get(username="admin")
client.force_login(user)

pages = [
    "/", "/vehicle/", "/card/", "/record/", "/anomaly/",
    "/gate/entry/", "/gate/exit/",
]
all_ok = True
for url in pages:
    r = client.get(url)
    flag = "OK" if r.status_code == 200 else "FAIL"
    if r.status_code != 200:
        all_ok = False
    print("%-14s -> %s [%s]" % (url, r.status_code, flag))

print("结果：", "全部页面正常" if all_ok else "存在异常页面")
