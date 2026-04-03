# 数字分身技能 (Digital Twin Skill)

## 项目介绍

数字分身是一个基于个人真实工作数据构建的AI助手，能够模拟"我"的工作风格、技术规范、决策模式和沟通方式。通过整合飞书生态中的工作痕迹，创建一个真正能替"我"工作的AI分身。

## 核心功能

- **智能监控**: 监控飞书消息、文档、日历、任务
- **智能规划**: 基于信号优先级制定行动计划
- **智能执行**: 执行具体任务，与飞书API交互
- **个性化输出**: 模拟"我"的表达风格和决策逻辑
- **记忆系统**: 短期记忆和长期记忆管理
- **飞书CLI集成**: 支持官方飞书CLI工具

## 目录结构

```
digital-twin/
├── SKILL.md                    # 技能文档
├── README.md                   # 本文件
├── config.yaml                 # 配置模板
├── create_twin.py              # 创建分身脚本
├── run_twin.py                 # 运行分身脚本
├── requirements.txt            # Python依赖
└── src/                        # 核心模块
    ├── __init__.py             # 模块初始化
    ├── watcher.py              # Watcher Agent（观察者）
    ├── planner.py              # Planner Agent（规划者）
    ├── executor.py             # Executor Agent（执行者）
    ├── memory.py               # 记忆系统
    ├── persona.py              # 人格特质引擎
    └── feishu_client.py        # 飞书API客户端
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 安装飞书CLI（推荐）

```bash
# 安装lark-cli
npm install -g @larksuite/cli

# 安装相关Skills
npx skills add https://github.com/larksuite/cli -y -g

# 初始化应用配置
lark-cli config init --new

# 完成用户授权（可选）
lark-cli auth login
```

### 3. 创建数字分身

```bash
# 交互式创建
python create_twin.py

# 命令行创建
python create_twin.py --name "你的名字" --title "字节 2-1 后端工程师" --tags "INTJ,技术宅,甩锅高手"
```

### 4. 运行数字分身

```bash
python run_twin.py --slug your-name
```

## 配置说明

在 `config.yaml` 中配置：

- **work**: 工作能力配置（技术栈、代码风格、工作流程等）
- **persona**: 人格特质配置（5层结构）
- **data_sources**: 数据源配置（飞书、手动导入等）
- **memory**: 记忆系统配置
- **llm**: LLM配置
- **scheduler**: 调度配置
- **feishu_bot**: 飞书Bot配置

## 使用场景

1. **Code Review**: 用"我"的技术标准评审代码
2. **技术方案评审**: 用"我"的决策模式评估方案
3. **会议准备**: 自动整理议题和材料
4. **任务管理**: 跟踪任务进度，发送提醒
5. **日常沟通**: 用"我"的语气回复消息

## 管理命令

- `/create-twin` - 创建新的数字分身
- `/{slug}` - 调用完整分身（Persona + Work）
- `/{slug}-work` - 仅工作能力模式
- `/{slug}-persona` - 仅人格特质模式
- `/list-twins` - 列出所有分身
- `/twin-rollback` - 回滚到历史版本
- `/delete-twin` - 删除分身

## 技术实现

- **数据接入**: @larksuite/cli 官方CLI（推荐）或飞书API
- **向量存储**: ChromaDB / Milvus（长期记忆）
- **结构化存储**: SQLite（短期记忆）
- **LLM**: OpenAI / Claude / 豆包
- **Agent框架**: CrewAI / LangGraph
- **调度**: n8n（定时任务）
- **部署**: 服务器7×24小时运行

## 注意事项

1. **数据安全**: 确保个人数据隐私保护
2. **权限边界**: 明确分身的操作权限
3. **人工确认**: 重要操作需人工确认
4. **持续迭代**: 定期更新和优化分身

## 贡献与反馈

欢迎提交Issue和PR，一起完善数字分身系统！

## License

MIT
