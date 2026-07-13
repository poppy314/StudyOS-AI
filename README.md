# StudyOS AI

StudyOS AI 是一个供个人使用的桌面学习操作系统，目标是帮助用户管理长期学习目标，并逐步提供 AI 每日计划、智能词汇复习、学习资料管理、语言训练和成长统计能力。

当前版本处于 **Sprint 0**，仅包含工程架构、基础窗口、SQLite 连接管理和日志系统，不包含具体学习业务功能。

## 环境要求

- Python 3.10+
- Windows、macOS 或 Linux 桌面环境

## 安装与运行

以下示例使用 Windows PowerShell：

```powershell
cd "D:\01_Projects\StudyOS AI\StudyOS-AI"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

程序首次启动会自动创建：

- `studyos.db`：本地 SQLite 数据库
- `logs/studyos.log`：滚动日志文件

## 运行测试

```powershell
python -m pytest
```

## 项目结构

```text
StudyOS-AI/
├── main.py                 # 应用入口与生命周期管理
├── requirements.txt        # Python 依赖
├── README.md               # 项目说明
├── config/                 # 应用设置和日志配置
├── database/               # SQLite 连接和基础模型
├── ui/                     # 主窗口和可复用组件
├── services/               # 应用服务扩展点
├── modules/                # 业务模块扩展点
├── resources/              # 静态资源
├── tests/                  # 自动化测试
└── logs/                   # 运行日志
```

## 架构约定

- `main.py` 只负责组合基础设施和启动 GUI。
- 配置、数据库、界面、应用服务和业务模块相互分离。
- SQLite 由 `DatabaseManager` 统一管理连接与事务。
- 日志同时输出到控制台和滚动文件。
- 后续耗时的 AI、TTS 和资料处理任务应在 Qt 工作线程中执行，避免阻塞界面。

## Sprint 1 建议

1. 建立长期学习目标与每日任务的领域模型和 SQLite 表结构。
2. 引入轻量数据库迁移机制。
3. 实现目标与任务的最小 CRUD 界面。
4. 定义可替换的 AI 学习计划服务接口，暂不绑定具体模型供应商。

词汇系统、艾宾浩斯复习、PDF/TXT 管理、TTS、口语训练、Dashboard 和大创项目空间建议在后续 Sprint 分阶段实现。
