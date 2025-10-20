# 工资量级结算平台

一个基于 FastAPI（后端）和 Vue.js（前端）构建的综合性工资管理系统，用于管理员工工资记录、项目、部门以及基于角色的用户认证访问控制。

## 🚀 系统功能

- **用户管理**：基于角色的访问控制（管理员、领导、普通用户）
- **工资记录管理**：管理员工工资数据，支持 Excel 导入/导出
- **项目管理**：通过项目和部门组织员工
- **员工级别管理**：P1-P6 级别工资计算体系
- **身份认证**：基于 JWT 的安全认证机制
- **数据导入/导出**：支持 Excel 文件批量操作
- **仪表盘**：全面的数据分析和报表功能

## 📋 系统要求

### 后端
- Python 3.8+
- FastAPI
- SQLAlchemy
- Pydantic
- Python-jose (JWT)
- Openpyxl (Excel 支持)
- Uvicorn

### 前端
- Node.js 16+
- Vue 3
- Vite
- Element Plus UI
- Pinia (状态管理)
- Vue Router
- Axios

## 🛠️ 安装与配置

### 1. 克隆仓库
```bash
git clone <仓库地址>
cd payment_work
```

### 2. 后端配置

```bash
cd backend
pip install -r requirements.txt  # 安装依赖
python start.py                    # 初始化数据库并启动服务器
```

后端服务器将在 `http://127.0.0.1:8000` 启动

### 3. 前端配置

```bash
cd frontend
npm install       # 安装依赖
npm run dev       # 启动开发服务器
```

前端将在 `http://localhost:3000` 启动

## 📁 项目结构

```
payment_work/
├── backend/
│   ├── main.py              # FastAPI 应用主程序，包含所有 API 端点
│   ├── models.py            # SQLAlchemy 数据库模型
│   ├── schemas.py           # Pydantic 数据验证模型
│   ├── auth.py              # 身份认证逻辑
│   ├── database.py          # 数据库配置
│   ├── utils.py             # 工具函数
│   ├── init_db.py           # 数据库初始化
│   └── salary.db            # SQLite 数据库（自动创建）
│
├── frontend/
│   ├── src/
│   │   ├── views/           # 页面组件
│   │   │   ├── Dashboard.vue      # 仪表盘
│   │   │   ├── Login.vue          # 登录页
│   │   │   ├── SalaryRecords.vue  # 工资记录
│   │   │   ├── Projects.vue       # 项目管理
│   │   │   └── ...
│   │   ├── stores/          # Pinia 状态管理
│   │   ├── router/          # Vue Router 配置
│   │   ├── utils/           # 工具函数
│   │   └── main.js          # 应用入口
│   ├── vite.config.js       # Vite 配置
│   └── package.json
│
└── README.md
```

## 🔧 配置说明

### 环境变量

后端配置（可在 `main.py` 中修改）：
- 数据库 URL：默认使用 SQLite (`sqlite:///salary.db`)
- JWT 密钥：自动生成，30分钟过期
- CORS 源：默认配置为 `http://localhost:3000`

### 数据库模型

系统使用以下主要实体：
- **用户（Users）**：管理员、领导、普通用户角色
- **工资记录（Salary Records）**：与员工和项目关联
- **项目（Projects）**：项目管理与组织
- **部门（Departments）**：组织架构
- **员工级别（Employee Level Rates）**：P1-P6 工资级别
- **系统设置（System Settings）**：配置参数

## 🎯 用户角色

- **管理员（ADMIN）**：全系统访问权限
  - 用户管理
  - 系统设置
  - 所有数据操作

- **领导（LEADER）**：部门/项目管理权限
  - 查看团队工资
  - 管理部门数据
  - 生成报表

- **普通用户（USER）**：基础员工权限
  - 查看个人工资记录
  - 提交工时
  - 基础仪表盘访问

## 📊 API 接口

### 身份认证
- `POST /api/login` - 用户登录
- `POST /api/logout` - 用户登出

### 用户管理
- `GET /api/users` - 获取用户列表
- `POST /api/users` - 创建新用户
- `PUT /api/users/{id}` - 更新用户
- `DELETE /api/users/{id}` - 删除用户

### 工资记录
- `GET /api/salary` - 获取工资记录列表
- `POST /api/salary` - 创建工资记录
- `PUT /api/salary/{id}` - 更新工资记录
- `DELETE /api/salary/{id}` - 删除工资记录
- `POST /api/salary/import` - 从 Excel 导入
- `GET /api/salary/export` - 导出至 Excel

### 项目管理
- `GET /api/projects` - 获取项目列表
- `POST /api/projects` - 创建项目
- `PUT /api/projects/{id}` - 更新项目
- `DELETE /api/projects/{id}` - 删除项目

### 部门管理
- `GET /api/departments` - 获取部门列表
- `POST /api/departments` - 创建部门
- `PUT /api/departments/{id}` - 更新部门
- `DELETE /api/departments/{id}` - 删除部门

### 仪表盘
- `GET /api/dashboard/stats` - 获取仪表盘统计数据

## 💻 开发命令

### 后端
```bash
cd backend
python start.py          # 启动开发服务器
```

### 前端
```bash
cd frontend
npm run dev              # 开发服务器
npm run build            # 生产构建
npm run preview          # 预览生产构建
npm run lint             # 代码检查
```

## 🔒 安全特性

- JWT 令牌认证
- 基于角色的访问控制
- CORS 保护
- SQL 注入防护（SQLAlchemy ORM）
- 输入验证（Pydantic schemas）

## 📈 使用指南

1. **登录**：访问 `http://localhost:3000` 并使用您的凭据登录
2. **仪表盘**：查看工资统计和报表
3. **记录管理**：添加、编辑或删除工资记录
4. **导入/导出**：使用 Excel 文件进行批量数据操作
5. **用户管理**：（仅管理员）管理系统用户和权限

## 🐛 故障排除

### 常见问题

1. **数据库连接错误**
   - 确保 `salary.db` 存在于 backend 目录中
   - 运行 `python init_db.py` 初始化数据库

2. **CORS 错误**
   - 检查前端是否运行在 `http://localhost:3000`
   - 验证 `main.py` 中的 CORS 配置

3. **认证问题**
   - JWT 令牌 30 分钟后过期
   - 清除浏览器缓存并重新登录

4. **Excel 导入问题**
   - 确保 Excel 文件格式符合预期的架构
   - 检查 Excel 文件中的列标题

## 🤝 贡献指南

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交您的更改 (`git commit -m '添加一些很棒的功能'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

## 📝 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 技术支持

如需支持和提问，请联系开发团队或在仓库中创建 issue。

## 🔄 更新日志

### 版本历史
- **v1.0.0**：初始版本，包含基础工资管理功能
- **v1.1.0**：添加 Excel 导入/导出功能
- **v1.2.0**：增强仪表盘数据分析功能
- **v1.3.0**：改进基于角色的访问控制

---

使用 ❤️ 基于 FastAPI 和 Vue.js 构建