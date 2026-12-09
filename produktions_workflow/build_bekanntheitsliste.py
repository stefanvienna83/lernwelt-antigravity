"""Build merged bekanntheitsliste.json from Bekanntheitsliste_Entwurf and Lernwelt_Datenbank.

Uses only Python standard library (zipfile + xml.etree.ElementTree) so no
third-party Excel packages are required.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Tuple

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}

VALID_STAGES = {"2-3", "4-5", "6-7", "8-10", "immer", "nein", "vermeiden"}


def _col_idx(ref: str) -> int:
    m = re.match(r"([A-Z]+)", ref)
    if not m:
        return 0
    idx = 0
    for ch in m.group(1):
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def read_xlsx_sheet(path: Path, sheet_name: str) -> List[List[str]]:
    """Read all rows of a named sheet from an .xlsx file as lists of strings."""
    with zipfile.ZipFile(path) as z:
        shared: List[str] = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", NS):
                shared.append(
                    "".join(
                        t.text or ""
                        for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
                    )
                )
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rmap = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels}

        target_path: Optional[str] = None
        for sh in wb.findall(".//m:sheet", NS):
            if sh.attrib.get("name") == sheet_name:
                rid = sh.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
                t = rmap[rid].lstrip("/")
                target_path = t if t.startswith("xl/") else f"xl/{t}"
                break
        if not target_path:
            raise ValueError(f"Sheet '{sheet_name}' not found in {path}")

        ws = ET.fromstring(z.read(target_path))
        result: List[List[str]] = []
        for r in ws.findall(".//m:sheetData/m:row", NS):
            cells: Dict[int, str] = {}
            for c in r.findall("m:c", NS):
                ci = _col_idx(c.attrib["r"])
                t = c.attrib.get("t")
                v = c.find("m:v", NS)
                val = ""
                if t == "s" and v is not None and v.text is not None:
                    val = shared[int(v.text)]
                elif t == "inlineStr":
                    val = "".join(
                        x.text or ""
                        for x in c.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
                    )
                elif v is not None and v.text is not None:
                    val = v.text
                cells[ci] = val
            if cells:
                maxc = max(cells)
                result.append([cells.get(i, "") for i in range(maxc + 1)])
        return result


def normalize_stage(raw: str) -> str:
    """Normalize age stage strings and recover Excel date-converted age bands."""
    s = (raw or "").strip()
    if not s or s in {"-", "–", "—"}:
        return ""

    # Recover Excel date serials (e.g. 46303 -> 2026-10-08 -> '8-10')
    if re.fullmatch(r"\d+(\.0+)?", s):
        num = int(float(s))
        if 30000 <= num <= 65000:
            d = datetime.date(1899, 12, 30) + datetime.timedelta(days=num)
            pair = {d.day, d.month}
            if pair == {2, 3}:
                return "2-3"
            if pair == {4, 5}:
                return "4-5"
            if pair == {6, 7}:
                return "6-7"
            if pair == {8, 10}:
                return "8-10"
        return ""

    low = s.lower().replace("–", "-").replace("—", "-").replace(" ", "")
    if low == "ok":
        return "ok"
    if low in VALID_STAGES:
        return low
    # Handle variants like "ab6-7" or "2-3jahre"
    for band in ("2-3", "4-5", "6-7", "8-10"):
        if band in low:
            return band
    for kw in ("vermeiden", "immer", "nein"):
        if kw in low:
            return kw
    return ""


def build_merged_list(
    bekanntheitsliste_xlsx: Path,
    datenbank_xlsx: Path,
    out_json: Path,
) -> Tuple[int, int]:
    """Merge Bekanntheitsliste_Entwurf (Liste) + Lernwelt_Datenbank (Wortentscheidungen)."""
    entries: Dict[str, dict] = {}
    date_fixes = 0

    # 1. Load Bekanntheitsliste_Entwurf -> Liste
    rows_liste = read_xlsx_sheet(bekanntheitsliste_xlsx, "Liste")
    for row in rows_liste[1:]:
        wort = (row[0] if len(row) > 0 else "").strip()
        if not wort:
            continue
        raw_b = row[1] if len(row) > 1 else ""
        kurzerkl = (row[2] if len(row) > 2 else "").strip()
        ersatz = (row[3] if len(row) > 3 else "").strip()
        bereich = (row[4] if len(row) > 4 else "").strip()
        anmerkung = (row[5] if len(row) > 5 else "").strip()
        raw_i = row[8] if len(row) > 8 else ""

        if re.fullmatch(r"\d+(\.0+)?", (raw_b or "").strip()) or re.fullmatch(
            r"\d+(\.0+)?", (raw_i or "").strip()
        ):
            date_fixes += 1

        st_b = normalize_stage(raw_b)
        st_i = normalize_stage(raw_i)
        stufe = st_i if (st_i and st_i != "ok") else st_b
        if not stufe:
            continue

        key = wort.lower()
        entries[key] = {
            "wort": wort,
            "stufe": stufe,
            "kurzerklaerung": "" if kurzerkl in {"-", "–"} else kurzerkl,
            "ersatz": "" if ersatz in {"-", "–"} else ersatz,
            "bereich": bereich,
            "anmerkung": anmerkung,
            "quelle": "Bekanntheitsliste_Entwurf",
        }

    # 2. Override / augment with Lernwelt_Datenbank -> Wortentscheidungen
    rows_we = read_xlsx_sheet(datenbank_xlsx, "Wortentscheidungen")
    for row in rows_we[1:]:
        wort = (row[0] if len(row) > 0 else "").strip()
        if not wort:
            continue
        raw_ihre = row[3] if len(row) > 3 else ""
        if re.fullmatch(r"\d+(\.0+)?", (raw_ihre or "").strip()):
            date_fixes += 1
        st_ihre = normalize_stage(raw_ihre)
        if not st_ihre or st_ihre == "ok":
            continue

        key = wort.lower()
        if key in entries:
            entries[key]["stufe"] = st_ihre
            entries[key]["quelle"] = "Bekanntheitsliste_Entwurf + Wortentscheidungen"
        else:
            entries[key] = {
                "wort": wort,
                "stufe": st_ihre,
                "kurzerklaerung": "",
                "ersatz": "",
                "bereich": "",
                "anmerkung": "",
                "quelle": "Wortentscheidungen",
            }

    # Explicit skill rule: "Herz" gilt ab 2-3 als bekannt
    if "herz" not in entries:
        entries["herz"] = {
            "wort": "Herz",
            "stufe": "2-3",
            "kurzerklaerung": "",
            "ersatz": "",
            "bereich": "Körper",
            "anmerkung": "Skill-Regel: ab 2-3 bekannt",
            "quelle": "Skill-Regel",
        }

    payload = {
        "meta": {
            "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "sources": [str(bekanntheitsliste_xlsx.name), str(datenbank_xlsx.name)],
            "total_entries": len(entries),
            "excel_date_fixes": date_fixes,
        },
        "entries": dict(sorted(entries.items())),
    }

    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(entries), date_fixes


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge Bekanntheitsliste + Wortentscheidungen into JSON.")
    parser.add_argument("--bekanntheitsliste", required=True, type=Path)
    parser.add_argument("--datenbank", required=True, type=Path)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parent / "data" / "bekanntheitsliste.json",
    )
    args = parser.parse_args()
    count, fixes = build_merged_list(args.bekanntheitsliste, args.datenbank, args.out)
    print(f"OK: {count} Einträge nach {args.out} geschrieben ({fixes} Excel-Datums-Serials korrigiert).")


if __name__ == "__main__":
    main()
