# StudyOS AI

StudyOS AI 是一个供个人使用的桌面学习操作系统，目标是帮助用户管理长期学习目标，并逐步提供 AI 每日计划、智能词汇复习、学习资料管理、语言训练和成长统计能力。

当前版本已完成 **Sprint 1**，包含首次用户初始化、学习目标管理、Dashboard 首页、SQLite 连接管理和基础日志系统。AI 功能尚未接入。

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
├── ui/                     # 主窗口、Dashboard、Goals 和可复用组件
├── services/               # 用户资料与目标业务服务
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

## 当前功能

1. 首次运行创建用户资料，设置用户名和每日学习时间。
2. 默认创建 AI Project、English Speaking、Spanish Learning 和 Career Preparation 四个目标。
3. Dashboard 显示用户名、学习天数、每日学习时长和目标进度。
4. Goals 页面支持新增目标和更新完成进度。
5. 左侧导航已预留 Vocabulary、Study Room、Projects 和 Statistics。

## 下一步建议

1. 完善目标编辑、删除和归档能力。
2. 增加每日学习任务模型和任务完成记录。
3. 建立正式的数据库迁移执行器。
4. 增加 Dashboard 趋势图和近期任务区域。

AI 计划、词汇系统、PDF/TXT 管理、TTS、口语训练和大创项目空间建议在后续 Sprint 分阶段实现。
