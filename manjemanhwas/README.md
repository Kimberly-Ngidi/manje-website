# Manjemanhwas (manje) — local dev

This is a small Django app (`manje`) added to the `manjemanhwas` project. It provides a minimal MVP for publishing "manje" (webtoon/manhwa) series with chapters and page uploads.

Quick start (Windows PowerShell):

```powershell
# 1) Ensure virtualenv is active or use the project's venv Python:
C:/Users/Admin/Downloads/LOKSHIN-manhwas/.venv/Scripts/Activate.ps1

# 2) Install requirements (if not already):
pip install -r requirements.txt

# 3) Make migrations & migrate (already done if you ran the setup here):
C:/Users/Admin/Downloads/LOKSHIN-manhwas/.venv/Scripts/python.exe c:/Users/Admin/Downloads/LOKSHIN-manhwas/manjemanhwas/manage.py migrate

# 4) Create a superuser to access admin and upload pages:
C:/Users/Admin/Downloads/LOKSHIN-manhwas/.venv/Scripts/python.exe c:/Users/Admin/Downloads/LOKSHIN-manhwas/manjemanhwas/manage.py createsuperuser

# 5) Run the dev server:
C:/Users/Admin/Downloads/LOKSHIN-manhwas/.venv/Scripts/python.exe c:/Users/Admin/Downloads/LOKSHIN-manhwas/manjemanhwas/manage.py runserver
```

Media files are served from `media/` locally (see `manjemanhwas/settings.py`).

Next steps:
- Add creator-facing upload UI (non-admin)
- Add file size/type validation and bulk upload helpers
- Add tests and CI
