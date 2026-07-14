# StudyOS AI

> Sprint 10 adds an optional OpenAI Provider, resilient local fallback, and Study Room material intelligence. Database schema remains version 6.

AI defaults to the offline Mock Provider. To enable OpenAI for a PowerShell session:

```powershell
$env:STUDYOS_AI_PROVIDER="openai"
$env:STUDYOS_AI_MODEL="gpt-5.4-mini"
$env:STUDYOS_AI_API_KEY="your-api-key"
$env:STUDYOS_AI_TIMEOUT="20"
$env:STUDYOS_AI_MAX_RETRIES="2"
python main.py
```

The API key is read only from the environment and is never stored by StudyOS AI.

> Sprint 9 adds task feedback, editable plans, plan history, response validation, and schema version 6.

> Sprint 8 adds the provider-neutral Learning Planner, offline rule planning, and plan-to-task workflow without changing schema version 5.

> Current release: Sprint 7 (Task Management, Dashboard 2.0, and Growth System), schema version 5.

StudyOS AI 是一个供个人使用的桌面学习操作系统，目标是帮助用户管理长期学习目标，并逐步提供 AI 每日计划、智能词汇复习、学习资料管理、语言训练和成长统计能力。

当前版本已完成 **Sprint 6**，包含用户与目标管理、词汇复习、Study Room、Dashboard 2.0，以及 Statistics 1.0。AI 功能尚未接入。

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
├── ui/                     # Dashboard、Goals、Vocabulary、Study Room
├── services/               # 用户、目标、词库、材料与 Session 服务
├── modules/                # 纯业务算法（含 spaced repetition）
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
5. 左侧导航已实现 Vocabulary，并预留 Study Room、Projects 和 Statistics。
6. CSV 导入 English/Spanish 词库并自动过滤重复单词。
7. 卡片式今日复习，支持 Forgot、Vague、Mastered 三种反馈。
8. 简化 SM-2 算法自动维护复习次数、难度因子、间隔及下次复习时间。
9. 导入 TXT/Markdown 学习资料，并在应用内阅读。
10. 选中英文或西班牙语单词，填写释义和例句后加入现有词库。
11. 使用系统 TTS 朗读当前材料。
12. 开始/结束学习 Session，记录材料、起止时间和学习时长。
13. Dashboard 联动今日/近 7 天学习、双语词库、复习、目标和 streak 数据。
14. 根据学习分钟、词汇复习和目标完成度动态计算 XP 与五级成长等级。
15. 显示最近学习活动和 matplotlib 七天学习趋势图。
16. Statistics 页面支持最近 7/30 天学习趋势与日期范围统计。
17. 展示词汇状态、复习次数、目标完成分析和学习类型占比。

## 下一步建议

1. 将目标、词汇复习和学习时长汇总到统一日历。
2. 建立正式的数据库迁移执行器。
3. 增加成就徽章和阶段里程碑。
4. 增加 Statistics 自定义日期选择和数据导出。

AI 计划、词汇系统、PDF/TXT 管理、TTS、口语训练和大创项目空间建议在后续 Sprint 分阶段实现。
