"""Input/output, Bekanntheitsliste, and Zone-1 state helpers for LERNWELT workflow.

Zero third-party dependencies: supports .xlsx, .csv, and .json natively.
"""

from __future__ import annotations

import csv
import datetime
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}


def _col_idx(ref: str) -> int:
    m = re.match(r"([A-Z]+)", ref)
    if not m:
        return 0
    idx = 0
    for ch in m.group(1):
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def _read_xlsx_first_or_named_sheet(path: Path, preferred: Optional[str] = None) -> List[List[str]]:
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
        sheets = wb.findall(".//m:sheet", NS)
        if not sheets:
            raise ValueError(f"No sheets found in {path}")

        chosen = sheets[0]
        if preferred:
            for sh in sheets:
                if sh.attrib.get("name", "").lower() == preferred.lower():
                    chosen = sh
                    break

        rid = chosen.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
        target = rmap[rid].lstrip("/")
        if not target.startswith("xl/"):
            target = f"xl/{target}"

        ws = ET.fromstring(z.read(target))
        rows: List[List[str]] = []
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
                rows.append([cells.get(i, "") for i in range(maxc + 1)])
        return rows


def _normalize_key(k: str) -> str:
    return re.sub(r"[^a-z0-9äöüß]+", "_", (k or "").strip().lower()).strip("_")


def _parse_heikel(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    s = str(val or "").strip().lower()
    return s in {"ja", "yes", "true", "1", "x"}


def _normalize_question_record(raw: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    norm = {_normalize_key(k): v for k, v in raw.items()}

    def pick(*keys: str) -> str:
        for k in keys:
            val = norm.get(k)
            if val is not None and str(val).strip() != "":
                return str(val).strip()
        return ""

    frage_id = pick("frage_id", "fragen_id", "id")
    frage = pick("frage", "kinderfrage")
    hauptgedanke = pick("hauptgedanke", "hauptgedanke_l")
    kernwissen = pick("kernwissen", "kernwissen_e", "wissensbasis")
    unterkategorie = pick("unterkategorie_id", "unterkategorie", "kategorie")
    heikel_raw = norm.get("heikel", "")

    if not frage_id and not frage:
        return None

    return {
        "frage_id": frage_id,
        "frage": frage,
        "hauptgedanke": hauptgedanke,
        "kernwissen": kernwissen,
        "unterkategorie": unterkategorie,
        "heikel": _parse_heikel(heikel_raw),
    }


def load_questions(path: Path) -> List[Dict[str, Any]]:
    """Load questions from .json, .csv, or .xlsx."""
    suffix = path.suffix.lower()
    records: List[Dict[str, Any]] = []

    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        items = data.get("fragen", data) if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise ValueError("JSON input must be a list of question objects or {'fragen': [...]}.")
        for item in items:
            if isinstance(item, dict):
                rec = _normalize_question_record(item)
                if rec:
                    records.append(rec)

    elif suffix in {".csv", ".tsv"}:
        text = path.read_text(encoding="utf-8-sig")
        if suffix == ".tsv":
            delim = "\t"
        else:
            first_line = text.splitlines()[0] if text.splitlines() else ""
            delim = ";" if first_line.count(";") > first_line.count(",") else ","
        reader = csv.DictReader(text.splitlines(), delimiter=delim)
        for row in reader:
            rec = _normalize_question_record(row)
            if rec:
                records.append(rec)

    elif suffix == ".xlsx":
        rows = _read_xlsx_first_or_named_sheet(path, preferred="Wissensbasis")
        if len(rows) < 2:
            return []
        headers = [h.strip() for h in rows[0]]
        for row in rows[1:]:
            raw = {headers[i]: (row[i] if i < len(row) else "") for i in range(len(headers)) if headers[i]}
            rec = _normalize_question_record(raw)
            if rec:
                records.append(rec)

    else:
        raise ValueError(f"Unsupported input format '{suffix}'. Supported: .xlsx, .csv, .tsv, .json")

    return records


def load_bekanntheitsliste(path: Path) -> Dict[str, dict]:
    """Load merged bekanntheitsliste.json and return its entries dict."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("entries", {})


def format_bekanntheitsliste_for_prompt(entries: Dict[str, dict]) -> str:
    """Compact markdown table of all entries for passing into skill prompts."""
    lines = ["| Wort | Geltende Stufe | Kurzerklärung | Ersatz |", "| --- | --- | --- | --- |"]
    for key in sorted(entries):
        e = entries[key]
        lines.append(
            f"| {e.get('wort', key)} | {e.get('stufe', '')} | "
            f"{e.get('kurzerklaerung', '')} | {e.get('ersatz', '')} |"
        )
    return "\n".join(lines)


def format_relevant_bekanntheitsliste_for_prompt(entries: Dict[str, dict], *texts: str) -> str:
    """Return a focused subset of Bekanntheitsliste matching the current texts plus all 'vermeiden' words.

    Full 368-entry validation still runs deterministically in mech_checker.py.
    """
    haystack = " ".join(t for t in texts if t).lower()
    selected: Dict[str, dict] = {}
    for key, e in entries.items():
        if e.get("stufe") == "vermeiden":
            selected[key] = e
            continue
        w = (e.get("wort") or key).strip().lower()
        if not w:
            continue
        # Match exact word or common German inflected stem (len >= 5)
        stem = re.sub(r"(en|er|es|e|n|s)$", "", w) if len(w) >= 6 else w
        if w in haystack or (len(stem) >= 5 and stem in haystack):
            selected[key] = e

    header = (
        f"*(Gefilterter Auszug: {len(selected)} von {len(entries)} Einträgen passend zu dieser Frage "
        f"inkl. aller 'vermeiden'-Wörter; die vollständige Liste prüft zusätzlich das Python-Prüfmodul.)*\n"
    )
    return header + format_bekanntheitsliste_for_prompt(selected)


def load_recent_zone1_scenes(path: Path) -> List[str]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return list(data.get("scenes", []))
    except Exception:
        return []


def save_recent_zone1_scenes(path: Path, scenes: List[str], max_keep: int = 8) -> None:
    cleaned = [s.strip() for s in scenes if s and s.strip()]
    trimmed = cleaned[-max_keep:]
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "scenes": trimmed,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def render_markdown_report(payload: Dict[str, Any]) -> str:
    """Render a clean, readable Markdown report alongside the structured JSON."""
    meta = payload.get("meta", {})
    lines: List[str] = [
        f"# LERNWELT Produktions-Lauf: {meta.get('run_name', '')}",
        "",
        f"- **Zeitpunkt:** {meta.get('generated_at', '')}",
        f"- **Eingabedatei:** `{meta.get('input_file', '')}`",
        f"- **Modell:** `{meta.get('model', 'inherit')}`",
        f"- **Verarbeitete Fragen:** {meta.get('question_count', 0)}",
        "",
        "---",
        "",
    ]

    # Group texts by Frage-ID
    texte_by_q: Dict[str, List[dict]] = {}
    for t in payload.get("texte", []):
        texte_by_q.setdefault(t["Frage-ID"], []).append(t)

    proto_by_q: Dict[str, dict] = {
        p["frage_id"]: p for p in payload.get("pruefprotokolle", [])
    }

    for fid, proto in proto_by_q.items():
        heikel_str = "Ja (kein Humor)" if proto.get("heikel") else "Nein"
        lines.append(f"## {fid}: {proto.get('frage', '')}")
        lines.append(
            f"- **Heikel:** {heikel_str} | **Neutral-Status:** `{proto.get('neutral_status')}` "
            f"(Runden: {proto.get('neutral_runden')}) | **Humor-Status:** `{proto.get('humor_status')}` "
            f"(Runden: {proto.get('humor_runden')})"
        )
        lines.append("")

        q_texte = texte_by_q.get(fid, [])
        neutral_t = [t for t in q_texte if t["Stil"] == "neutral"]
        humor_t = [t for t in q_texte if t["Stil"] == "humorvoll"]

        if neutral_t:
            lines.append("### Neutrale Texte (Reintext für Blatt `Texte`)")
            for t in neutral_t:
                lines.append(
                    f"- **{t['Text-ID']}** (`{t['Alter']}`, {t['Wörter']} Wörter, Status: `{t['Status']}`): "
                    f"{t['Text']}"
                )
                lines.append(f"  - *Fachwörter:* {t['Fachwörter']}")
            lines.append("")

        humor_by_ag = {t["Alter"]: t for t in humor_t}
        marked_humor = proto.get("humor_marked_texts", {})
        if marked_humor:
            lines.append("### Humortexte mit `**...**`-Markierung")
            for ag, mtext in marked_humor.items():
                meta_t = humor_by_ag.get(ag)
                if meta_t:
                    lines.append(
                        f"- **{meta_t['Text-ID']}** (`{ag}`, {meta_t['Wörter']} Wörter, "
                        f"Status: `{meta_t['Status']}`): {mtext}"
                    )
                else:
                    lines.append(f"- **{ag}:** {mtext}")
            lines.append("")

        lines.append("### Prüfprotokoll-Zusammenfassung")
        for phase_key, label in (("neutral_log", "Neutral (Skill 2↔3)"), ("humor_log", "Humor (Skill 4↔5)")):
            entries = proto.get(phase_key, [])
            if not entries:
                continue
            lines.append(f"**{label}:**")
            for entry in entries:
                lines.append(
                    f"- Runde {entry.get('runde')}: geprüft={entry.get('gepruefte_ags')} | "
                    f"freigegeben={entry.get('freigegeben')} | offen={entry.get('offen')}"
                )
                for ag, note in entry.get("befunde", {}).items():
                    if note:
                        lines.append(f"  - `{ag}`: {note}")
        lines.append("")
        lines.append("---")
        lines.append("")

    kandidaten = payload.get("wortkandidaten", [])
    lines.append("## Neue Wortkandidaten (für Blatt `Wortentscheidungen`)")
    if not kandidaten:
        lines.append("Keine neuen Wortkandidaten gefunden.")
    else:
        lines.append("| Wort | Betroffene Text-ID(s) / AG | Quelle | Kontext / Hinweis |")
        lines.append("| --- | --- | --- | --- |")
        for k in kandidaten:
            lines.append(
                f"| {k.get('wort', '')} | {k.get('vorkommen', '')} | "
                f"{k.get('quelle', '')} | {k.get('kontext', '')} |"
            )
    lines.append("")
    return "\n".join(lines)


def write_outputs(out_dir: Path, run_name: str, payload: Dict[str, Any]) -> Tuple[Path, Path]:
    """Write both structured JSON and readable Markdown outputs."""
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"{run_name}.json"
    md_path = out_dir / f"{run_name}.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_markdown_report(payload), encoding="utf-8")
    return json_path, md_path
