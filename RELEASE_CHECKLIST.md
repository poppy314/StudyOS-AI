# StudyOS AI 1.0 Release Checklist

## Automated verification

- [ ] Install dependencies from `requirements.txt`
- [ ] Run `python -m pytest`
- [ ] Build with `./build_release.ps1`
- [ ] Confirm `dist/StudyOS-AI/StudyOS-AI.exe` starts on Windows
- [ ] Confirm `_internal/PyQt6/Qt6/plugins/platforms/qwindows.dll` exists

## Manual smoke test

- [ ] Complete onboarding and reopen the application
- [ ] Load Demo Data from Settings
- [ ] Open Dashboard, Planner, Tasks, Vocabulary, Study Room and Statistics
- [ ] Create a backup, then validate restoration using that backup
- [ ] Export JSON, CSV and a Markdown growth report
- [ ] Confirm AI without a key switches to offline mode safely
- [ ] Confirm runtime data appears under `%LOCALAPPDATA%\StudyOS AI`

## Distribution

- [ ] Remove test databases and private API environment variables
- [ ] Record the Git commit and test count
- [ ] Zip the complete `dist/StudyOS-AI` folder, `README.md`, and this checklist
