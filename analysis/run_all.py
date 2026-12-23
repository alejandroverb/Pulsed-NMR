"""Run the whole analysis in order."""
import runpy
from pathlib import Path

for script in ("gyromagnetic", "t1", "t2", "t2star", "rates"):
    print(f"\n== {script}.py")
    runpy.run_path(str(Path(__file__).with_name(script + ".py")), run_name="__main__")
