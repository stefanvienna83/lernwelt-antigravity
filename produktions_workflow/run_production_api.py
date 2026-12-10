"""Standalone LERNWELT Produktions-Workflow (Skill 2 -> 3 -> 4 -> 5) via Google Gemini API.

Default "Qualitäts-Sweet-Spot":
  - Skill 2 (Neutral Autor)   : gemini-2.5-flash
  - Skill 3 (Neutral Prüfer)  : gemini-2.5-flash
  - Skill 4 (Humor Autor)     : gemini-2.5-pro
  - Skill 5 (Humor Prüfer 2)  : gemini-2.5-pro

Zero third-party dependencies (pure Python stdlib). Uses full, unaltered SKILL.md
files from AG_Skills/ as systemInstruction (benefits automatically from Gemini
Implicit Context Caching!).

Example:
  python produktions_workflow/run_production_api.py --input produktions_workflow/input/beispiel_input.json
  python produktions_workflow/run_production_api.py --input meine_fragen.xlsx --all-flash
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import json
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

WF_ROOT = Path(__file__).resolve().parent
WORKSPACE = WF_ROOT.parent
if str(WF_ROOT) not in sys.path:
    sys.path.insert(0, str(WF_ROOT))

from lib.io_helpers import (
    format_bekanntheitsliste_for_prompt,
    load_bekanntheitsliste,
    load_questions,
    load_recent_zone1_scenes,
    save_recent_zone1_scenes,
    write_outputs,
)
from lib.llm_client import GeminiClient, load_dotenv
from lib.mech_checker import (
    check_humor_text,
    check_neutral_text,
    count_words,
    strip_bold_markers,
)

AGS = ["2-3", "4-5", "6-7", "8-10"]
AG_KEY_MAP = {"2-3": "23", "4-5": "45", "6-7": "67", "8-10": "810"}

PARALLEL_SCENE_DOMAINS = [
    "Küche, Esstisch & Kochen",
    "Garten, Wald, Wiese & Natur draußen",
    "Spielplatz, Sport, Fahrrad & Bewegung",
    "Schule, Kindergarten & Weg dorthin",
    "Kinderzimmer, Bauen, Basteln & Spielen",
    "Ausflug, Zoo, Park & Urlaub",
    "Bad, Anziehen, Morgen- & Abendroutine",
    "Einkaufen, Bäckerei, Markt & Stadt",
]

SKILL_PATHS = {
    "skill2": WORKSPACE / "AG_Skills" / "age-adaption-agent" / "SKILL.md",
    "skill3": WORKSPACE / "AG_Skills" / "lernwelt-neutrale-qualitaetspruefung" / "SKILL.md",
    "fachwort_pruefer": WORKSPACE / "AG_Skills" / "lernwelt-fachwort-pruefer" / "SKILL.md",
    "skill4": WORKSPACE / "AG_Skills" / "lernwelt-humor-master-v2" / "SKILL.md",
    "skill5": WORKSPACE / "AG_Skills" / "lernwelt-humor-pruefer-2-v2" / "SKILL.md",
}

DEFAULT_MODELS = {
    "skill2": "gemini-flash-latest",
    "skill3": "gemini-flash-latest",
    "fachwort_pruefer": "gemini-flash-latest",
    "skill4": "gemini-flash-latest",
    "skill5": "gemini-flash-latest",
}

CACHED_CONTENTS: Dict[str, Optional[str]] = {}

DEFAULT_THINKING_LEVELS = {
    "skill2": "low",
    "skill3": "low",
    "fachwort_pruefer": "medium",
    "skill4": "low",
    "skill5": "medium",
}

PARALLEL_SCENE_DOMAINS = [
    "Küche, Esstisch & Kochen",
    "Garten, Wald, Wiese & Natur draußen",
    "Spielplatz, Sport, Fahrrad & Bewegung",
    "Schule, Kindergarten & Weg dorthin",
    "Kinderzimmer, Bauen, Basteln & Spielen",
    "Ausflug, Zoo, Park & Urlaub",
    "Bad, Anziehen, Morgen- & Abendroutine",
    "Einkaufen, Bäckerei, Markt & Stadt",
]


def make_skill2_schema(target_ags: List[str]) -> Dict[str, Any]:
    ag_props = {
        ag: {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "fachwoerter": {"type": "string"},
            },
            "required": ["text", "fachwoerter"],
        }
        for ag in target_ags
    }
    return {
        "type": "object",
        "properties": {
            "kernbegriffe": {
                "type": "array",
                "items": {"type": "string"},
            },
            "antworten": {"type": "object", "properties": ag_props, "required": list(target_ags)},
            "neue_wortkandidaten": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "wort": {"type": "string"},
                        "ag": {"type": "string"},
                        "kontext": {"type": "string"},
                    },
                    "required": ["wort", "ag", "kontext"],
                },
            },
        },
        "required": ["kernbegriffe", "antworten", "neue_wortkandidaten"],
    }


def make_skill3_schema(target_ags: List[str]) -> Dict[str, Any]:
    ag_props = {
        ag: {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["Freigegeben", "Überarbeiten", "Redaktionell prüfen"],
                },
                "befund": {"type": "string"},
                "korrigierter_text": {"type": "string"},
            },
            "required": ["status", "befund", "korrigierter_text"],
        }
        for ag in target_ags
    }
    return {
        "type": "object",
        "properties": {
            "urteile": {"type": "object", "properties": ag_props, "required": list(target_ags)}
        },
        "required": ["urteile"],
    }


def make_skill4_schema(target_ags: List[str]) -> Dict[str, Any]:
    ag_props = {
        ag: {
            "type": "object",
            "properties": {
                "text_mit_markierung": {"type": "string"},
                "zone1_szene": {"type": "string"},
            },
            "required": ["text_mit_markierung", "zone1_szene"],
        }
        for ag in target_ags
    }
    return {
        "type": "object",
        "properties": {
            "antworten": {"type": "object", "properties": ag_props, "required": list(target_ags)}
        },
        "required": ["antworten"],
    }


def make_skill5_schema(target_ags: List[str]) -> Dict[str, Any]:
    ag_props = {
        ag: {
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["FREIGABE", "NACHBESSERN", "FEHLER"]},
                "befund": {"type": "string"},
                "korrekturvorschlag": {"type": "string"},
            },
            "required": ["status", "befund", "korrekturvorschlag"],
        }
        for ag in target_ags
    }
    return {
        "type": "object",
        "properties": {
            "urteile": {"type": "object", "properties": ag_props, "required": list(target_ags)},
            "wortkandidaten": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "wort": {"type": "string"},
                        "vorkommen": {"type": "string"},
                        "kontext": {"type": "string"},
                    },
                    "required": ["wort", "vorkommen", "kontext"],
                },
            },
        },
        "required": ["urteile", "wortkandidaten"],
    }


def process_question(
    q: Dict[str, Any],
    client: Any,
    models: Dict[str, str],
    system_prompts: Dict[str, str],
    bekanntheitsliste: Dict[str, dict],
    recent_zone1: List[str],
    zone1_state_path: Path,
    max_rounds: int = 5,
    state_lock: Optional[threading.Lock] = None,
    thinking_levels: Optional[Dict[str, str]] = None,
    assigned_domain: str = "",
) -> Dict[str, Any]:
    tl = thinking_levels or DEFAULT_THINKING_LEVELS
    fid = q["frage_id"]
    frage = q["frage"]
    hauptgedanke = q["hauptgedanke"]
    kernwissen = q["kernwissen"]
    unterkategorie = q["unterkategorie"]
    heikel = q["heikel"]

    print(f"\n=== {fid}: {frage} (Heikel={heikel}) ===")

    neutral_texts: Dict[str, Dict[str, str]] = {}
    neutral_approved: Dict[str, bool] = {}
    neutral_log: List[dict] = []
    wortkandidaten: List[dict] = []

    pending_neutral = list(AGS)
    prev_neutral_feedback: Dict[str, str] = {}

    # -------------------------------------------------------------------------
    # PHASE 1: NEUTRAL (Skill 2 <-> Mechanik <-> Skill 3)
    # -------------------------------------------------------------------------
    kernbegriffe: List[str] = []
    for runde in range(1, max_rounds + 1):
        if not pending_neutral:
            break

        print(f"  [{fid}] Neutral R{runde}/{max_rounds} | Skill 2 ({models['skill2']}) -> {pending_neutral}")
        rework_block = ""
        if prev_neutral_feedback:
            lines = ["### Bisherige Fassungen & Korrekturaufträge (NUR offene AGs überarbeiten!):"]
            for ag in AGS:
                if ag in neutral_texts:
                    tag = "BEREITS FREIGEGEBEN" if neutral_approved.get(ag) else "ÜBERARBEITEN"
                    lines.append(f"- **{ag} [{tag}]:** {neutral_texts[ag]['text']}")
                    lines.append(f"  - Fachwörter: {neutral_texts[ag]['fachwoerter']}")
                if ag in prev_neutral_feedback:
                    lines.append(f"  - **Befund:** {prev_neutral_feedback[ag]}")
            rework_block = "\n".join(lines)

        s2_user = f"""### AUFTRAG
- **Wortzahl-Tipp:** Ziele möglichst auf die **Mitte** des jeweiligen Wortkorridors, damit keine knappen Randüberschreitungen entstehen.
- **Frage-ID:** {fid}
- **Kinderfrage:** {frage}
- **Hauptgedanke (Spalte L):** {hauptgedanke}
- **Kernwissen (Spalte E):** {kernwissen}
- **Zu erzeugende/überarbeitende Altersgruppen:** {', '.join(pending_neutral)}
- **Hinweis:** Staunen ist ONHOLD (`nur_antworten: true`). Erstelle ausschließlich Hauptantworten (N-A).
- Gib nur valides JSON gemäß Schema zurück.

{rework_block}
"""
        s2_res, _ = client.generate_json(
            model=models["skill2"],
            system_prompt=system_prompts["skill2"],
            user_prompt=s2_user,
            schema=make_skill2_schema(pending_neutral),
            temperature=0.4,
            thinking_level=tl.get("skill2"),
        )

        if not kernbegriffe and s2_res.get("kernbegriffe"):
            kernbegriffe = [str(k).strip() for k in s2_res.get("kernbegriffe", []) if str(k).strip()][:3]
        for ag in pending_neutral:
            neutral_texts[ag] = {
                "text": s2_res["antworten"][ag]["text"].strip(),
                "fachwoerter": s2_res["antworten"][ag]["fachwoerter"].strip() or "keine",
            }
        for wk in s2_res.get("neue_wortkandidaten", []):
            if wk.get("wort"):
                wortkandidaten.append({
                    "wort": wk["wort"].strip(),
                    "vorkommen": f"{fid} ({wk.get('ag', '')})",
                    "quelle": "Skill 2 (Neutral)",
                    "kontext": wk.get("kontext", "").strip(),
                })

        mech_neutral = {
            ag: check_neutral_text(
                ag, neutral_texts[ag]["text"], neutral_texts[ag]["fachwoerter"], bekanntheitsliste
            )
            for ag in pending_neutral
        }

        print(f"  [{fid}] Neutral R{runde}/{max_rounds} | Skill 3 ({models['skill3']}) Unabhängige Prüfung")
        draft_lines = []
        for ag in AGS:
            tag = "(zu prüfen)" if ag in pending_neutral else "(bereits freigegeben – Kontext)"
            draft_lines.append(f"### {ag} Jahre {tag}")
            draft_lines.append(neutral_texts[ag]["text"])
            draft_lines.append(f"Fachwörter: {neutral_texts[ag]['fachwoerter']}")
            if ag in mech_neutral:
                m = mech_neutral[ag]
                draft_lines.append(
                    f"[Exakte Python-Messung: {m['words']} Wörter, Zuschlag={m['zuschlag']}, "
                    f"Fehler={m['errors'] or 'keine'}, Hinweise={m['warnings'] or 'keine'}]"
                )
            draft_lines.append("")

        s3_user = f"""### PRÜFGRUNDLAGE (Vier-Augen-Prinzip)
- **Verbindliche Kernbegriffe (von Skill 2 festgelegt – nicht anzweifeln):** {', '.join(kernbegriffe) if kernbegriffe else 'keine'}
- **Frage-ID:** {fid}
- **Kinderfrage:** {frage}
- **Hauptgedanke:** {hauptgedanke}
- **Freigegebene Wissensbasis (Kernwissen):** {kernwissen}
- **In dieser Runde verbindlich zu bewertende Altersgruppen:** {', '.join(pending_neutral)}

### ZU PRÜFENDE NEUTRALE KINDERTEXTE
{chr(10).join(draft_lines)}
"""
        s3_res, _ = client.generate_json(
            model=models["skill3"],
            system_prompt=system_prompts["skill3"],
            user_prompt=s3_user,
            schema=make_skill3_schema(pending_neutral),
            temperature=0.2,
            thinking_level=tl.get("skill3"),
        )

        fw_res = None
        if False:  # ON HOLD: fachwort_pruefer vorerst deaktiviert
            print(f"  [{fid}] Neutral R{runde}/{max_rounds} | Fachwort-Prüfer ({models['fachwort_pruefer']})")
            fw_user = f"""### PRÜFGRUNDLAGE (Unabhängiger Fachwort-Prüfer)
- **Frage-ID:** {fid}
- **Frage:** {frage}
- **Hauptgedanke (L):** {hauptgedanke}
- **Kernwissen (E):** {kernwissen}
- **In dieser Runde verbindlich zu bewertende Altersgruppen:** {', '.join(pending_neutral)}

### ZU PRÜFENDE ENTWÜRFE
{chr(10).join(draft_lines)}
"""
            fw_res, _ = client.generate_json(
                model=models["fachwort_pruefer"],
                system_prompt=system_prompts["fachwort_pruefer"],
                user_prompt=fw_user,
                schema=make_skill3_schema(pending_neutral),
                temperature=0.2,
                thinking_level=tl.get("fachwort_pruefer"),
            )

        next_pending = []
        round_befunde = {}
        newly_approved = []
        prev_neutral_feedback = {}

        if not kernbegriffe and s2_res.get("kernbegriffe"):
            kernbegriffe = [str(k).strip() for k in s2_res.get("kernbegriffe", []) if str(k).strip()][:3]
        for ag in pending_neutral:
            verdict = s3_res["urteile"][ag]
            fw_verdict = fw_res["urteile"][ag] if fw_res else None
            m = mech_neutral[ag]
            s3_ok = verdict["status"] == "Freigegeben"
            fw_ok = (fw_verdict["status"] == "Freigegeben") if fw_verdict else True
            mech_ok = m["ok"]
            if s3_ok and fw_ok and mech_ok:
                neutral_approved[ag] = True
                newly_approved.append(ag)
            else:
                neutral_approved[ag] = False
                next_pending.append(ag)
                parts = []
                if not mech_ok:
                    parts.append(f"[Mechanik] {'; '.join(m['errors'])}")
                if not s3_ok:
                    parts.append(f"[Skill 3: {verdict['status']}] {verdict['befund']}")
                    if verdict.get("korrigierter_text"):
                        parts.append(f"Vorschlag: {verdict['korrigierter_text']}")
                if not fw_ok:
                    parts.append(f"[Fachwort-Prüfer: {fw_verdict['status']}] {fw_verdict['befund']}")
                    if fw_verdict.get("korrigierter_text"):
                        parts.append(f"Vorschlag: {fw_verdict['korrigierter_text']}")
                combined = " | ".join(parts)
                round_befunde[ag] = combined
                prev_neutral_feedback[ag] = combined

        neutral_log.append({
            "runde": runde,
            "gepruefte_ags": list(pending_neutral),
            "freigegeben": newly_approved,
            "offen": list(next_pending),
            "befunde": round_befunde,
        })
        pending_neutral = next_pending

    all_neutral_ok = all(neutral_approved.get(ag, False) for ag in AGS)
    neutral_status = "geprüft" if all_neutral_ok else "Entscheidung nötig"
    neutral_runden = len(neutral_log)

    # -------------------------------------------------------------------------
    # PHASE 2: HEIKEL-WEICHE & HUMOR (Skill 4 <-> Mechanik <-> Skill 5)
    # -------------------------------------------------------------------------
    humor_texts: Dict[str, Dict[str, str]] = {}
    humor_approved: Dict[str, bool] = {}
    humor_log: List[dict] = []
    humor_status = "übersprungen"

    if not all_neutral_ok:
        humor_status = "gestoppt (Neutral Entscheidung nötig)"
        print(f"  [{fid}] Neutral Eskalation -> kein Humor-Start.")
    elif heikel:
        humor_status = "entfällt (heikel=Ja)"
        print(f"  [{fid}] Heikel=Ja -> fertig nach Neutral.")
    else:
        pending_humor = list(AGS)
        prev_humor_feedback: Dict[str, str] = {}
        neutral_block = "\n".join(f"- **{ag} Jahre:** {neutral_texts[ag]['text']}" for ag in AGS)

        kernbegriffe: List[str] = []
        for runde in range(1, max_rounds + 1):
            if not pending_humor:
                break

            print(f"  [{fid}] Humor   R{runde}/{max_rounds} | Skill 4 ({models['skill4']}) -> {pending_humor}")
            if state_lock:
                with state_lock:
                    recent_snapshot = list(recent_zone1[-8:])
            else:
                recent_snapshot = list(recent_zone1[-8:])
            recent_block = (
                "\n".join(f"- {s}" for s in recent_snapshot)
                if recent_snapshot
                else "- (noch keine vorherigen Szenen)"
            )
            rework_h_block = ""
            if prev_humor_feedback:
                lh = ["### Bisherige Humortexte & Korrekturaufträge (NUR offene AGs überarbeiten!):"]
                for ag in AGS:
                    if ag in humor_texts:
                        tag = "BEREITS FREIGEGEBEN" if humor_approved.get(ag) else "ÜBERARBEITEN"
                        lh.append(f"- **{ag} [{tag}]:** {humor_texts[ag]['text_mit_markierung']}")
                    if ag in prev_humor_feedback:
                        lh.append(f"  - **Befund:** {prev_humor_feedback[ag]}")
                rework_h_block = "\n".join(lh)

            domain_hint = (
                f"\n### ZUGEWIESENE ALLTAGS-WELT FÜR ZONE 1 (Parallel-Abwechslung)\n"
                f"Nutze für die 4 Altersgruppen verschiedene konkrete Alltagsszenen rund um: **{assigned_domain}**.\n"
                if assigned_domain
                else ""
            )

            adopt_hint = (
                "\n- **Übernahme-Modus ab Runde 2:** Wenn für eine offene Altersgruppe ein `Vorschlag` von Prüfer 2 vorliegt und kein harter Faktenfehler (`FEHLER`) eine Neuformulierung erzwingt, übernimm diesen `Vorschlag` **wortwörtlich und unverändert**."
                if runde >= 2 and rework_h_block
                else ""
            )

            s4_user = f"""### INPUT
- **Wortzahl-Tipp:** Ziele möglichst auf die **Mitte** des jeweiligen Wortkorridors, damit keine knappen Randüberschreitungen entstehen.
- **Fett-Blöcke (`**...**`):** Für **2-3** und **4-5** genau **4** Fett-Blöcke (Zone 1 + 2 Einschübe + Zone 3); für **6-7** und **8-10** genau **6** Fett-Blöcke (Zone 1 + 4 Einschübe + Zone 3).{adopt_hint}
- **Frage-ID:** {fid}
- **Frage:** {frage}
- **Hauptgedanke:** {hauptgedanke}
- **Zu erzeugende/überarbeitende Altersgruppen:** {', '.join(pending_humor)}
- **Geprüfte neutrale Fassungen:**
{neutral_block}

### ZULETZT GENUTZTE ZONE-1-SZENEN (andere Szenen/Orte wählen!)
{recent_block}
{domain_hint}
{rework_h_block}
"""
            s4_res, _ = client.generate_json(
                model=models["skill4"],
                system_prompt=system_prompts["skill4"],
                user_prompt=s4_user,
                schema=make_skill4_schema(pending_humor),
                temperature=0.75,
                thinking_level=tl.get("skill4"),
                cached_content=CACHED_CONTENTS.get("skill4"),
            )

            for ag in pending_humor:
                humor_texts[ag] = {
                    "text_mit_markierung": s4_res["antworten"][ag]["text_mit_markierung"].strip(),
                    "zone1_szene": s4_res["antworten"][ag]["zone1_szene"].strip(),
                }

            mech_humor = {
                ag: check_humor_text(ag, humor_texts[ag]["text_mit_markierung"], bekanntheitsliste)
                for ag in pending_humor
            }

            print(f"  [{fid}] Humor   R{runde}/{max_rounds} | Skill 5 ({models['skill5']}) Prüfer 2")
            h_lines = []
            for ag in AGS:
                tag = "(zu prüfen)" if ag in pending_humor else "(bereits freigegeben – Kontext)"
                h_lines.append(f"### {fid}-{AG_KEY_MAP[ag]}-H-A ({ag} Jahre) {tag}")
                h_lines.append(humor_texts[ag]["text_mit_markierung"])
                if ag in mech_humor:
                    m = mech_humor[ag]
                    h_lines.append(
                        f"[Exakte Python-Messung: {m['words']} Wörter (Richtkorridor {m['corridor'][0]}-{m['corridor'][1]}), "
                        f"Fett-Blöcke={m['bold_blocks']}, Fehler={m['errors'] or 'keine'}, "
                        f"Hinweise={m['warnings'] or 'keine'}]"
                    )
                h_lines.append("")

            s5_user = f"""### INPUT ZUM PRÜFEN (Prüfer 2 – unabhängig)
- **Frage-ID:** {fid}
- **Frage & Hauptgedanke:** {frage} | {hauptgedanke}
- **In dieser Runde verbindlich zu bewertende Altersgruppen:** {', '.join(pending_humor)}
- **4 geprüfte Neutralfassungen:**
{neutral_block}

### ZU PRÜFENDE LUSTIGE TEXTE
{chr(10).join(h_lines)}
"""
            s5_res, _ = client.generate_json(
                model=models["skill5"],
                system_prompt=system_prompts["skill5"],
                user_prompt=s5_user,
                schema=make_skill5_schema(pending_humor),
                temperature=0.2,
                thinking_level=tl.get("skill5"),
                cached_content=CACHED_CONTENTS.get("skill5"),
            )

            for wk in s5_res.get("wortkandidaten", []):
                if wk.get("wort"):
                    wortkandidaten.append({
                        "wort": wk["wort"].strip(),
                        "vorkommen": wk.get("vorkommen", fid).strip(),
                        "quelle": "Skill 5 (Humor Prüfer 2)",
                        "kontext": wk.get("kontext", "").strip(),
                    })

            next_pending_h = []
            round_befunde_h = {}
            newly_approved_h = []
            prev_humor_feedback = {}

            for ag in pending_humor:
                verdict = s5_res["urteile"][ag]
                m = mech_humor[ag]
                s5_ok = verdict["status"] == "FREIGABE"
                mech_ok = m["ok"]
                if s5_ok and mech_ok:
                    humor_approved[ag] = True
                    newly_approved_h.append(ag)
                else:
                    humor_approved[ag] = False
                    next_pending_h.append(ag)
                    parts = []
                    if not mech_ok:
                        parts.append(f"[Mechanik] {'; '.join(m['errors'])}")
                    if not s5_ok:
                        parts.append(f"[Skill 5: {verdict['status']}] {verdict['befund']}")
                        if verdict.get("korrekturvorschlag"):
                            parts.append(f"Vorschlag: {verdict['korrekturvorschlag']}")
                    combined = " | ".join(parts)
                    round_befunde_h[ag] = combined
                    prev_humor_feedback[ag] = combined

            humor_log.append({
                "runde": runde,
                "gepruefte_ags": list(pending_humor),
                "freigegeben": newly_approved_h,
                "offen": list(next_pending_h),
                "befunde": round_befunde_h,
            })
            pending_humor = next_pending_h

        all_humor_ok = all(humor_approved.get(ag, False) for ag in AGS)
        humor_status = "geprüft" if all_humor_ok else "Entscheidung nötig"

        def _update_zone1() -> None:
            for ag in AGS:
                sc = humor_texts.get(ag, {}).get("zone1_szene", "")
                if sc:
                    recent_zone1.append(f"{fid} ({ag}): {sc}")
            save_recent_zone1_scenes(zone1_state_path, recent_zone1, max_keep=8)

        if state_lock:
            with state_lock:
                _update_zone1()
        else:
            _update_zone1()

    # -------------------------------------------------------------------------
    # BUILD OUTPUT RECORDS
    # -------------------------------------------------------------------------
    texte_rows = []
    for ag in AGS:
        nt = neutral_texts[ag]["text"]
        fw = neutral_texts[ag]["fachwoerter"]
        texte_rows.append({
            "Text-ID": f"{fid}-{AG_KEY_MAP[ag]}-N-A",
            "Frage-ID": fid,
            "Frage": frage,
            "Unterkategorie": unterkategorie,
            "Alter": ag,
            "Stil": "neutral",
            "Typ": "Antwort",
            "Text": nt,
            "Wörter": count_words(nt, strip_markdown=False),
            "Fachwörter": fw,
            "Status": "geprüft" if neutral_approved.get(ag) else "Entscheidung nötig",
        })
        if ag in humor_texts:
            marked = humor_texts[ag]["text_mit_markierung"]
            clean = strip_bold_markers(marked)
            texte_rows.append({
                "Text-ID": f"{fid}-{AG_KEY_MAP[ag]}-H-A",
                "Frage-ID": fid,
                "Frage": frage,
                "Unterkategorie": unterkategorie,
                "Alter": ag,
                "Stil": "humorvoll",
                "Typ": "Antwort",
                "Text": clean,
                "Wörter": count_words(clean, strip_markdown=False),
                "Fachwörter": "",
                "Status": "geprüft" if humor_approved.get(ag) else "Entscheidung nötig",
            })

    protokoll = {
        "frage_id": fid,
        "frage": frage,
        "heikel": heikel,
        "neutral_status": neutral_status,
        "neutral_runden": neutral_runden,
        "neutral_log": neutral_log,
        "humor_status": humor_status,
        "humor_runden": len(humor_log),
        "humor_log": humor_log,
        "humor_marked_texts": {
            ag: humor_texts[ag]["text_mit_markierung"] for ag in AGS if ag in humor_texts
        },
    }
    print(f"  [{fid}] Fertig -> Neutral: {neutral_status} ({neutral_runden} R) | Humor: {humor_status} ({len(humor_log)} R)")
    return {"texte": texte_rows, "protokoll": protokoll, "wortkandidaten": wortkandidaten}


def process_questions_batch(
    questions: List[Dict[str, Any]],
    client: GeminiClient,
    models: Dict[str, str],
    system_prompts: Dict[str, str],
    bekanntheitsliste: Dict[str, dict],
    recent_zone1: List[str],
    zone1_state_path: Path,
    max_rounds: int = 5,
    poll_interval: int = 15,
    run_name: str = "batch",
) -> List[Dict[str, Any]]:
    """Process all questions in lockstep waves using the Gemini Batch API (50% cost)."""
    states: Dict[str, Dict[str, Any]] = {}
    for idx, q in enumerate(questions):
        fid = q["frage_id"]
        states[fid] = {
            "q": q,
            "idx": idx,
            "neutral_texts": {},
            "neutral_approved": {},
            "neutral_log": [],
            "pending_neutral": list(AGS),
            "prev_neutral_feedback": {},
            "humor_texts": {},
            "humor_approved": {},
            "humor_log": [],
            "humor_status": "übersprungen",
            "pending_humor": list(AGS),
            "prev_humor_feedback": {},
            "wortkandidaten": [],
        }

    # -------------------------------------------------------------------------
    # PHASE 1: NEUTRAL WAVES (Skill 2 <-> Mechanik <-> Skill 3)
    # -------------------------------------------------------------------------
    kernbegriffe: List[str] = []
    for runde in range(1, max_rounds + 1):
        open_fids = [q["frage_id"] for q in questions if states[q["frage_id"]]["pending_neutral"]]
        if not open_fids:
            break

        print(f"\n=== BATCH NEUTRAL R{runde}/{max_rounds} | Skill 2 ({models['skill2']}) -> {len(open_fids)} Frage(n) ===")
        s2_requests = []
        for fid in open_fids:
            st = states[fid]
            q = st["q"]
            pending_neutral = st["pending_neutral"]
            rework_block = ""
            if st["prev_neutral_feedback"]:
                lines = ["### Bisherige Fassungen & Korrekturaufträge (NUR offene AGs überarbeiten!):"]
                for ag in AGS:
                    if ag in st["neutral_texts"]:
                        tag = "BEREITS FREIGEGEBEN" if st["neutral_approved"].get(ag) else "ÜBERARBEITEN"
                        lines.append(f"- **{ag} [{tag}]:** {st['neutral_texts'][ag]['text']}")
                        lines.append(f"  - Fachwörter: {st['neutral_texts'][ag]['fachwoerter']}")
                    if ag in st["prev_neutral_feedback"]:
                        lines.append(f"  - **Befund:** {st['prev_neutral_feedback'][ag]}")
                rework_block = "\n".join(lines)

            s2_user = f"""### AUFTRAG
- **Wortzahl-Tipp:** Ziele möglichst auf die **Mitte** des jeweiligen Wortkorridors, damit keine knappen Randüberschreitungen entstehen.
- **Frage-ID:** {fid}
- **Kinderfrage:** {q['frage']}
- **Hauptgedanke (Spalte L):** {q['hauptgedanke']}
- **Kernwissen (Spalte E):** {q['kernwissen']}
- **Zu erzeugende/überarbeitende Altersgruppen:** {', '.join(pending_neutral)}
- **Hinweis:** Staunen ist ONHOLD (`nur_antworten: true`). Erstelle ausschließlich Hauptantworten (N-A).
- Gib nur valides JSON gemäß Schema zurück.

{rework_block}
"""
            s2_requests.append({
                "key": f"{fid}_s2_r{runde}",
                "system_prompt": system_prompts["skill2"],
                "user_prompt": s2_user,
                "schema": make_skill2_schema(pending_neutral),
                "temperature": 0.4,
            })

        s2_results = client.generate_json_batch(
            model=models["skill2"],
            requests=s2_requests,
            display_name=f"{run_name}-s2-r{runde}",
            poll_interval=poll_interval,
        )

        mech_by_fid: Dict[str, Dict[str, dict]] = {}
        s3_requests = []
        for fid in open_fids:
            st = states[fid]
            q = st["q"]
            pending_neutral = st["pending_neutral"]
            s2_res, s2_meta = s2_results.get(f"{fid}_s2_r{runde}", (None, {}))
            if s2_res is None:
                raise RuntimeError(f"Batch Skill 2 fehlgeschlagen für {fid} R{runde}: {s2_meta}")

            if not kernbegriffe and s2_res.get("kernbegriffe"):
                kernbegriffe = [str(k).strip() for k in s2_res.get("kernbegriffe", []) if str(k).strip()][:3]
            for ag in pending_neutral:
                st["neutral_texts"][ag] = {
                    "text": s2_res["antworten"][ag]["text"].strip(),
                    "fachwoerter": s2_res["antworten"][ag]["fachwoerter"].strip() or "keine",
                }
            for wk in s2_res.get("neue_wortkandidaten", []):
                if wk.get("wort"):
                    st["wortkandidaten"].append({
                        "wort": wk["wort"].strip(),
                        "vorkommen": f"{fid} ({wk.get('ag', '')})",
                        "quelle": "Skill 2 (Neutral)",
                        "kontext": wk.get("kontext", "").strip(),
                    })

            mech_neutral = {
                ag: check_neutral_text(
                    ag, st["neutral_texts"][ag]["text"], st["neutral_texts"][ag]["fachwoerter"], bekanntheitsliste
                )
                for ag in pending_neutral
            }
            mech_by_fid[fid] = mech_neutral

            draft_lines = []
            for ag in AGS:
                tag = "(zu prüfen)" if ag in pending_neutral else "(bereits freigegeben – Kontext)"
                draft_lines.append(f"### {ag} Jahre {tag}")
                draft_lines.append(st["neutral_texts"][ag]["text"])
                draft_lines.append(f"Fachwörter: {st['neutral_texts'][ag]['fachwoerter']}")
                if ag in mech_neutral:
                    m = mech_neutral[ag]
                    draft_lines.append(
                        f"[Exakte Python-Messung: {m['words']} Wörter, Zuschlag={m['zuschlag']}, "
                        f"Fehler={m['errors'] or 'keine'}, Hinweise={m['warnings'] or 'keine'}]"
                    )
                draft_lines.append("")

            s3_user = f"""### PRÜFGRUNDLAGE (Vier-Augen-Prinzip)
- **Verbindliche Kernbegriffe (von Skill 2 festgelegt – nicht anzweifeln):** {', '.join(kernbegriffe) if kernbegriffe else 'keine'}
- **Frage-ID:** {fid}
- **Kinderfrage:** {q['frage']}
- **Hauptgedanke:** {q['hauptgedanke']}
- **Freigegebene Wissensbasis (Kernwissen):** {q['kernwissen']}
- **In dieser Runde verbindlich zu bewertende Altersgruppen:** {', '.join(pending_neutral)}

### ZU PRÜFENDE NEUTRALE KINDERTEXTE
{chr(10).join(draft_lines)}
"""
            s3_requests.append({
                "key": f"{fid}_s3_r{runde}",
                "system_prompt": system_prompts["skill3"],
                "user_prompt": s3_user,
                "schema": make_skill3_schema(pending_neutral),
                "temperature": 0.2,
            })

        print(f"=== BATCH NEUTRAL R{runde}/{max_rounds} | Skill 3 ({models['skill3']}) -> {len(open_fids)} Frage(n) ===")
        s3_results = client.generate_json_batch(
            model=models["skill3"],
            requests=s3_requests,
            display_name=f"{run_name}-s3-r{runde}",
            poll_interval=poll_interval,
        )

        for fid in open_fids:
            st = states[fid]
            pending_neutral = st["pending_neutral"]
            mech_neutral = mech_by_fid[fid]
            s3_res, s3_meta = s3_results.get(f"{fid}_s3_r{runde}", (None, {}))
            if s3_res is None:
                raise RuntimeError(f"Batch Skill 3 fehlgeschlagen für {fid} R{runde}: {s3_meta}")

            next_pending = []
            round_befunde = {}
            newly_approved = []
            prev_neutral_feedback = {}

            if not kernbegriffe and s2_res.get("kernbegriffe"):
                kernbegriffe = [str(k).strip() for k in s2_res.get("kernbegriffe", []) if str(k).strip()][:3]
            for ag in pending_neutral:
                verdict = s3_res["urteile"][ag]
                m = mech_neutral[ag]
                s3_ok = verdict["status"] == "Freigegeben"
                mech_ok = m["ok"]
                if s3_ok and mech_ok:
                    st["neutral_approved"][ag] = True
                    newly_approved.append(ag)
                else:
                    st["neutral_approved"][ag] = False
                    next_pending.append(ag)
                    parts = []
                    if not mech_ok:
                        parts.append(f"[Mechanik] {'; '.join(m['errors'])}")
                    if not s3_ok:
                        parts.append(f"[Skill 3: {verdict['status']}] {verdict['befund']}")
                        if verdict.get("korrigierter_text"):
                            parts.append(f"Vorschlag: {verdict['korrigierter_text']}")
                    combined = " | ".join(parts)
                    round_befunde[ag] = combined
                    prev_neutral_feedback[ag] = combined

            st["neutral_log"].append({
                "runde": runde,
                "gepruefte_ags": list(pending_neutral),
                "freigegeben": newly_approved,
                "offen": list(next_pending),
                "befunde": round_befunde,
            })
            st["pending_neutral"] = next_pending
            st["prev_neutral_feedback"] = prev_neutral_feedback

    # -------------------------------------------------------------------------
    # PHASE 2: HEIKEL-WEICHE & HUMOR WAVES (Skill 4 <-> Mechanik <-> Skill 5)
    # -------------------------------------------------------------------------
    humor_eligible: List[str] = []
    for q in questions:
        fid = q["frage_id"]
        st = states[fid]
        all_neutral_ok = all(st["neutral_approved"].get(ag, False) for ag in AGS)
        st["all_neutral_ok"] = all_neutral_ok
        st["neutral_status"] = "geprüft" if all_neutral_ok else "Entscheidung nötig"
        if not all_neutral_ok:
            st["humor_status"] = "gestoppt (Neutral Entscheidung nötig)"
        elif q["heikel"]:
            st["humor_status"] = "entfällt (heikel=Ja)"
        else:
            humor_eligible.append(fid)

    recent_snapshot = list(recent_zone1[-8:])
    recent_block = (
        "\n".join(f"- {s}" for s in recent_snapshot)
        if recent_snapshot
        else "- (noch keine vorherigen Szenen)"
    )

    kernbegriffe: List[str] = []
    for runde in range(1, max_rounds + 1):
        open_h_fids = [fid for fid in humor_eligible if states[fid]["pending_humor"]]
        if not open_h_fids:
            break

        print(f"\n=== BATCH HUMOR R{runde}/{max_rounds} | Skill 4 ({models['skill4']}) -> {len(open_h_fids)} Frage(n) ===")
        s4_requests = []
        for fid in open_h_fids:
            st = states[fid]
            q = st["q"]
            pending_humor = st["pending_humor"]
            neutral_block = "\n".join(f"- **{ag} Jahre:** {st['neutral_texts'][ag]['text']}" for ag in AGS)
            assigned_domain = (
                PARALLEL_SCENE_DOMAINS[st["idx"] % len(PARALLEL_SCENE_DOMAINS)]
                if len(humor_eligible) > 1
                else ""
            )
            domain_hint = (
                f"\n### ZUGEWIESENE ALLTAGS-WELT FÜR ZONE 1 (Batch-Abwechslung)\n"
                f"Nutze für die 4 Altersgruppen verschiedene konkrete Alltagsszenen rund um: **{assigned_domain}** "
                f"(damit sich parallele Fragen dieses Laufs nicht überschneiden).\n"
                if assigned_domain
                else ""
            )
            rework_h_block = ""
            if st["prev_humor_feedback"]:
                lh = ["### Bisherige Humortexte & Korrekturaufträge (NUR offene AGs überarbeiten!):"]
                for ag in AGS:
                    if ag in st["humor_texts"]:
                        tag = "BEREITS FREIGEGEBEN" if st["humor_approved"].get(ag) else "ÜBERARBEITEN"
                        lh.append(f"- **{ag} [{tag}]:** {st['humor_texts'][ag]['text_mit_markierung']}")
                    if ag in st["prev_humor_feedback"]:
                        lh.append(f"  - **Befund:** {st['prev_humor_feedback'][ag]}")
                rework_h_block = "\n".join(lh)

            adopt_hint = (
                "\n- **Übernahme-Modus ab Runde 2:** Wenn für eine offene Altersgruppe ein `Vorschlag` von Prüfer 2 vorliegt und kein harter Faktenfehler (`FEHLER`) eine Neuformulierung erzwingt, übernimm diesen `Vorschlag` **wortwörtlich und unverändert**."
                if runde >= 2 and rework_h_block
                else ""
            )

            s4_user = f"""### INPUT
- **Wortzahl-Tipp:** Ziele möglichst auf die **Mitte** des jeweiligen Wortkorridors, damit keine knappen Randüberschreitungen entstehen.
- **Fett-Blöcke (`**...**`):** Für **2-3** und **4-5** genau **4** Fett-Blöcke (Zone 1 + 2 Einschübe + Zone 3); für **6-7** und **8-10** genau **6** Fett-Blöcke (Zone 1 + 4 Einschübe + Zone 3).{adopt_hint}
- **Frage-ID:** {fid}
- **Frage:** {q['frage']}
- **Hauptgedanke:** {q['hauptgedanke']}
- **Zu erzeugende/überarbeitende Altersgruppen:** {', '.join(pending_humor)}
- **Geprüfte neutrale Fassungen:**
{neutral_block}

### ZULETZT GENUTZTE ZONE-1-SZENEN (andere Szenen/Orte wählen!)
{recent_block}
{domain_hint}
{rework_h_block}
"""
            s4_requests.append({
                "key": f"{fid}_s4_r{runde}",
                "system_prompt": system_prompts["skill4"],
                "user_prompt": s4_user,
                "schema": make_skill4_schema(pending_humor),
                "temperature": 0.75,
            })

        s4_results = client.generate_json_batch(
            model=models["skill4"],
            requests=s4_requests,
            display_name=f"{run_name}-s4-r{runde}",
            poll_interval=poll_interval,
        )

        mech_h_by_fid: Dict[str, Dict[str, dict]] = {}
        s5_requests = []
        for fid in open_h_fids:
            st = states[fid]
            q = st["q"]
            pending_humor = st["pending_humor"]
            s4_res, s4_meta = s4_results.get(f"{fid}_s4_r{runde}", (None, {}))
            if s4_res is None:
                raise RuntimeError(f"Batch Skill 4 fehlgeschlagen für {fid} R{runde}: {s4_meta}")

            for ag in pending_humor:
                st["humor_texts"][ag] = {
                    "text_mit_markierung": s4_res["antworten"][ag]["text_mit_markierung"].strip(),
                    "zone1_szene": s4_res["antworten"][ag]["zone1_szene"].strip(),
                }

            mech_humor = {
                ag: check_humor_text(ag, st["humor_texts"][ag]["text_mit_markierung"], bekanntheitsliste)
                for ag in pending_humor
            }
            mech_h_by_fid[fid] = mech_humor

            neutral_block = "\n".join(f"- **{ag} Jahre:** {st['neutral_texts'][ag]['text']}" for ag in AGS)
            h_lines = []
            for ag in AGS:
                tag = "(zu prüfen)" if ag in pending_humor else "(bereits freigegeben – Kontext)"
                h_lines.append(f"### {fid}-{AG_KEY_MAP[ag]}-H-A ({ag} Jahre) {tag}")
                h_lines.append(st["humor_texts"][ag]["text_mit_markierung"])
                if ag in mech_humor:
                    m = mech_humor[ag]
                    h_lines.append(
                        f"[Exakte Python-Messung: {m['words']} Wörter (Richtkorridor {m['corridor'][0]}-{m['corridor'][1]}), "
                        f"Fett-Blöcke={m['bold_blocks']}, Fehler={m['errors'] or 'keine'}, "
                        f"Hinweise={m['warnings'] or 'keine'}]"
                    )
                h_lines.append("")

            s5_user = f"""### INPUT ZUM PRÜFEN (Prüfer 2 – unabhängig)
- **Frage-ID:** {fid}
- **Frage & Hauptgedanke:** {q['frage']} | {q['hauptgedanke']}
- **In dieser Runde verbindlich zu bewertende Altersgruppen:** {', '.join(pending_humor)}
- **4 geprüfte Neutralfassungen:**
{neutral_block}

### ZU PRÜFENDE LUSTIGE TEXTE
{chr(10).join(h_lines)}
"""
            s5_requests.append({
                "key": f"{fid}_s5_r{runde}",
                "system_prompt": system_prompts["skill5"],
                "user_prompt": s5_user,
                "schema": make_skill5_schema(pending_humor),
                "temperature": 0.2,
            })

        print(f"=== BATCH HUMOR R{runde}/{max_rounds} | Skill 5 ({models['skill5']}) -> {len(open_h_fids)} Frage(n) ===")
        s5_results = client.generate_json_batch(
            model=models["skill5"],
            requests=s5_requests,
            display_name=f"{run_name}-s5-r{runde}",
            poll_interval=poll_interval,
        )

        for fid in open_h_fids:
            st = states[fid]
            pending_humor = st["pending_humor"]
            mech_humor = mech_h_by_fid[fid]
            s5_res, s5_meta = s5_results.get(f"{fid}_s5_r{runde}", (None, {}))
            if s5_res is None:
                raise RuntimeError(f"Batch Skill 5 fehlgeschlagen für {fid} R{runde}: {s5_meta}")

            for wk in s5_res.get("wortkandidaten", []):
                if wk.get("wort"):
                    st["wortkandidaten"].append({
                        "wort": wk["wort"].strip(),
                        "vorkommen": wk.get("vorkommen", fid).strip(),
                        "quelle": "Skill 5 (Humor Prüfer 2)",
                        "kontext": wk.get("kontext", "").strip(),
                    })

            next_pending_h = []
            round_befunde_h = {}
            newly_approved_h = []
            prev_humor_feedback = {}

            for ag in pending_humor:
                verdict = s5_res["urteile"][ag]
                m = mech_humor[ag]
                s5_ok = verdict["status"] == "FREIGABE"
                mech_ok = m["ok"]
                if s5_ok and mech_ok:
                    st["humor_approved"][ag] = True
                    newly_approved_h.append(ag)
                else:
                    st["humor_approved"][ag] = False
                    next_pending_h.append(ag)
                    parts = []
                    if not mech_ok:
                        parts.append(f"[Mechanik] {'; '.join(m['errors'])}")
                    if not s5_ok:
                        parts.append(f"[Skill 5: {verdict['status']}] {verdict['befund']}")
                        if verdict.get("korrekturvorschlag"):
                            parts.append(f"Vorschlag: {verdict['korrekturvorschlag']}")
                    combined = " | ".join(parts)
                    round_befunde_h[ag] = combined
                    prev_humor_feedback[ag] = combined

            st["humor_log"].append({
                "runde": runde,
                "gepruefte_ags": list(pending_humor),
                "freigegeben": newly_approved_h,
                "offen": list(next_pending_h),
                "befunde": round_befunde_h,
            })
            st["pending_humor"] = next_pending_h
            st["prev_humor_feedback"] = prev_humor_feedback

    for fid in humor_eligible:
        st = states[fid]
        all_humor_ok = all(st["humor_approved"].get(ag, False) for ag in AGS)
        st["humor_status"] = "geprüft" if all_humor_ok else "Entscheidung nötig"
        for ag in AGS:
            sc = st["humor_texts"].get(ag, {}).get("zone1_szene", "")
            if sc:
                recent_zone1.append(f"{fid} ({ag}): {sc}")
    if humor_eligible:
        save_recent_zone1_scenes(zone1_state_path, recent_zone1, max_keep=8)

    # -------------------------------------------------------------------------
    # BUILD OUTPUT RECORDS
    # -------------------------------------------------------------------------
    results: List[Dict[str, Any]] = []
    for q in questions:
        fid = q["frage_id"]
        st = states[fid]
        texte_rows = []
        for ag in AGS:
            nt = st["neutral_texts"][ag]["text"]
            fw = st["neutral_texts"][ag]["fachwoerter"]
            texte_rows.append({
                "Text-ID": f"{fid}-{AG_KEY_MAP[ag]}-N-A",
                "Frage-ID": fid,
                "Frage": q["frage"],
                "Unterkategorie": q["unterkategorie"],
                "Alter": ag,
                "Stil": "neutral",
                "Typ": "Antwort",
                "Text": nt,
                "Wörter": count_words(nt, strip_markdown=False),
                "Fachwörter": fw,
                "Status": "geprüft" if st["neutral_approved"].get(ag) else "Entscheidung nötig",
            })
            if ag in st["humor_texts"]:
                marked = st["humor_texts"][ag]["text_mit_markierung"]
                clean = strip_bold_markers(marked)
                texte_rows.append({
                    "Text-ID": f"{fid}-{AG_KEY_MAP[ag]}-H-A",
                    "Frage-ID": fid,
                    "Frage": q["frage"],
                    "Unterkategorie": q["unterkategorie"],
                    "Alter": ag,
                    "Stil": "humorvoll",
                    "Typ": "Antwort",
                    "Text": clean,
                    "Wörter": count_words(clean, strip_markdown=False),
                    "Fachwörter": "",
                    "Status": "geprüft" if st["humor_approved"].get(ag) else "Entscheidung nötig",
                })

        protokoll = {
            "frage_id": fid,
            "frage": q["frage"],
            "heikel": q["heikel"],
            "neutral_status": st["neutral_status"],
            "neutral_runden": len(st["neutral_log"]),
            "neutral_log": st["neutral_log"],
            "humor_status": st["humor_status"],
            "humor_runden": len(st["humor_log"]),
            "humor_log": st["humor_log"],
            "humor_marked_texts": {
                ag: st["humor_texts"][ag]["text_mit_markierung"] for ag in AGS if ag in st["humor_texts"]
            },
        }
        print(
            f"  [{fid}] Fertig -> Neutral: {st['neutral_status']} ({len(st['neutral_log'])} R) "
            f"| Humor: {st['humor_status']} ({len(st['humor_log'])} R)"
        )
        results.append({"texte": texte_rows, "protokoll": protokoll, "wortkandidaten": st["wortkandidaten"]})
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="LERNWELT Produktions-Workflow (Skill 2->5) direkt über die Google Gemini API."
    )
    parser.add_argument("--input", required=True, type=Path, help="Eingabedatei (.xlsx, .csv oder .json)")
    parser.add_argument("--run-name", default="", help="Optionaler Basisname für die Ausgabedateien")
    parser.add_argument("--max-rounds", type=int, default=5, help="Max. Korrekturschleifen je Phase (Standard: 5)")
    parser.add_argument("--workers", type=int, default=1, help="Anzahl paralleler Fragen (Standard: 1, z. B. 4)")
    parser.add_argument("--batch", action="store_true", help="Gemini Batch API verwenden (50 %% günstiger, wellenweise)")
    parser.add_argument("--batch-poll", type=int, default=15, help="Batch-Polling-Intervall in Sekunden (Standard: 15)")
    parser.add_argument("--resume", action="store_true", help="Bereits in <run-name>.json fertige Fragen überspringen")
    parser.add_argument("--all-flash", action="store_true", help="Alle Skills auf gemini-flash-latest laufen lassen (bereits Standard)")
    parser.add_argument("--model-skill2", default="", help="Modell für Skill 2 (Standard: gemini-flash-latest)")
    parser.add_argument("--model-skill3", default="", help="Modell für Skill 3 (Standard: gemini-flash-latest)")
    parser.add_argument("--model-fachwort", default="", help="Modell für Fachwort-Prüfer (Standard: gemini-flash-latest)")
    parser.add_argument("--model-skill4", default="", help="Modell für Skill 4 (Standard: gemini-flash-latest)")
    parser.add_argument("--model-skill5", default="", help="Modell für Skill 5 (Standard: gemini-flash-latest)")
    parser.add_argument("--thinking-authors", default="low", choices=["minimal", "low", "medium", "high"], help="Thinking-Level für Autoren Skill 2 & 4 (Standard: low)")
    parser.add_argument("--thinking-reviewers", default="medium", choices=["minimal", "low", "medium", "high"], help="Thinking-Level für Prüfer Skill 3, Fachwort-Prüfer & 5 (Standard: medium)")
    parser.add_argument("--thinking-level", default="", choices=["", "minimal", "low", "medium", "high"], help="Optional: überschreibt Thinking-Level für alle Skills")
    args = parser.parse_args()

    load_dotenv(WF_ROOT / ".env")
    client = GeminiClient()

    models = dict(DEFAULT_MODELS)
    if args.all_flash:
        models = {k: "gemini-flash-latest" for k in DEFAULT_MODELS}
    if args.model_skill2:
        models["skill2"] = args.model_skill2
    if args.model_skill3:
        models["skill3"] = args.model_skill3
    if args.model_fachwort:
        models["fachwort_pruefer"] = args.model_fachwort
    if args.model_skill4:
        models["skill4"] = args.model_skill4
    if args.model_skill5:
        models["skill5"] = args.model_skill5

    if args.thinking_level:
        thinking_levels = {k: args.thinking_level for k in DEFAULT_THINKING_LEVELS}
    else:
        thinking_levels = {
            "skill2": args.thinking_authors,
            "skill3": "low",
            "fachwort_pruefer": args.thinking_reviewers,
            "skill4": args.thinking_authors,
            "skill5": args.thinking_reviewers,
        }

    input_path = args.input if args.input.is_absolute() else (WORKSPACE / args.input)
    questions = load_questions(input_path)
    bekanntheitsliste = load_bekanntheitsliste(WF_ROOT / "data" / "bekanntheitsliste.json")
    bekanntheitsliste_md = format_bekanntheitsliste_for_prompt(bekanntheitsliste)
    zone1_state_path = WF_ROOT / "state" / "recent_zone1_scenes.json"
    recent_zone1 = load_recent_zone1_scenes(zone1_state_path)

    # Full, unaltered SKILL.md + Bekanntheitsliste in systemInstruction (maximizes Gemini Context Caching!)
    system_prompts = {}
    for k, p in SKILL_PATHS.items():
        skill_text = p.read_text(encoding="utf-8")
        system_prompts[k] = (
            f"Arbeite streng und vollständig nach folgendem Skill-Regelwerk.\n\n"
            f"{skill_text}\n\n"
            f"### VERBINDLICHE BEKANNTHEITSLISTE\n{bekanntheitsliste_md}"
        )

    # Explicit Context Caching for Pro models (Skill 4 & 5)
    if not args.batch:
        for k in ("skill4", "skill5"):
            if "pro" in models[k]:
                cname = client.create_cached_content(models[k], system_prompts[k], ttl_seconds=3600)
                if cname:
                    CACHED_CONTENTS[k] = cname
                    print(f"[Cache] {k} ({models[k]}) -> {cname}")

    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    run_name = args.run_name or f"api_{ts}_{input_path.stem}"
    workers = max(1, int(args.workers))

    all_texte: List[dict] = []
    all_protokolle: List[dict] = []
    all_wortkandidaten: List[dict] = []
    seen_wk = set()
    done_fids = set()

    # Optional --resume: load already-finished questions from existing <run_name>.json
    existing_json = WF_ROOT / "output" / f"{run_name}.json"
    if args.resume and existing_json.exists():
        prev = json.loads(existing_json.read_text(encoding="utf-8"))
        all_texte = list(prev.get("texte", []))
        all_protokolle = list(prev.get("pruefprotokolle", []))
        all_wortkandidaten = list(prev.get("wortkandidaten", []))
        for wk in all_wortkandidaten:
            seen_wk.add((wk.get("wort", "").lower(), wk.get("vorkommen", "")))
        for p in all_protokolle:
            if p.get("frage_id"):
                done_fids.add(p["frage_id"])
        # Restore prior API usage totals so final cost reflects the full run
        prev_by_model = prev.get("meta", {}).get("api_usage", {}).get("by_model", {})
        if prev_by_model:
            with client._lock:
                for m, st in prev_by_model.items():
                    client.usage_totals[m] = dict(st)
        print(f"Resume aktiv: {len(done_fids)} bereits fertige Frage(n) übernommen ({sorted(done_fids)}).")

    pending_questions = [q for q in questions if q["frage_id"] not in done_fids]
    order_index = {q["frage_id"]: idx for idx, q in enumerate(questions)}
    state_lock = threading.Lock()

    print(
        f"Starte API-Lauf '{run_name}' | {len(pending_questions)} offene von {len(questions)} Frage(n) "
        f"| Workers: {workers} | Modelle: {models} | Thinking: {thinking_levels}"
    )

    def save_checkpoint() -> Any:
        # Keep output sorted in original input question order
        all_protokolle.sort(key=lambda p: order_index.get(p.get("frage_id", ""), 999999))
        all_texte.sort(
            key=lambda t: (
                order_index.get(t.get("Frage-ID", ""), 999999),
                0 if t.get("Stil") == "neutral" else 1,
                AGS.index(t["Alter"]) if t.get("Alter") in AGS else 99,
            )
        )
        usage_summary = client.summary()
        payload = {
            "meta": {
                "run_name": run_name,
                "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
                "input_file": str(input_path),
                "model": f"API ({models}, thinking={thinking_levels})",
                "models_by_skill": models,
                "thinking_levels": thinking_levels,
                "workers": workers,
                "max_rounds": args.max_rounds,
                "question_count": len(all_protokolle),
                "api_usage": usage_summary,
            },
            "texte": all_texte,
            "pruefprotokolle": all_protokolle,
            "wortkandidaten": all_wortkandidaten,
        }
        jp, mp = write_outputs(WF_ROOT / "output", run_name, payload)
        cost_lines = [
            "\n---",
            "## API-Nutzung & Kostenschätzung (Gemini API)",
            f"- **Geschätzte Gesamtkosten:** ~${usage_summary['total_estimated_cost_usd']:.4f} USD",
        ]
        for m, stats in usage_summary["by_model"].items():
            cost_lines.append(
                f"- `{m}`: {stats['calls']} Calls | Input: {stats['prompt_tokens']:,} Tokens "
                f"(davon gecacht: {stats['cached_tokens']:,}) | Output: {stats['output_tokens']:,} Tokens "
                f"| ~${stats['estimated_cost_usd']:.4f} USD"
            )
        with mp.open("a", encoding="utf-8") as fh:
            fh.write("\n".join(cost_lines) + "\n")
        return jp, mp, usage_summary

    json_path, md_path, usage_summary = None, None, client.summary()

    def _run_and_record(q: Dict[str, Any]) -> None:
        nonlocal json_path, md_path, usage_summary
        q_idx = order_index.get(q["frage_id"], 0)
        dom = PARALLEL_SCENE_DOMAINS[q_idx % len(PARALLEL_SCENE_DOMAINS)] if (workers > 1 and len(questions) > 1) else ""
        res = process_question(
            q=q,
            client=client,
            models=models,
            system_prompts=system_prompts,
            bekanntheitsliste=bekanntheitsliste,
            recent_zone1=recent_zone1,
            zone1_state_path=zone1_state_path,
            max_rounds=args.max_rounds,
            state_lock=state_lock,
            thinking_levels=thinking_levels,
            assigned_domain=dom,
        )
        with state_lock:
            all_texte.extend(res["texte"])
            all_protokolle.append(res["protokoll"])
            for wk in res["wortkandidaten"]:
                key = (wk["wort"].lower(), wk["vorkommen"])
                if key not in seen_wk:
                    seen_wk.add(key)
                    all_wortkandidaten.append(wk)
            json_path, md_path, usage_summary = save_checkpoint()

    if args.batch and pending_questions:
        batch_results = process_questions_batch(
            questions=pending_questions,
            client=client,
            models=models,
            system_prompts=system_prompts,
            bekanntheitsliste=bekanntheitsliste,
            recent_zone1=recent_zone1,
            zone1_state_path=zone1_state_path,
            max_rounds=args.max_rounds,
            poll_interval=max(5, int(args.batch_poll)),
            run_name=run_name,
        )
        for res in batch_results:
            all_texte.extend(res["texte"])
            all_protokolle.append(res["protokoll"])
            for wk in res["wortkandidaten"]:
                key = (wk["wort"].lower(), wk["vorkommen"])
                if key not in seen_wk:
                    seen_wk.add(key)
                    all_wortkandidaten.append(wk)
        json_path, md_path, usage_summary = save_checkpoint()
    elif workers == 1 or len(pending_questions) <= 1:
        for q in pending_questions:
            _run_and_record(q)
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [pool.submit(_run_and_record, q) for q in pending_questions]
            for fut in concurrent.futures.as_completed(futs):
                fut.result()

    if json_path is None:
        json_path, md_path, usage_summary = save_checkpoint()

    print("\n=== FERTIG ===")
    print(f"JSON    : {json_path}")
    print(f"Markdown: {md_path}")
    print(f"Kosten  : ~${usage_summary['total_estimated_cost_usd']:.4f} USD (Details in JSON & MD)")


if __name__ == "__main__":
    main()
