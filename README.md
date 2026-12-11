# 智慧停车管理系统

基于 Django 的智慧停车场 Web 管理系统，支持车牌自动识别进出场、自动计费、车辆与月卡管理、车位监控、记录与异常台账、ECharts 数据看板以及 Excel 导入导出。前端静态资源本地化，可在内网离线环境运行。

## 一、技术栈

| 层次 | 技术 |
| --- | --- |
| 后端框架 | Django 5.2（Python 3.10） |
| 数据库 | MySQL 8.0（PyMySQL 驱动） |
| 车牌识别 | HyperLPR3 0.1 + ONNX Runtime（CPU 推理） |
| 图像处理 | OpenCV、Pillow、NumPy |
| 前端 | Bootstrap 5.3、ECharts 5.5（本地静态资源） |
| 数据交换 | openpyxl（Excel 导入导出） |

## 二、功能模块

- **登录认证**：账号密码登录、图形验证码、登录状态拦截、注销。
- **数据看板**：今日进出场、在场车辆、占用率、今日收入、待处理异常等指标卡；近 7 日收入趋势、车型分布、24 小时进场分布图表。
- **车辆档案**：车辆增删改查、车牌格式校验、车型与车主信息、车辆照片。
- **月卡管理**：月卡办理与停用、有效期管理、到期自动失效、Excel 批量导入。
- **车辆入场**：摄像头抓拍、车牌自动识别、置信度判断、重复入场幂等、车位已满拦截、低置信人工确认。
- **车辆出场**：自动匹配入场记录、停车时长计算、自动计费、月卡车辆免费、无入场记录人工补录。
- **记录台账**：停车记录多条件筛选、分页、按筛选条件导出 Excel。
- **异常台账**：无入场记录、重复入场、低置信、车位已满等异常登记与人工标记处理。
- **操作日志**：关键业务动作自动记录操作人与时间。

## 三、项目结构

```
trainsificy/
├── manage.py
├── requirements.txt
├── config/                     # 项目配置
│   ├── settings.py             # 数据库、静态资源、业务参数
│   ├── urls.py
│   └── __init__.py             # PyMySQL 接入
├── app01/
│   ├── models.py               # 7 个数据模型
│   ├── forms.py                # 表单与校验
│   ├── urls.py                 # 路由
│   ├── views/                  # 视图（按模块拆分）
│   │   ├── auth_view.py        # 登录/验证码/注销
│   │   ├── dashboard.py        # 数据看板
│   │   ├── vehicle.py          # 车辆档案
│   │   ├── card.py             # 月卡管理
│   │   ├── gate.py             # 进出场与计费
│   │   ├── record.py           # 记录台账
│   │   └── anomaly.py          # 异常台账
│   ├── utils/                  # 工具层
│   │   ├── plate.py            # 车牌识别封装
│   │   ├── billing.py          # 计费纯函数
│   │   ├── captcha.py          # 验证码
│   │   ├── excel.py            # Excel 导入导出
│   │   ├── middleware.py       # 登录拦截
│   │   ├── response.py         # 统一 Ajax 响应
│   │   └── helpers.py          # 日志等通用方法
│   ├── templates/app01/        # 页面模板
│   └── migrations/
├── static/                     # 本地静态资源（Bootstrap/ECharts）
├── media/                      # 抓拍图与车辆照片
└── scripts/                    # 初始化与验证脚本
```

## 四、快速开始

### 1. 环境准备

- Python 3.10 及以上
- MySQL 8.0（服务运行中）

安装依赖：

```bash
pip install -r requirements.txt
```

### 2. 创建数据库

登录 MySQL，创建数据库（字符集 utf8mb4）：

```sql
CREATE DATABASE trainsificy DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
```

如数据库账号、密码或端口与默认不同，请修改 `config/settings.py` 中的 `DATABASES` 配置。

### 3. 执行数据库迁移

```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. 初始化基础数据

```bash
python manage.py shell < scripts/init_data.py
```

该脚本会创建超级用户、车场和默认计费规则，可重复执行。

### 5. 启动服务

```bash
python manage.py runserver
```

浏览器访问：`http://127.0.0.1:8000/`

## 五、默认账号

| 项目 | 值 |
| --- | --- |
| 用户名 | admin |
| 密码 | admin123 |

首次登录后请及时修改密码。

## 六、核心业务说明

### 计费规则（默认值，可在后台调整）

| 规则项 | 默认值 |
| --- | --- |
| 免费时长 | 15 分钟 |
| 计费单位 | 15 分钟 |
| 首小时价格 | 5 元 |
| 后续每小时 | 2 元 |
| 单日封顶 | 30 元 |

- 停车时长在免费时长内免收停车费。
- 跨自然日按每日分别计算并分别套用单日封顶。
- 月卡车辆在有效期内出场免收停车费。
- 计费逻辑集中在 `app01/utils/billing.py`，为独立纯函数，便于测试与复用。

### 车牌识别

- 识别器全局单例，仅在首次使用时加载 ONNX 模型，避免重复加载。
- 多块车牌时取置信度最高者；置信度低于阈值（默认 0.85）标记低置信并提示人工确认。
- 同一车牌在幂等窗口（默认 60 秒）内重复入场直接返回原记录，不产生重复数据。

### 摄像头使用

浏览器调用摄像头（getUserMedia）要求通过 `127.0.0.1` 或 HTTPS 访问，请勿使用普通局域网 IP 打开道闸页面。

## 七、脚本说明

`scripts/` 目录提供初始化、演示数据与自检脚本，均通过 `python manage.py shell < 脚本路径` 执行：

```bash
# 初始化超级用户、车场、计费规则
python manage.py shell < scripts/init_data.py
# 生成车辆、月卡、近 7 天记录、异常等演示数据（可重复执行）
python manage.py shell < scripts/demo_data.py
# 页面路由与模板渲染自检
python manage.py shell < scripts/e2e_check.py
# 进出场与计费业务链路自检
python manage.py shell < scripts/biz_check.py
```

> Windows PowerShell 不支持 `<` 输入重定向，可改用：
> `Get-Content scripts\demo_data.py -Raw | python manage.py shell`

## 八、常见问题

1. **HyperLPR3 首次导入较慢**：首次使用会自动下载约 12MB 的识别模型，下载完成后离线可用。`app01/utils/plate.py` 已处理 Windows 下 `HOMEPATH` 不含盘符导致模型路径随当前盘符变化的问题。
2. **摄像头无法开启**：确认通过 `127.0.0.1` 访问，并允许浏览器使用摄像头权限。
3. **数据库连接失败**：检查 MySQL 服务是否启动、数据库是否已创建、`settings.py` 中账号密码是否正确。
