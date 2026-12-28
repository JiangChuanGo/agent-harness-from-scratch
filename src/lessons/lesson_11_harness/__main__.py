from pathlib import Path
from tempfile import TemporaryDirectory

from .demo import NOTES_TASK, TASK, demo_model, notes_model
from .loop import run

with TemporaryDirectory() as folder:
    Path(folder, "notes.txt").write_text("周五前确认场地。\n联系人稍后补充。", encoding="utf-8")
    print(run(NOTES_TASK, notes_model, workspace=folder)[0])
print(run(TASK, demo_model)[0])
