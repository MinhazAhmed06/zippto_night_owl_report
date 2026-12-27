"""Smoke test the published app with only the files in the submission zip."""
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import os
import re
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
with TemporaryDirectory(dir=root/'local') as tmp:
    folder=Path(tmp)
    with ZipFile(root/'local'/'submission.zip') as z:
        assert all(not Path(p).is_absolute() and '..' not in Path(p).parts for p in z.namelist())
        z.extractall(folder)
    for target in re.findall(r'\]\(([^)]+)\)', (folder/'README.md').read_text(encoding='utf-8')):
        assert target.startswith('https://') or (folder/target).is_file(),target
    subprocess.run([sys.executable,'-c',"""
from streamlit.testing.v1 import AppTest
from pathlib import Path
import re
app=AppTest.from_file('app.py',default_timeout=20).run()
assert not app.exception,app.exception
assert len(app.get('download_button'))==4
assert [m.value for m in app.metric]==['29,343','₹13,940,154.26','₹475.08','−₹21.52','85.72%','80.31%']
app.selectbox[0].set_value('Hyderabad').run()
assert not app.exception and app.metric[3].value=='−₹52.14'
for s,v in zip(app.selectbox[:4],['All','Day','All','All']):
    s.set_value(v)
app.run()
assert not app.exception and app.metric[3].value=='₹97.17'
app.chat_input[0].set_value('experiment lift').run()
assert '14.85%' in app.text[-1].value
print('Clean deployment test passed for README links, default KPIs, downloads, Hyderabad, day and chat.')
"""],cwd=folder,check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
