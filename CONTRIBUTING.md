# Contributing to StudyOS AI

Thank you for helping improve StudyOS AI. The project welcomes focused bug
fixes, tests, documentation, accessibility improvements, and small features
that preserve its local-first architecture.

## Development setup

```powershell
git clone https://github.com/poppy314/StudyOS-AI.git
cd StudyOS-AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:QT_QPA_PLATFORM="offscreen"
python -m pytest
```

Run the desktop application with `python main.py`.

## Contribution workflow

1. Search existing issues before opening a new one.
2. Create a branch from `master` using a descriptive name.
3. Keep database access in `database/` or `services/`, not UI classes.
4. Add or update tests for behavior changes.
5. Run the complete test suite and `git diff --check`.
6. Open a pull request describing the motivation, user impact, and checks.

Do not commit API keys, local databases, logs, build output, or personal study
data. OpenAI integration must remain optional and retain offline fallback.

## Reporting security issues

Do not disclose vulnerabilities in public issues. Follow [SECURITY.md](SECURITY.md).

By contributing, you agree that your contribution is licensed under
Apache-2.0.
