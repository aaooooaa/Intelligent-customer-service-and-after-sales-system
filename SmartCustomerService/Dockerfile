# ============================================
# 多阶段构建：单镜像包含前端 + 后端
# ============================================

# ---- 阶段 1：构建 Vue 前端 ----
FROM node:18-alpine AS frontend-builder
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm install --registry=https://registry.npmmirror.com
COPY frontend/ ./
RUN npm run build

# ---- 阶段 2：Python 运行时 ----
FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn==21.2.0

# 复制后端代码
COPY backend/ .

# 复制前端构建产物到 Flask 的同级目录
COPY --from=frontend-builder /frontend/dist ./frontend_dist

# 创建上传目录
RUN mkdir -p uploads/products

# 环境变量
ENV SERVE_FRONTEND=true
ENV FLASK_ENV=production

EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:create_app()"]