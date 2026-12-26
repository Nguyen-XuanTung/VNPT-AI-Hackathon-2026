import importlib, sys, json
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "gen")]
from common import agree
KEY = {"h-1": "bang", "h-2": "bang", "h-3": "bang", "h-4": "bang", "h-5": "ghi", "h-6": "ghi", "h-7": "ghi", "h-8": "bang"}
for n in sys.argv[1:]:
    g = json.load(open(Path(__file__).parents[1] / "tasks" / n / "tests/gold.json", encoding="utf-8"))[KEY[n]]
    agree(n, json.loads(json.dumps(importlib.import_module("s" + n[-1]).res)), g)
