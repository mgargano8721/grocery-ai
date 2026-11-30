"""Build app/grocery-ai.html from src/app_template.html, the FoodKeeper table and the sample receipts.
Run from the repo root:  python src/build.py"""
import base64, json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
fk = (root / "data/foodkeeper_compact.json").read_text()
keys = json.loads((root / "samples/answer_keys.json").read_text())
short = {"A": "Harvest Lane", "B": "Capitol Fresh", "C": "Riverside (hard)"}
samples = []
for k in keys:
    m, d, y = k["purchase_date"].split("/"); y = int(y); y = y + 2000 if y < 100 else y
    k["purchase_iso"] = f"{y:04d}-{int(m):02d}-{int(d):02d}"
    jpg = (root / "samples" / k["file"].replace(".png", ".jpg")).read_bytes()
    samples.append({"id": k["id"], "short": short.get(k["id"], k["id"]),
                    "img": "data:image/jpeg;base64," + base64.b64encode(jpg).decode(), "key": k})
html = (root / "src/app_template.html").read_text()
html = html.replace("__FK__", fk.replace("<", "\\u003c")).replace(
    "__SAMPLES__", json.dumps(samples, separators=(",", ":")).replace("<", "\\u003c"))
(root / "app/grocery-ai.html").write_text(html)
print(f"wrote app/grocery-ai.html ({len(html):,} bytes)")
