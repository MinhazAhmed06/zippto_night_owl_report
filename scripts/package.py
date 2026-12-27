"""Package only intended public project files, with no customer or order records."""
from zipfile import ZipFile, ZIP_DEFLATED
from build import ROOT, LOCAL
LOCAL.mkdir(exist_ok=True)
files=[ROOT/f for f in ['README.md','.gitignore','.streamlit/config.toml','app.py','metrics.py',
                        'Dashboard.html','run_dashboard.sh','requirements.txt','analysis-requirements.txt']]
for glob in ['report/*.pdf','report/decision.png','outputs/*.csv','sql/*.sql','scripts/*.py','scripts/*.js','web/*.html']:
    files.extend(sorted(ROOT.glob(glob)))
path=LOCAL/'submission.zip'
with ZipFile(path,'w',compression=ZIP_DEFLATED) as z:
    for file in files:
        z.write(file,file.relative_to(ROOT))
with ZipFile(path) as z:
    assert z.testzip() is None
    assert not any(name.startswith(('local/','.venv/','.tmp/')) for name in z.namelist())
    print(f'{len(files)} project files packaged in {path.name}.')
