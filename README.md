# 共享储物柜系统

基于 Python Flask 开发的完整共享储物柜管理系统，实现柜子管理、时段租用、扫码开柜、远程释放、押金收取、使用记录、故障报修等核心功能。

## 功能特性

### 核心功能
- **柜子管理**: 创建、编辑、删除柜子，支持多种尺寸
- **时段租用**: 按小时/按天灵活租用，自动计算费用
- **扫码开柜**: 生成临时二维码，安全便捷开门
- **远程释放**: 管理员可远程释放柜子
- **押金收取**: 在线缴纳/退还押金，保障双方权益
- **使用记录**: 完整记录每次使用情况
- **故障报修**: 一键报修，管理员及时处理

### 系统架构
- 后端: Python Flask
- 数据库: SQLite (可切换到 MySQL/PostgreSQL)
- 认证: JWT Token
- 前端: Bootstrap 5 + 原生 JavaScript

## 快速开始

### 环境要求
- Python 3.8+
- pip

### 安装步骤

1. **克隆项目并进入目录**
```bash
cd d:\中邮网院\42903
```

2. **创建虚拟环境**
```bash
python -m venv venv
```

3. **激活虚拟环境**
```bash
# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

4. **安装依赖**
```bash
pip install -r requirements.txt
```

5. **运行项目**
```bash
python run.py
```

6. **访问系统**
打开浏览器访问: http://localhost:5000

## 测试账户

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | admin123 |

## 项目结构

```
42903/
├── app/
│   ├── __init__.py          # Flask应用初始化
│   ├── api/
│   │   ├── __init__.py      # API蓝图
│   │   ├── auth.py          # 认证API
│   │   ├── lockers.py       # 柜子API
│   │   ├── orders.py        # 订单API
│   │   ├── payments.py      # 支付API
│   │   ├── faults.py        # 故障API
│   │   └── admin.py         # 管理员API
│   ├── models.py            # 数据模型
│   ├── services/
│   │   ├── __init__.py
│   │   ├── user_service.py  # 用户服务
│   │   ├── locker_service.py # 柜子服务
│   │   ├── order_service.py # 订单服务
│   │   ├── payment_service.py # 支付服务
│   │   └── fault_service.py # 故障服务
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── qr_generator.py  # 二维码生成
│   │   ├── order_generator.py # 订单号生成
│   │   └── time_utils.py    # 时间工具
│   ├── views/
│   │   └── __init__.py      # 页面路由
│   └── templates/           # HTML模板
├── config.py                # 配置文件
├── requirements.txt         # 依赖包
├── run.py                   # 启动脚本
└── README.md
```

## API 接口

### 认证接口
- `POST /api/auth/register` - 用户注册
- `POST /api/auth/login` - 用户登录
- `GET /api/auth/profile` - 获取用户信息
- `GET /api/auth/balance` - 获取余额

### 柜子接口
- `GET /api/lockers` - 获取柜子列表
- `GET /api/lockers/<id>` - 获取单个柜子
- `GET /api/lockers/stats` - 柜子统计

### 订单接口
- `POST /api/orders` - 创建订单
- `GET /api/orders` - 获取订单列表
- `POST /api/orders/<id>/qr` - 生成开门二维码
- `POST /api/orders/<id>/open` - 打开柜子
- `POST /api/orders/<id>/end` - 结束订单
- `POST /api/orders/<id>/pay` - 支付订单

### 支付接口
- `POST /api/payments/recharge` - 充值
- `POST /api/payments/deposit` - 缴纳押金
- `POST /api/payments/deposit/refund` - 退还押金
- `GET /api/payments/transactions` - 交易记录

### 故障接口
- `POST /api/faults` - 提交报修
- `GET /api/faults` - 获取报修列表
- `POST /api/faults/<id>/cancel` - 取消报修

### 管理员接口
- `GET /api/admin/users` - 用户列表
- `POST /api/admin/users/<id>/toggle-status` - 禁用/启用用户
- `POST /api/admin/lockers` - 添加柜子
- `PUT /api/admin/lockers/<id>` - 编辑柜子
- `DELETE /api/admin/lockers/<id>` - 删除柜子
- `POST /api/admin/lockers/<id>/repair` - 标记修复
- `POST /api/admin/orders/<id>/release` - 远程释放订单
- `POST /api/admin/faults/<id>/resolve` - 解决故障

## 配置说明

在 `config.py` 中可以修改以下配置:

```python
class Config:
    DEPOSIT_AMOUNT = 50.0      # 押金金额
    HOURLY_RATE = 5.0          # 每小时租金
    DAILY_RATE = 30.0          # 每天租金
    QR_CODE_EXPIRE_MINUTES = 5 # 二维码过期时间
    ADMIN_PASSWORD = 'admin123' # 默认管理员密码
```

## 数据库模型

- **User** - 用户表
- **Locker** - 柜子表
- **Order** - 订单表
- **UsageRecord** - 使用记录表
- **FaultReport** - 故障报告表
- **Transaction** - 交易记录表

## 工作流程

### 用户使用流程
1. 用户注册/登录
2. 缴纳押金 (50元)
3. 选择可用柜子，创建订单
4. 生成开门二维码
5. 扫码开门，使用储物柜
6. 结束订单，支付费用
7. 可退还押金

### 管理员流程
1. 登录管理后台
2. 管理柜子、用户、订单
3. 处理故障报修
4. 远程释放柜子
5. 查看统计数据

## 注意事项

1. 首次运行会自动创建数据库和初始化数据
2. 默认创建10个测试柜子 (LK-001 ~ LK-010)
3. 生产环境请修改 `SECRET_KEY` 和 `JWT_SECRET_KEY`
4. 建议使用 MySQL 或 PostgreSQL 替代 SQLite

## 许可证

MIT License
