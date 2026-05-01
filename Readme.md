# DataPulse - 面向业务结果的智能问数系统

## 项目简介

DataPulse 是一个基于技能（Skill）思想的智能问数系统，通过业务定义的技能完成数据分析工作流，直接输出面向业务需求的分析结果和可视化报告。
项目只有1000行代码！！！

## 用户的仅需的配置项：

1、数据库和数据表

2、skill设计

## 解决的问题

传统的智能问数存在以下问题：

1. 只能查询单一数据，缺乏完整的分析能力
2. 需要技术人员定制化开发工作流程
3. 业务人员不理解出错的问题和原因
4. 问数的结果逻辑难以迁移复用

本系统通过以下方式解决这些问题：

1. 业务人员可以通过 Skill 定义查数、取数的完整逻辑
2. 输出结果直接面向业务需求，提供数据分析逻辑和最终结果
3. 业务人员可根据问数的结果问题进行 Skill 调整优化
4. 通过 Skill 将问数逻辑沉淀，便于复用和迁移

## 示例报告

以下是系统生成的营收分析报告示例：

![xxx集团有限责任公司（合并）2025年度营收分析报告](./result/xxx集团有限责任公司（合并）2025年度营收分析报告.png)

## 项目结构

```
data_agent/
├── agent.py              # 核心 Agent 类，协调模型、数据库、技能和报告生成
├── main.py               # 主入口文件
├── skill.py              # Skill 数据结构和管理
├── models.py             # 大语言模型抽象层（支持 Minimax ）
├── database.py           # 数据库连接和查询
├── sql_generator.py      # SQL 生成器
├── report_generator.py   # HTML 报告生成（含 ECharts 图表）
├── config.json           # 配置文件
├── requirements.txt      # 依赖库
├── skills/               # 技能目录
│   ├── revenue_query/    # 营收查询技能
│   └── leak-camera-analysis/  # 泄漏摄像头分析技能
├── data/                 # 数据文件目录
├── result/               # 生成的报告结果
└── tests/                # 测试文件
```

## 核心功能

### 1. 技能系统

技能（Skill）是业务逻辑的封装，包含：

- 数据查询源（从哪张表查询）
- 查询数据的分析逻辑
- 分析结果的展示方式
- 参数定义和说明

### 2. 工具链

Agent 提供以下工具供模型调用：

- `list_skills` - 列出所有可用的分析技能
- `get_schema` - 获取数据库表结构
- `execute_query` - 执行 SQL 查询
- `generate_sql` - 根据技能生成 SQL
- `export_report` - 导出 HTML 分析报告

### 3. 工作流程

1. 用户发起查询
2. Agent 匹配最适合的 Skill
3. 获取数据表结构
4. 生成 SQL 并执行查询
5. 分析数据
6. 生成含 ECharts 图表的 HTML 报告

## 快速开始

### 1. 环境准备

安装依赖：

```bash
pip install -r requirements.txt
```

### 2. 数据库配置

项目需要 MySQL 数据库，可通过 Docker 快速部署：

```bash
docker run -d \
  --name mysql8 \
  -p 3306:3306 \
  -e MYSQL_ROOT_PASSWORD=admin \
  -v mysql_data:/var/lib/mysql \
  --restart=always \
  mysql:8.0
```

### 3. 配置文件

创建 `config.json` 配置文件：

```json
{
  "minimax": {
    "api_key": "",
    "base_url": "https://api.minimaxi.com/v1",
    "model_id": "MiniMax-M2.7"
  },
  "database": {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "admin",
    "database": "agent_test"
  },
  "default_model": "minimax"
}
```

### 4. 运行s

```bash
python main.py
```

## 技能开发

技能存储在 `skills/` 目录下，每个技能有独立的文件夹，包含 `SKILL.md` 定义文件。

技能定义示例：

```markdown
# Skill Name: 营收查询

## Description
查询和分析企业营收数据

## Parameters
- company_id: 公司ID
- year: 年份
- period: 分析周期（年度/季度/月度）

## SQL Template
SELECT ... FROM ... WHERE ...

## Analysis Logic
- 计算同比增长率
- 计算环比增长率
- 趋势分析
```

# DataPulse-Agent
