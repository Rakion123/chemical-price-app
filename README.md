# 化工原材料价格查询系统

一个从互联网爬取化工原材料价格并展示的网页应用。

## 🌐 访问地址

**公网访问**: https://impose-tiger-transactions-sin.trycloudflare.com

> 注意：这是免费的 Cloudflare Tunnel 地址，可能不够稳定。如需长期使用，建议部署到 Render 或 Railway。

## 📊 当前数据

- **产品种类**: 90+ 种化工原材料
- **价格记录**: 450+ 条
- **数据来源**: 生意社 (100ppi.com)
- **自动刷新**: 每小时自动爬取新数据

## ✨ 功能特性

1. **多数据源爬取** - 从生意社(100ppi.com)爬取化工原材料价格
2. **定时自动刷新** - 每小时自动更新数据
3. **历史数据存储** - SQLite存储，支持价格走势图表
4. **搜索过滤** - 支持按产品名称、规格搜索
5. **价格走势** - 点击产品查看30天价格走势图
6. **数据来源标识** - 清晰标注每条数据的来源网站
7. **响应式UI** - 现代化Bootstrap界面，支持移动端

## 🛠️ 技术栈

- **后端**: Flask + APScheduler + SQLite
- **爬虫**: Playwright (绕过安全检查)
- **前端**: Bootstrap 5 + Chart.js + 原生JS
- **内网穿透**: Cloudflare Tunnel

## 📁 项目结构

```
/workspace/chemical-price-app/
├── app.py              # Flask主应用 + 定时任务
├── models.py           # SQLite数据模型
├── scrapers/           # 爬虫模块
│   └── shengyishe.py   # 生意社爬虫(Playwright)
├── templates/
│   └── index.html      # 前端页面(Bootstrap)
├── static/js/
│   └── app.js          # 前端交互逻辑
├── data/
│   └── prices.db       # SQLite数据库
└── requirements.txt    # Python依赖
```

## 🚀 本地运行

```bash
# 安装依赖
pip install -r requirements.txt
pip install playwright
playwright install chromium

# 运行应用
python app.py
```

## 📝 API接口

| 接口 | 说明 |
|------|------|
| `GET /api/prices` | 获取价格列表 |
| `GET /api/products` | 获取产品列表 |
| `GET /api/products/{id}/history` | 获取产品历史价格 |
| `GET /api/stats` | 获取统计数据 |
| `POST /api/scrape` | 手动触发爬取 |

## 🔧 免费部署方案

### 方案一：Cloudflare Tunnel（当前使用）
- 完全免费，无需注册
- 自动生成公网URL
- 无稳定性保证

### 方案二：Render（推荐长期使用）
1. 注册 GitHub 账号
2. 将代码推送到 GitHub 仓库
3. 在 Render 连接 GitHub 仓库
4. 自动部署，获得稳定域名

### 方案三：eu.org 免费域名
1. 访问 https://nic.eu.org 注册
2. 申请免费域名 (xxx.eu.org)
3. 配置DNS指向服务器

## ⚠️ 注意事项

- 爬虫使用 Playwright 模拟真实浏览器，可绕过基本的安全检查
- 数据仅供学习参考，请勿用于商业目的
- 请遵守目标网站的服务条款

## 📧 账号信息（已注册）

- **邮箱**: Hmily_py@hotmail.com
- **密码**: Cj@123456
- **状态**: 部分服务需要邮箱验证才能完成注册
