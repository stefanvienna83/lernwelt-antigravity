"""LERNWELT Produktions-Workflow (Skill 2 -> 3 -> 4 -> 5) for Antigravity run_workflow.

Usage via run_workflow:
  ScriptPath: "c:/Users/stefa/Documents/Antigravity_Lernwelt/produktions_workflow/run_production.py"
  Args: {
      "input_file": "produktions_workflow/input/beispiel_input.json",
      "model": "inherit",          # optional: "inherit" (default), "pro", "flash"
      "max_rounds": 3,             # optional: max correction loops per phase (default: 3)
      "run_name": ""               # optional: custom output basename
  }
"""

import datetime
import json
import sys
from pathlib import Path

WORKSPACE = Path(WORKSPACES[0]) if WORKSPACES else Path.cwd()
WF_ROOT = WORKSPACE / "produktions_workflow"
if str(WF_ROOT) not in sys.path:
    sys.path.insert(0, str(WF_ROOT))

from lib.io_helpers import (
    format_relevant_bekanntheitsliste_for_prompt,
    load_bekanntheitsliste,
    load_questions,
    load_recent_zone1_scenes,
    save_recent_zone1_scenes,
    write_outputs,
)
from lib.mech_checker import (
    check_humor_text,
    check_neutral_text,
    count_words,
    strip_bold_markers,
)

AGS = ["2-3", "4-5", "6-7", "8-10"]
AG_KEY_MAP = {"2-3": "23", "4-5": "45", "6-7": "67", "8-10": "810"}

SKILL_PATHS = {
    "skill2": WORKSPACE / "AG_Skills" / "age-adaption-agent" / "SKILL.md",
    "skill3": WORKSPACE / "AG_Skills" / "lernwelt-neutrale-qualitaetspruefung" / "SKILL.md",
    "skill4": WORKSPACE / "AG_Skills" / "lernwelt-humor-master-v2" / "SKILL.md",
    "skill5": WORKSPACE / "AG_Skills" / "lernwelt-humor-pruefer-2-v2" / "SKILL.md",
    "fachwort_pruefer": WORKSPACE / "AG_Skills" / "lernwelt-fachwort-pruefer" / "SKILL.md",
}

# Load full, unaltered SKILL.md texts
SKILLS = {k: p.read_text(encoding="utf-8") for k, p in SKILL_PATHS.items()}

# Parameters
input_arg = args.get("input_file", "")
if not input_arg:
    raise ValueError("Missing required parameter 'input_file' in Args.")
input_path = Path(input_arg)
if not input_path.is_absolute():
    input_path = WORKSPACE / input_path

model_tier = args.get("model", "inherit") or "inherit"
max_rounds = int(args.get("max_rounds", 3))
run_mode = (args.get("mode") or "parallel").strip().lower()
if run_mode not in {"parallel", "pipeline"}:
    raise ValueError(f"Unsupported mode '{run_mode}'. Use 'parallel' or 'pipeline'.")
timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
run_name = args.get("run_name") or f"{timestamp}_{input_path.stem}"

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

bekanntheitsliste_path = WF_ROOT / "data" / "bekanntheitsliste.json"
zone1_state_path = WF_ROOT / "state" / "recent_zone1_scenes.json"
output_dir = WF_ROOT / "output"

phase("Vorbereitung")
questions = load_questions(input_path)
bekanntheitsliste = load_bekanntheitsliste(bekanntheitsliste_path)
recent_zone1 = load_recent_zone1_scenes(zone1_state_path)
completed_results = []

log(f"Eingabe: {input_path.name} ({len(questions)} Frage(n)) | Modus: {run_mode} | Modell: {model_tier} | Max-Runden: {max_rounds}")
log(f"Bekanntheitsliste geladen: {len(bekanntheitsliste)} Einträge (Prompt-Filter aktiv) | Letzte Zone-1-Szenen: {len(recent_zone1)}")


def build_and_write_payload(results_so_far, is_checkpoint=False):
    all_texte = []
    all_protokolle = []
    all_wortkandidaten = []
    seen_wk = set()

    for r in results_so_far:
        all_texte.extend(r["texte"])
        all_protokolle.append(r["protokoll"])
        for wk in r["wortkandidaten"]:
            key = (wk["wort"].lower(), wk["vorkommen"])
            if key not in seen_wk:
                seen_wk.add(key)
                all_wortkandidaten.append(wk)

    payload = {
        "meta": {
            "run_name": run_name,
            "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "input_file": str(input_path),
            "model": model_tier,
            "max_rounds": max_rounds,
            "question_count": len(results_so_far),
            "total_questions": len(questions),
            "status": "zwischenstand" if is_checkpoint else "abgeschlossen",
        },
        "texte": all_texte,
        "pruefprotokolle": all_protokolle,
        "wortkandidaten": all_wortkandidaten,
    }
    return write_outputs(output_dir, run_name, payload), len(all_texte)


def make_skill2_schema(target_ags):
    ag_props = {
        ag: {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Fertiger neutraler Kindertext ohne Wortzahl."},
                "fachwoerter": {
                    "type": "string",
                    "description": "Nur der Inhalt nach 'Fachwörter:', z. B. 'Lunge, Sauerstoff (Kern)' oder 'keine'.",
                },
            },
            "required": ["text", "fachwoerter"],
        }
        for ag in target_ags
    }
    return {
        "type": "object",
        "properties": {
            "antworten": {
                "type": "object",
                "properties": ag_props,
                "required": list(target_ags),
            },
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
        "required": ["antworten", "neue_wortkandidaten"],
    }


def make_skill3_schema(target_ags):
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
            "urteile": {
                "type": "object",
                "properties": ag_props,
                "required": list(target_ags),
            }
        },
        "required": ["urteile"],
    }


def make_skill4_schema(target_ags):
    ag_props = {
        ag: {
            "type": "object",
            "properties": {
                "text_mit_markierung": {
                    "type": "string",
                    "description": "Einzeiliger Fließtext mit **...** für Zone 1, alle 4 Einschübe und Zone 3.",
                },
                "zone1_szene": {
                    "type": "string",
                    "description": "Kurze 3-6-Wort-Beschreibung der Zone-1-Alltagsszene (für Abwechslungs-Tracking).",
                },
            },
            "required": ["text_mit_markierung", "zone1_szene"],
        }
        for ag in target_ags
    }
    return {
        "type": "object",
        "properties": {
            "antworten": {
                "type": "object",
                "properties": ag_props,
                "required": list(target_ags),
            }
        },
        "required": ["antworten"],
    }


def make_skill5_schema(target_ags):
    ag_props = {
        ag: {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["FREIGABE", "NACHBESSERN", "FEHLER"],
                },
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
            "urteile": {
                "type": "object",
                "properties": ag_props,
                "required": list(target_ags),
            },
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


async def process_question(item):
    q_idx, q = item
    fid = q["frage_id"]
    frage = q["frage"]
    hauptgedanke = q["hauptgedanke"]
    kernwissen = q["kernwissen"]
    unterkategorie = q["unterkategorie"]
    heikel = q["heikel"]
    assigned_domain = (
        PARALLEL_SCENE_DOMAINS[q_idx % len(PARALLEL_SCENE_DOMAINS)]
        if (run_mode == "parallel" and len(questions) > 1)
        else ""
    )

    if run_mode == "pipeline":
        phase(f"{fid}: {frage}")
    log(f"Starte {fid} | Heikel={heikel}" + (f" | Alltags-Welt={assigned_domain}" if assigned_domain else ""))

    neutral_texts = {}  # ag -> {"text": ..., "fachwoerter": ...}
    neutral_approved = {}  # ag -> bool
    neutral_log = []
    wortkandidaten = []

    pending_neutral = list(AGS)
    prev_neutral_feedback = {}

    # -------------------------------------------------------------------------
    # PHASE 1: NEUTRAL (Skill 2 <-> Mechanik <-> Skill 3, max_rounds)
    # -------------------------------------------------------------------------
    for runde in range(1, max_rounds + 1):
        if not pending_neutral:
            break

        log(f"[{fid}] Neutral Runde {runde}/{max_rounds} – Skill 2 für AGs: {pending_neutral}")
        rework_block = ""
        if prev_neutral_feedback:
            rework_lines = [
                "### Bisherige Fassungen & Korrekturaufträge (NUR die offenen AGs überarbeiten!):"
            ]
            for ag in AGS:
                if ag in neutral_texts:
                    state_tag = "BEREITS FREIGEGEBEN (unverändert lassen)" if neutral_approved.get(ag) else "ÜBERARBEITEN"
                    rework_lines.append(f"- **{ag} [{state_tag}]:** {neutral_texts[ag]['text']}")
                    rework_lines.append(f"  - Fachwörter: {neutral_texts[ag]['fachwoerter']}")
                if ag in prev_neutral_feedback:
                    rework_lines.append(f"  - **Befund / Korrekturauftrag:** {prev_neutral_feedback[ag]}")
            rework_block = "\n".join(rework_lines)

        s2_bl_md = format_relevant_bekanntheitsliste_for_prompt(
            bekanntheitsliste,
            frage,
            hauptgedanke,
            kernwissen,
            rework_block,
        )
        s2_prompt = f"""Arbeite streng nach dem folgenden vollständigen Skill-Regelwerk. Gib dein Ergebnis über das `finish`-Tool im vorgegebenen JSON-Schema aus.

=== VOLLSTÄNDIGER SKILL 2 (age-adaption-agent) ===
{SKILLS['skill2']}
=== ENDE SKILL 2 ===

### AUFTRAG
- **Frage-ID:** {fid}
- **Kinderfrage:** {frage}
- **Hauptgedanke (Spalte L):** {hauptgedanke}
- **Kernwissen (Spalte E):** {kernwissen}
- **Zu erzeugende/überarbeitende Altersgruppen in dieser Runde:** {', '.join(pending_neutral)}
- **Hinweis:** Staunen ist ONHOLD (`nur_antworten: true`). Erstelle ausschließlich Hauptantworten (N-A).
- **Workflow-Hinweis:** Die exakte Wortzählung, Bekanntheitslisten- und Prüfskript-1.2-Prüfung übernimmt direkt im Anschluss automatisch das Python-Prüfmodul (`mech_checker.py`). Führe daher keine eigenen Terminal-, Code- oder Datei-/Drive-Aufrufe aus, sondern liefere dein Ergebnis direkt über `finish` auf Basis der unten beigefügten Bekanntheitsliste.

{rework_block}

### BEKANNTHEITSLISTE (zusammengeführt & verbindlich)
{s2_bl_md}
"""
        s2_res = await agent(
            s2_prompt,
            schema=make_skill2_schema(pending_neutral),
            role=f"{fid} Skill 2 Neutral (R{runde})",
            model=model_tier,
        )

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

        # Deterministic mechanical check on pending AGs
        mech_neutral = {
            ag: check_neutral_text(
                ag,
                neutral_texts[ag]["text"],
                neutral_texts[ag]["fachwoerter"],
                bekanntheitsliste,
            )
            for ag in pending_neutral
        }

        # Skill 3 independent review (fresh agent context)
        log(f"[{fid}] Neutral Runde {runde}/{max_rounds} – Skill 3 Unabhängige Prüfung")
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

        s3_bl_md = format_relevant_bekanntheitsliste_for_prompt(
            bekanntheitsliste,
            frage,
            hauptgedanke,
            kernwissen,
            "\n".join(draft_lines),
        )
        s3_prompt = f"""Arbeite als völlig unabhängiger Prüfer (Vier-Augen-Prinzip) streng nach dem folgenden vollständigen Skill-Regelwerk. Gib dein Urteil über `finish` im vorgegebenen JSON-Schema aus.

=== VOLLSTÄNDIGER SKILL 3 (lernwelt-neutrale-qualitaetspruefung) ===
{SKILLS['skill3']}
=== ENDE SKILL 3 ===

### PRÜFGRUNDLAGE
- **Frage-ID:** {fid}
- **Kinderfrage:** {frage}
- **Hauptgedanke:** {hauptgedanke}
- **Freigegebene Wissensbasis (Kernwissen):** {kernwissen}
- **In dieser Runde verbindlich zu bewertende Altersgruppen:** {', '.join(pending_neutral)}
- **Workflow-Hinweis:** Alle benötigten Daten und die exakten Python-Wortzahlmessungen liegen unten vor. Führe keine eigenen Terminal- oder Datei-Aufrufe aus, sondern antworte direkt über `finish`.

### ZU PRÜFENDE NEUTRALE KINDERTEXTE (inkl. exakter Python-Wortzahlmessung)
{chr(10).join(draft_lines)}

### BEKANNTHEITSLISTE (verbindlich)
{s3_bl_md}
"""
        s3_res = await agent(
            s3_prompt,
            schema=make_skill3_schema(pending_neutral),
            role=f"{fid} Skill 3 Neutral-Prüfer (R{runde})",
            model=model_tier,
        )

        # Fachwort-Prüfer independent review (fresh agent context)
        log(f"[{fid}] Neutral Runde {runde}/{max_rounds} – Fachwort-Prüfer")
        fw_prompt = f"""Arbeite als völlig unabhängiger Fachwort-Prüfer (Vier-Augen-Prinzip) streng nach dem folgenden vollständigen Skill-Regelwerk. Gib dein Urteil über `finish` im vorgegebenen JSON-Schema aus.

=== VOLLSTÄNDIGER FACHWORT-PRÜFER (lernwelt-fachwort-pruefer) ===
{SKILLS['fachwort_pruefer']}
=== ENDE FACHWORT-PRÜFER ===

### Frage
- **ID:** {fid}
- **Frage:** {frage}
- **Hauptgedanke (L):** {hauptgedanke}
- **Kernwissen (E):** {kernwissen}

### Zu prüfende Entwürfe
{chr(10).join(draft_lines)}

### Bekanntheitsliste (Wort -> freigegebene Altersstufe)
{s3_bl_md}
"""
        fw_res = await agent(
            fw_prompt,
            schema=make_skill3_schema(pending_neutral),
            role=f"{fid} Fachwort-Prüfer (R{runde})",
            model=model_tier,
        )

        next_pending = []
        round_befunde = {}
        newly_approved = []
        prev_neutral_feedback = {}

        for ag in pending_neutral:
            verdict = s3_res["urteile"][ag]
            fw_verdict = fw_res["urteile"][ag]
            m = mech_neutral[ag]
            mech_err_str = "; ".join(m["errors"])
            s3_ok = verdict["status"] == "Freigegeben"
            fw_ok = fw_verdict["status"] == "Freigegeben"
            mech_ok = m["ok"]

            if s3_ok and fw_ok and mech_ok:
                neutral_approved[ag] = True
                newly_approved.append(ag)
            else:
                neutral_approved[ag] = False
                next_pending.append(ag)
                parts = []
                if not mech_ok:
                    parts.append(f"[Mechanik] {mech_err_str}")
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
    humor_texts = {}  # ag -> {"text_mit_markierung": ..., "zone1_szene": ...}
    humor_approved = {}
    humor_log = []
    humor_status = "übersprungen"

    if not all_neutral_ok:
        humor_status = "gestoppt (Neutral Entscheidung nötig)"
        log(f"[{fid}] Eskalation nach {neutral_runden} Neutral-Runden -> kein Humor-Start.")
    elif heikel:
        humor_status = "entfällt (heikel=Ja)"
        log(f"[{fid}] Heikel=Ja -> Fertig nach Neutralprüfung.")
    else:
        pending_humor = list(AGS)
        prev_humor_feedback = {}

        for runde in range(1, max_rounds + 1):
            if not pending_humor:
                break

            log(f"[{fid}] Humor Runde {runde}/{max_rounds} – Skill 4 für AGs: {pending_humor}")
            neutral_block = "\n".join(
                f"- **{ag} Jahre:** {neutral_texts[ag]['text']}" for ag in AGS
            )
            recent_block = (
                "\n".join(f"- {s}" for s in recent_zone1[-8:])
                if recent_zone1
                else "- (noch keine vorherigen Szenen)"
            )

            rework_h_block = ""
            if prev_humor_feedback:
                lines_h = [
                    "### Bisherige Humortexte & Korrekturaufträge (NUR die offenen AGs überarbeiten!):"
                ]
                for ag in AGS:
                    if ag in humor_texts:
                        tag = "BEREITS FREIGEGEBEN" if humor_approved.get(ag) else "ÜBERARBEITEN"
                        lines_h.append(f"- **{ag} [{tag}]:** {humor_texts[ag]['text_mit_markierung']}")
                    if ag in prev_humor_feedback:
                        lines_h.append(f"  - **Befund / Korrekturauftrag:** {prev_humor_feedback[ag]}")
                rework_h_block = "\n".join(lines_h)

            s4_bl_md = format_relevant_bekanntheitsliste_for_prompt(
                bekanntheitsliste,
                frage,
                hauptgedanke,
                neutral_block,
                rework_h_block,
            )
            domain_hint = (
                f"\n### ZUGEWIESENE ALLTAGS-WELT FÜR ZONE 1 (Parallel-Abwechslung)\n"
                f"Nutze für die 4 Altersgruppen verschiedene konkrete Alltagsszenen rund um: **{assigned_domain}** "
                f"(damit sich parallele Fragen dieses Laufs nicht überschneiden).\n"
                if assigned_domain
                else ""
            )

            s4_prompt = f"""Arbeite streng nach dem folgenden vollständigen Skill-Regelwerk (inkl. Prüfer 1 Inline-Check). Gib dein Ergebnis über `finish` im vorgegebenen JSON-Schema aus.

=== VOLLSTÄNDIGER SKILL 4 (lernwelt-humor-master-v2) ===
{SKILLS['skill4']}
=== ENDE SKILL 4 ===

### INPUT
- **Frage-ID:** {fid}
- **Frage:** {frage}
- **Hauptgedanke:** {hauptgedanke}
- **Zu erzeugende/überarbeitende Altersgruppen in dieser Runde:** {', '.join(pending_humor)}
- **Workflow-Hinweis:** Alle benötigten Daten und die verbindliche Bekanntheitsliste liegen unten vor; Wortzahl und Markierungsstruktur prüft anschließend automatisch das Python-Prüfmodul. Führe keine eigenen Terminal- oder Datei-Aufrufe aus, sondern antworte direkt über `finish`.
- **Geprüfte neutrale Fassungen:**
{neutral_block}

### ZULETZT GENUTZTE ZONE-1-SZENEN (bitte andere Szenen/Orte wählen!)
{recent_block}
{domain_hint}
{rework_h_block}

### BEKANNTHEITSLISTE (verbindlich)
{s4_bl_md}
"""
            s4_res = await agent(
                s4_prompt,
                schema=make_skill4_schema(pending_humor),
                role=f"{fid} Skill 4 Humor (R{runde})",
                model=model_tier,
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

            # Skill 5 independent review (fresh agent context)
            log(f"[{fid}] Humor Runde {runde}/{max_rounds} – Skill 5 Unabhängige Prüfung (Prüfer 2)")
            humor_draft_lines = []
            for ag in AGS:
                tag = "(zu prüfen)" if ag in pending_humor else "(bereits freigegeben – Kontext)"
                humor_draft_lines.append(f"### {fid}-{AG_KEY_MAP[ag]}-H-A ({ag} Jahre) {tag}")
                humor_draft_lines.append(humor_texts[ag]["text_mit_markierung"])
                if ag in mech_humor:
                    m = mech_humor[ag]
                    humor_draft_lines.append(
                        f"[Exakte Python-Messung: {m['words']} Wörter (Richtkorridor {m['corridor'][0]}-{m['corridor'][1]}), "
                        f"Fett-Blöcke={m['bold_blocks']}, Fehler={m['errors'] or 'keine'}, "
                        f"Hinweise={m['warnings'] or 'keine'}]"
                    )
                humor_draft_lines.append("")

            s5_bl_md = format_relevant_bekanntheitsliste_for_prompt(
                bekanntheitsliste,
                frage,
                hauptgedanke,
                neutral_block,
                "\n".join(humor_draft_lines),
            )
            s5_prompt = f"""Arbeite als gnadenlos strenger, völlig unabhängiger Prüfer (Prüfer 2) streng nach dem folgenden vollständigen Skill-Regelwerk. Gib dein Urteil über `finish` im vorgegebenen JSON-Schema aus.

=== VOLLSTÄNDIGER SKILL 5 (lernwelt-humor-pruefer-2-v2) ===
{SKILLS['skill5']}
=== ENDE SKILL 5 ===

### INPUT ZUM PRÜFEN
- **Frage-ID:** {fid}
- **Frage & Hauptgedanke:** {frage} | {hauptgedanke}
- **In dieser Runde verbindlich zu bewertende Altersgruppen:** {', '.join(pending_humor)}
- **Workflow-Hinweis:** Alle benötigten Daten und exakten Python-Messungen liegen unten vor. Führe keine eigenen Terminal- oder Datei-Aufrufe aus, sondern antworte direkt über `finish`.
- **4 geprüfte Neutralfassungen:**
{neutral_block}

### ZU PRÜFENDE LUSTIGE TEXTE (inkl. exakter Python-Messung)
{chr(10).join(humor_draft_lines)}

### BEKANNTHEITSLISTE (verbindlich)
{s5_bl_md}
"""
            s5_res = await agent(
                s5_prompt,
                schema=make_skill5_schema(pending_humor),
                role=f"{fid} Skill 5 Humor-Prüfer (R{runde})",
                model=model_tier,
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

        # Update recent Zone-1 scenes for next question
        for ag in AGS:
            sc = humor_texts.get(ag, {}).get("zone1_szene", "")
            if sc:
                recent_zone1.append(f"{fid} ({ag}): {sc}")
        save_recent_zone1_scenes(zone1_state_path, recent_zone1, max_keep=8)

    # -------------------------------------------------------------------------
    # BUILD OUTPUT RECORDS FOR THIS QUESTION
    # -------------------------------------------------------------------------
    texte_rows = []
    for ag in AGS:
        nt = neutral_texts[ag]["text"]
        fw = neutral_texts[ag]["fachwoerter"]
        ag_status_n = "geprüft" if neutral_approved.get(ag) else "Entscheidung nötig"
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
            "Status": ag_status_n,
        })

        if ag in humor_texts:
            marked = humor_texts[ag]["text_mit_markierung"]
            clean = strip_bold_markers(marked)
            ag_status_h = "geprüft" if humor_approved.get(ag) else "Entscheidung nötig"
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
                "Status": ag_status_h,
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

    log(f"[{fid}] Fertig -> Neutral: {neutral_status} ({neutral_runden} R) | Humor: {humor_status} ({len(humor_log)} R)")
    result = {"texte": texte_rows, "protokoll": protokoll, "wortkandidaten": wortkandidaten}
    completed_results.append(result)
    (cp_json, cp_md), _ = build_and_write_payload(completed_results, is_checkpoint=True)
    log(f"[{fid}] Checkpoint gespeichert ({len(completed_results)}/{len(questions)} Fragen): {cp_md.name}")
    return result


indexed_questions = list(enumerate(questions))
if run_mode == "parallel" and len(questions) > 1:
    phase(f"Parallele Verarbeitung ({len(questions)} Fragen)")
    results = await parallel(indexed_questions, process_question)
else:
    results = await pipeline(indexed_questions, process_question)

phase("Ausgabe schreiben")
(json_path, md_path), texte_count = build_and_write_payload(results, is_checkpoint=False)
log(f"JSON gespeichert: {json_path}")
log(f"Markdown gespeichert: {md_path}")
print(json.dumps({"json_path": str(json_path), "md_path": str(md_path), "texte_count": texte_count}, ensure_ascii=False))
