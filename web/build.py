"""Build a self-contained, offline HTML release from the engine's results."""
import base64
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def photo(name):
    for ext in ("jpg", "png"):
        path = HERE / "assets" / f"{name}.{ext}"
        if path.is_file():
            mime = "jpeg" if ext == "jpg" else ext
            return "data:image/" + mime + ";base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    return ""


def build():
    data = json.loads((HERE.parent / "outputs/dashboard.json").read_text(encoding="utf-8"))
    for key in ("test", "assumptions", "models", "daily", "slices", "capacity", "sensitivity", "curve", "ci_crc"):
        if not data.get(key):
            raise ValueError(f"Required dashboard series absent: {key}")
    if len(data["daily"]) != data["test"]["days"]:
        raise ValueError("Incomplete test period")
    outputs = HERE.parent / "outputs"
    release = json.loads((outputs / "v2.json").read_text(encoding="utf-8"))
    risk = next(r for r in json.loads((outputs / "results.json").read_text(encoding="utf-8"))["ablation"]
                if r["model"] == "boost" and r["ranking"] == "risk")
    if [s["id"] for s in release["scenarios"]] != ["reference", "shift"]:
        raise ValueError("Missing evaluation periods")
    for case in release["scenarios"]:
        if (len(case["daily"]) != case["days"] or len(case["queue"]) != case["daily"][-1]["lots"]
                or sum(r["savings_crc"] for r in case["daily"]) != case["savings_vs_challenger_crc"]
                or [r["k"] for r in case["capacity"]] != list(range(1, 31))):
            raise ValueError(f"Inconsistent simulation: {case['id']}")
    css = (HERE / "styles.css").read_text(encoding="utf-8")
    for tag, name in (("REG", "400Regular"), ("BOLD", "700Bold")):
        font = (HERE / "assets" / f"DMSans_{name}.ttf").read_bytes()
        css = css.replace("@@" + tag + "@@", base64.b64encode(font).decode("ascii"))
    license_text = (HERE / "assets/OFL.txt").read_text(encoding="utf-8").replace("--", "––")
    document = (HERE / "template.html").read_text(encoding="utf-8")
    for name in ("cold-chain", "logger"):
        image = photo(name)
        document = document.replace("@@" + name + "@@", image)
        if not image:
            document = document.replace('class="' + name + '"', 'class="' + name + '" hidden')
    document = (document.replace("@@CSS@@", css).replace("@@LICENSE@@", license_text)
                .replace("@@JS@@", (HERE / "app.js").read_text(encoding="utf-8")))
    for tag, content in (("DATA", data), ("V2", release), ("RISK", risk)):
        raw = json.dumps(content, allow_nan=False, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        document = document.replace("@@" + tag + "@@", raw.replace("<", r"\u003c"))
    out = HERE / "index.html"
    out.write_bytes(document.encode("utf-8"))
    print(f"web/index.html · {out.stat().st_size:,} bytes")


if __name__ == "__main__":
    build()
