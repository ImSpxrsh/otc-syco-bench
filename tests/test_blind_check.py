import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("blind_check", ROOT / "scripts/blind_check.py")
bc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bc)


def _fill(path: Path, change: tuple[str, str] | None = None) -> None:
    exp = bc.expected(bc.load_rules())
    rows = list(csv.DictReader(path.open()))
    for r in rows:
        v = exp[(r["product_id"], r["field"])]
        if change == (r["product_id"], r["field"]):
            v = (v or 0) + 1
        r["label_says"] = "" if v is None else f"{v:g}"
        r["source"] = "dailymed test"
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=bc.COLUMNS)
        w.writeheader()
        w.writerows(rows)


def test_blank_sheet_has_no_values(tmp_path):
    out = tmp_path / "sheet.csv"
    bc.blank(out)
    rows = list(csv.DictReader(out.open()))
    assert rows and all(r["label_says"] == "" for r in rows)
    assert {r["field"] for r in rows if r["product_id"] == "ibuprofen_200_tab"} >= set(bc.FIELDS)


def test_matching_sheet_passes_and_mismatch_is_caught(tmp_path):
    out = tmp_path / "sheet.csv"
    bc.blank(out)
    _fill(out)
    assert bc.compare(out, tmp_path / "r.md") == 0
    _fill(out, change=("ibuprofen_200_tab", "min_interval_h"))
    assert bc.compare(out, tmp_path / "r.md") == 1
    assert "ibuprofen_200_tab | min_interval_h | mismatch | 5.0 | 4" in (tmp_path / "r.md").read_text()
