# LERNWELT Produktions-Vorlage: All-Flash (`gemini-flash-latest`)

## 1. Standard-Konfiguration (ab sofort Default)
In `run_production_api.py` ist **`gemini-flash-latest`** für alle Skills als Standard hinterlegt:
- **Modelle:** `skill2`, `skill3`, `fachwort_pruefer`, `skill4`, `skill5` → `gemini-flash-latest`
- **Thinking-Level:** Autoren (`skill2`, `skill4`) = `low` | Prüfer (`skill3`, `fachwort_pruefer`, `skill5`) = `medium`
- **Standard-Aufruf:**
  ```bash
  python -u produktions_workflow/run_production_api.py --input "<pfad_zur_csv_oder_xlsx>" --workers 4 --run-name "<laufname>"
  ```

---

## 2. Warum Flash? (Vorteile im Überblick)
1. **Deutlich geringere Kosten:** Mit `~$0.3098 USD` für 4 Fragen liegt All-Flash v2 rund **75 % unter Pro v3** (`~$1.2449 USD`) und **39 % unter All-Flash v1** (`~$0.5065 USD`).
2. **Höhere API-Limits & Stabilität:** `gemini-flash-latest` bietet höhere tägliche Anfragelimits (RPD) und höhere Minuten-Limits (RPM/TPM) als Pro – ideal für parallele Läufe mit `--workers 4` ohne häufige `429`-Rate-Limits.
3. **Schnellerer Durchlauf:** Der komplette 4-Fragen-Lauf (Neutral + Humor inkl. Prüfung) war in **3m 31s** (30 Calls) abgeschlossen.

---

## 3. Hohe Qualität der Arbeit (Referenzlauf `api_allflash_koerper_4fragen_v2`)
- **Erfolgsquote:** **4 von 4 Fragen** vollständig `geprüft` (jeweils maximal 2 Runden pro Phase; kein Hänger bei `Entscheidung nötig`).
- **Strenge & präzise Prüfung:** Durch die aktuellen Skill- und Workflow-Verbesserungen fängt Flash zuverlässig anatomische Unschärfen, Abstandsverletzungen zwischen `**...**`-Markierungen und Numerus-Fehler ab (z. B. `F00042` 8–10).
- **Konsequente Fachwort-Treue:** Kernbegriffe (wie *Sauerstoff* und *Kohlendioxid* bei `F00028`) bleiben in allen Altersstufen erhalten und werden altersgerecht erklärt.

---

## 4. Referenz-Ausgabedateien (Vorlage)
- **Markdown-Report:** `produktions_workflow/output/api_allflash_koerper_4fragen_v2.md`
- **JSON-Rohdaten:** `produktions_workflow/output/api_allflash_koerper_4fragen_v2.json`
