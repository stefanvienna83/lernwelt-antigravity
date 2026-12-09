"""Deterministic mechanical checks for LERNWELT Neutral (N-A) and Humor (H-A) texts.

Complements (never replaces!) the full Skill 2–5 prompts by providing 100% exact
word counting, tolerance math, Bekanntheitsliste matching, prohibition checks,
and Humor **...** block structure validation.
"""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

AGE_ORDER = {"2-3": 1, "4-5": 2, "6-7": 3, "8-10": 4}

NEUTRAL_CORRIDORS: Dict[str, dict] = {
    "2-3": {"min": None, "max": 45, "max_zuschlag": 0, "upper_tol": 0.0, "lower_tol": 0.0},
    "4-5": {"min": 40, "max": 45, "max_zuschlag": 8, "upper_tol": 0.10, "lower_tol": 0.03},
    "6-7": {"min": 45, "max": 50, "max_zuschlag": 8, "upper_tol": 0.10, "lower_tol": 0.03},
    "8-10": {"min": 50, "max": 55, "max_zuschlag": 8, "upper_tol": 0.10, "lower_tol": 0.03},
}

HUMOR_CORRIDORS: Dict[str, Tuple[int, int]] = {
    "2-3": (55, 75),
    "4-5": (70, 95),
    "6-7": (80, 105),
    "8-10": (95, 120),
}

FORBIDDEN_BLOED_RE = re.compile(r"\bblöd(?:e|er|es|en|em)?\b", re.IGNORECASE)

LAUTMALEREI_WORDS = {
    "zack", "schwupps", "schwupp", "bumm", "autsch", "platsch", "peng",
    "wusch", "flupp", "boing", "klick", "klack", "pling", "knacks",
    "rumms", "wumm", "kracks", "schnipp", "schnapp", "tada", "tadaa",
}
LAUTMALEREI_RE = re.compile(
    r"\b(" + "|".join(sorted(LAUTMALEREI_WORDS)) + r")\b",
    re.IGNORECASE,
)


def strip_bold_markers(text: str) -> str:
    """Remove Markdown ** bold markers cleanly."""
    return text.replace("**", "")


def count_words(text: str, strip_markdown: bool = False) -> int:
    """Count words accurately; ignore Markdown ** and standalone dashes."""
    s = strip_bold_markers(text) if strip_markdown else text
    tokens = re.findall(r"[A-Za-zÄÖÜäöüß0-9]+(?:[-–][A-Za-zÄÖÜäöüß0-9]+)*", s)
    return len(tokens)


def _scan_bekanntheitsliste(text: str, ag: str, bekanntheitsliste: Dict[str, dict]) -> dict:
    """Find vermeiden, immer, and above-AG words from bekanntheitsliste in text."""
    clean = strip_bold_markers(text)
    ag_rank = AGE_ORDER[ag]
    vermeiden_hits: List[str] = []
    immer_hits: List[str] = []
    above_ag_hits: List[Tuple[str, str]] = []

    for key, entry in bekanntheitsliste.items():
        stufe = entry.get("stufe", "")
        if stufe in ("", "nein"):
            continue
        wort = entry.get("wort", key)
        pattern = re.compile(r"(?<!\w)" + re.escape(wort) + r"(?!\w)", re.IGNORECASE)
        if not pattern.search(clean):
            continue
        if stufe == "vermeiden":
            vermeiden_hits.append(wort)
        elif stufe == "immer":
            immer_hits.append(wort)
        elif stufe in AGE_ORDER and AGE_ORDER[stufe] > ag_rank:
            above_ag_hits.append((wort, stufe))

    return {
        "vermeiden": vermeiden_hits,
        "immer": immer_hits,
        "above_ag": above_ag_hits,
    }


def parse_fachwoerter_line(fachwoerter_line: str) -> List[dict]:
    """Parse 'Fachwörter: Wort1 (Kern), Wort2 (erklärt)' into structured items."""
    raw = (fachwoerter_line or "").strip()
    if raw.lower().startswith("fachwörter:"):
        raw = raw.split(":", 1)[1].strip()
    if not raw or raw.lower() in {"keine", "kein", "-", "–"}:
        return []
    items: List[dict] = []
    for part in raw.split(","):
        p = part.strip()
        if not p:
            continue
        low = p.lower()
        is_kern = "(kern)" in low
        is_erklaert = "(erklärt)" in low or "(erklaert)" in low
        base = re.sub(r"\s*\([^)]*\)", "", p).strip()
        items.append({"raw": p, "wort": base, "kern": is_kern, "erklaert": is_erklaert})
    return items


def check_neutral_text(
    ag: str,
    text: str,
    fachwoerter_line: str,
    bekanntheitsliste: Dict[str, dict],
) -> dict:
    """Run deterministic mechanical checks for a Neutral (N-A) answer."""
    cfg = NEUTRAL_CORRIDORS[ag]
    words = count_words(text, strip_markdown=False)
    fw_items = parse_fachwoerter_line(fachwoerter_line)

    explained_count = sum(1 for item in fw_items if item["erklaert"])
    zuschlag = min(cfg["max_zuschlag"], 4 * explained_count) if cfg["max_zuschlag"] > 0 else 0
    effective_max = cfg["max"] + zuschlag

    errors: List[str] = []
    warnings: List[str] = []

    # Upper word limit check
    if ag == "2-3":
        if words > effective_max:
            errors.append(
                f"Wortzahl zu hoch: {words} Wörter (strikte Obergrenze für 2-3: {effective_max}, keine Toleranz)."
            )
    else:
        tol_limit = effective_max * (1.0 + cfg["upper_tol"])
        if words >= tol_limit:
            errors.append(
                f"Wortzahl zu hoch: {words} Wörter (Ziel max {effective_max} inkl. {zuschlag} Zuschlag; "
                f"ab 10 % Toleranzgrenze {tol_limit:.1f} korrekturpflichtig)."
            )
        elif words > effective_max:
            warnings.append(
                f"Wortzahl leicht über Zielkorridor ({words} vs. max {effective_max}), aber innerhalb <10 %-Toleranz."
            )

    # Lower word limit check
    if cfg["min"] is not None:
        min_tol = cfg["min"] * (1.0 - cfg["lower_tol"])
        if words < min_tol:
            errors.append(
                f"Wortzahl zu niedrig: {words} Wörter (Ziel min {cfg['min']}, >3 % unterschritten; Grenze {min_tol:.1f})."
            )
        elif words < cfg["min"]:
            warnings.append(
                f"Wortzahl knapp unter Minimum ({words} vs. {cfg['min']}), aber innerhalb <=3 %-Toleranz."
            )

    # Bekanntheitsliste check
    bl = _scan_bekanntheitsliste(text, ag, bekanntheitsliste)
    if bl["vermeiden"]:
        errors.append(f"Verbotene Wörter ('vermeiden' in Bekanntheitsliste): {', '.join(bl['vermeiden'])}.")

    declared_lower = {item["wort"].lower() for item in fw_items}
    missing_from_fw: List[str] = []
    for w in bl["immer"]:
        if w.lower() not in declared_lower:
            missing_from_fw.append(f"{w} (immer)")
    for w, st in bl["above_ag"]:
        if w.lower() not in declared_lower:
            missing_from_fw.append(f"{w} (ab {st})")
    if missing_from_fw:
        warnings.append(
            f"Listenwörter unterhalb Stufe/immer nicht in Fachwörter-Zeile gelistet (prüfen ob erklärt): "
            f"{', '.join(missing_from_fw)}."
        )

    return {
        "ok": len(errors) == 0,
        "ag": ag,
        "words": words,
        "zuschlag": zuschlag,
        "effective_max": effective_max,
        "errors": errors,
        "warnings": warnings,
        "bekanntheitsliste_hits": bl,
    }


def check_humor_text(
    ag: str,
    marked_text: str,
    bekanntheitsliste: Dict[str, dict],
) -> dict:
    """Run deterministic mechanical checks for a Humor (H-A) answer with **...** markers."""
    min_w, max_w = HUMOR_CORRIDORS[ag]
    words = count_words(marked_text, strip_markdown=True)
    clean_text = strip_bold_markers(marked_text)

    errors: List[str] = []
    warnings: List[str] = []

    # Word corridor
    if words < min_w or words > max_w:
        warnings.append(
            f"Humor-Wortzahl außerhalb Richtkorridor: {words} Wörter (Richtwert {ag}: {min_w}-{max_w})."
        )

    # Strict prohibitions
    if FORBIDDEN_BLOED_RE.search(clean_text):
        errors.append("Verbotenes Wort gefunden: 'blöd'/'blöde'.")

    laut_hits = sorted({m.group(0) for m in LAUTMALEREI_RE.finditer(clean_text)})
    if laut_hits:
        errors.append(f"Verbotene Lautmalerei gefunden: {', '.join(laut_hits)}.")

    bl = _scan_bekanntheitsliste(clean_text, ag, bekanntheitsliste)
    if bl["vermeiden"]:
        errors.append(f"Verbotene Wörter ('vermeiden' in Bekanntheitsliste): {', '.join(bl['vermeiden'])}.")

    # Bold (**...**) structure check:
    # For 2-3 and 4-5: Zone 1 + 2 Einschübe + Zone 3 = 4 bold blocks.
    # For 6-7 and 8-10: Zone 1 + 4 Einschübe + Zone 3 = 6 bold blocks.
    expected_bold = 4 if ag in ("2-3", "4-5") else 6
    expected_inserts = expected_bold - 2
    bold_matches = list(re.finditer(r"\*\*([^*]+?)\*\*", marked_text))
    if len(bold_matches) != expected_bold:
        errors.append(
            f"Fett-Markierung (**...**): {len(bold_matches)} Blöcke gefunden, erwartet werden genau {expected_bold} "
            f"(Zone 1 + {expected_inserts} Einschübe + Zone 3)."
        )

    if bold_matches:
        # Check gaps between consecutive bold blocks
        for i in range(len(bold_matches) - 1):
            gap = marked_text[bold_matches[i].end() : bold_matches[i + 1].start()]
            gap_words = count_words(gap, strip_markdown=False)
            if gap_words < 2:
                errors.append(
                    f"Abstandsregel verletzt: zwischen Fett-Block {i + 1} und {i + 2} steht kaum/kein "
                    f"unmarkierter Sachtext ({gap_words} Wörter)."
                )
        # Check starts with Zone 1 (bold)
        prefix = marked_text[: bold_matches[0].start()].strip()
        if prefix:
            warnings.append("Text beginnt nicht direkt mit fett markierter Zone 1 (Bühne).")
        # Check ends with Zone 3 (bold)
        suffix = marked_text[bold_matches[-1].end() :].strip()
        if suffix and re.search(r"[A-Za-zÄÖÜäöüß0-9]", suffix):
            warnings.append("Hinter dem letzten fett markierten Block (Zone 3) folgt noch unmarkierter Text.")

    return {
        "ok": len(errors) == 0,
        "ag": ag,
        "words": words,
        "corridor": [min_w, max_w],
        "bold_blocks": len(bold_matches),
        "errors": errors,
        "warnings": warnings,
        "bekanntheitsliste_hits": bl,
    }
