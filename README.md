### 框架示意：
```Plaintext
edu-vis-agent/
├── .env                    # 环境变量 (API Keys)
├── main.py                 # 程序入口 (CLI 交互界面)
├── config.py               # 全局配置 (模型参数、绘图保存路径等)——注：目前还未整合
├── src/                    # 核心源码
│   ├── __init__.py
│   ├── agent.py            # LangGraph 的图构建、State 定义
│   ├── llm.py              # LLM 初始化与连接封装 (Infly/OpenAI)
│   ├── memory.py           # 历史记录管理 (Checkpointer 预留)——注：目前还未启用
│   └── vision.py           # 视觉处理模块 (图片转Base64、路径解析)
├── tools/                  # 工具层 (未来可被自动生成模块替代)
│   ├── __init__.py
│   ├── registry.py         # 工具注册表 (管理所有可用工具)
│   └── plotting.py         # 具体的绘图工具实现 (matplotlib等)
├── auto_construct/         # 自动工具构建模块
│   ├── builder.py          # Meta-Agent: 负责写代码
│   └── verifier.py         # Evaluator: 负责逆向测试和评分
└── logs/                   # 存放运行日志和生成的图片
```

### .gitignore:
```Plaintext
# 忽略 Python 缓存
__pycache__/
*.pyc

# 忽略环境变量
.env

# 忽略生成的日志图片目录
logs/

# 忽略本地 IDE 配置
.vscode/
.idea/
```
