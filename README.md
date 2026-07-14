# StudyOS AI

StudyOS AI 是一个个人桌面学习操作系统，用于管理长期目标、每日任务、词汇复习、学习材料、学习时间和成长统计。Release 1.0 默认完全离线运行，也可以通过可替换的 Provider 接入 OpenAI。

当前版本：**1.0.0**

数据库 Schema：**v7**

支持平台：Windows（Python 3.10+）

[![Tests](https://github.com/poppy314/StudyOS-AI/actions/workflows/tests.yml/badge.svg)](https://github.com/poppy314/StudyOS-AI/actions/workflows/tests.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

本项目采用 [Apache License 2.0](LICENSE) 开源。欢迎阅读
[贡献指南](CONTRIBUTING.md)并通过 Issue 或 Pull Request 参与维护。

## Release 1.0 功能

- 首次启动引导和个人学习画像
- Dashboard、目标与任务管理
- English/Spanish 词库、CSV 导入和间隔复习
- TXT/Markdown Study Room、TTS 和学习 Session
- 本地规则 Planner、计划历史和任务反馈闭环
- 可选 OpenAI Provider，失败时自动切换离线模式
- 材料分析、推荐任务、Statistics 和 XP 等级系统
- 设置中心、Markdown 成长报告
- SQLite 备份与恢复、JSON/CSV 数据导出
- 一键生成本地 Demo 数据

## 开发环境运行

```powershell
cd "D:\01_Projects\StudyOS AI\StudyOS-AI"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

运行测试：

```powershell
python -m pytest
```

## OpenAI 配置

默认 Provider 为 Mock，不需要网络或 API Key。当前 PowerShell 会话可这样启用 OpenAI：

```powershell
$env:STUDYOS_AI_PROVIDER="openai"
$env:STUDYOS_AI_MODEL="gpt-5.4-mini"
$env:STUDYOS_AI_API_KEY="your-api-key"
python main.py
```

API Key 只从环境变量读取，不会写入数据库、设置文件、日志或导出数据。Settings 中保存的 Provider 偏好在下次启动生效，环境变量优先级更高。

## Backup、Restore 与 Export

在 **Settings → Data & Release Tools** 中可以：

- 创建经过 SQLite 完整性检查的 `.db` 备份。
- 恢复备份；覆盖前自动生成当前数据库的安全备份。
- 导出一个包含全部用户表的 UTF-8 JSON 文件。
- 将每张用户数据表导出为独立 UTF-8 CSV 文件。
- 为全新学习空间加载 Release 1.0 Demo 数据。

开发模式的数据位于项目目录。打包后的应用数据位于：

```text
%LOCALAPPDATA%\StudyOS AI\
├── studyos.db
├── logs\
├── backups\
└── exports\
```

## PyInstaller 打包

推荐使用提供的发布脚本，它会安装依赖、运行完整测试并生成单文件 Windows GUI 程序：

```powershell
.\build_release.ps1
```

输出为包含 Qt plugins 的 one-folder 发布目录：

```text
dist\StudyOS-AI\StudyOS-AI.exe
```

只在已经完成测试时跳过测试：

```powershell
.\build_release.ps1 -SkipTests
```

正式发布前按 [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) 完成人工冒烟检查。

## 项目结构

```text
StudyOS-AI/
├── main.py                 # 应用组装与生命周期
├── StudyOS-AI.spec         # PyInstaller 配置
├── build_release.ps1       # Release 构建脚本
├── config/                 # 运行时、日志与 AI 配置
├── database/               # SQLite 连接、模型和迁移
├── services/               # 业务、AI、备份、导出和报告服务
├── modules/                # 间隔复习等独立算法
├── ui/                     # PyQt6 页面与组件
├── resources/              # 静态资源
└── tests/                  # 自动化和发布回归测试
```

## 数据安全

- 所有个人学习数据默认只保存在本机 SQLite。
- 恢复前校验 SQLite 完整性和 StudyOS 核心表。
- 恢复数据库前自动备份现有数据。
- 导出可能包含个人学习内容，分享前请自行检查。
- 项目不会把 API Key 写入任何持久化文件。

## 后续方向

- 安装器与数字签名
- 自动更新和版本化迁移执行器
- 加密备份
- PDF 学习资料与更完整的可访问性支持
