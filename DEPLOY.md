# 化工原材料价格查询系统 - 部署说明

## 当前状态

✅ **已完成**:
- Turso 云数据库配置完成
- 数据已存储到云端（东京节点）
- 应用可通过 Cloudflare Tunnel 访问

⚠️ **待完成**（需要手动操作）:
- Supabase 注册（需要邮箱验证）
- eu.org 域名（网站暂时无法访问）
- Render 部署（需要 GitHub 验证）

## 当前访问地址

**公网URL**: https://nov-nov-salon-sage.trycloudflare.com

## 账号信息

| 服务 | 用户名 | 邮箱 | 密码 |
|------|--------|------|------|
| Turso | rakion | hmily_py@hotmail.com | Puyan@520 |

## 手动部署指南

### 方案一：部署到 Render

1. **创建 GitHub 仓库**:
   - 访问 https://github.com/new
   - 仓库名: `chemical-price-app`
   - 上传 `/workspace/chemical-price-app` 目录下的所有文件

2. **在 Render 创建服务**:
   - 访问 https://dashboard.render.com
   - 点击 "New" → "Web Service"
   - 连接 GitHub 仓库
   - 设置环境变量:
     - `TURSO_URL`: https://chemical-price-rakion.aws-ap-northeast-1.turso.io
     - `TURSO_TOKEN`: (见 ACCOUNTS.md)

3. **部署完成**后获得永久URL

### 方案二：使用 Railway

1. 访问 https://railway.app
2. 使用 GitHub 登录
3. 创建新项目 → Deploy from GitHub repo
4. 添加环境变量

### 方案三：使用 Fly.io

```bash
# 安装 flyctl
curl -L https://fly.io/install.sh | sh

# 登录
fly auth login

# 部署
cd /workspace/chemical-price-app
fly launch
```

## 代码已准备就绪

所有代码位于: `/workspace/chemical-price-app/`

包含:
- `app.py` - Flask 应用主文件
- `models.py` - Turso 云数据库连接
- `scrapers/` - 数据爬虫
- `templates/` - 前端页面
- `requirements.txt` - Python 依赖
- `Procfile` - Render 部署配置
