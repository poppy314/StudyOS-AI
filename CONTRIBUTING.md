# Contributing to StudyOS AI

Focused bug fixes, tests, documentation, accessibility improvements, and
features that preserve the local-first architecture are welcome.

## Setup

```powershell
git clone https://github.com/poppy314/StudyOS-AI.git
cd StudyOS-AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:QT_QPA_PLATFORM="offscreen"
python -m pytest
```

## Pull requests

1. Search existing issues and create a focused branch from `master`.
2. Keep persistence and business logic in `database/` and `services/`.
3. Add tests and run the complete suite plus `git diff --check`.
4. Explain motivation, user impact, and validation in the pull request.

Never commit API keys, local databases, logs, build output, or personal study
data. AI integration must remain optional and retain offline fallback.

Security issues must be reported privately as described in [SECURITY.md](SECURITY.md).
Contributions are accepted under the MIT License.
