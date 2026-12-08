from pathlib import Path

fn = Path(r"C:\Users\danie\.kiro\crew\scratch\3b9157f7\fn.txt").read_text(encoding="utf-8-sig")

p = Path("app_v2.py")
t = p.read_text(encoding="utf-8")

anchor = """from constants import (  # noqa: E402
    get_input_videos_dir,
    get_preprocessed_dir,
)"""
assert anchor in t
t = t.replace(anchor, anchor + "\n\n\n" + fn + "\n\n", 1)

p.write_text(t, encoding="utf-8")
print("función restaurada")
