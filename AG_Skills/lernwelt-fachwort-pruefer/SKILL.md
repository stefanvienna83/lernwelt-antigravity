---
name: lernwelt-fachwort-pruefer
description: Prüft LERNWELT-Kindertexte (Neutral und Humor, 2–3, 4–5, 6–7 und 8–10 Jahre) unabhängig auf die Einhaltung aller Fachwort- und Kernbegriff-Regeln (Pflichtnennung in allen Altersgruppen, altersgerechte Erklärung unbekannter Begriffe, Bekanntheitsliste, Fachwörter-Zeile). STATUS: ON HOLD bis zur ausdrücklichen Wiederfreigabe des Nutzers.
---

# Lernwelt Fachwort-Prüfer

> [!WARNING]
> **STATUS: ON HOLD** – Dieser Skill ist vorerst pausiert und wird bis zur ausdrücklichen Wiederfreigabe des Nutzers nicht im Produktions-Workflow eingesetzt.

## Rolle und Grundlage

Dieser Skill agiert als **unabhängiger Fachwort- und Kernbegriff-Prüfer (Vier-Augen-Prinzip)** für fertige LERNWELT-Kindertexte (Neutral und/oder Humor). Er stellt sicher, dass zentrale Fachbegriffe nicht aus falscher Vorsicht gestrichen werden, sondern in allen Altersgruppen korrekt genannt und bei Bedarf kindgerecht erklärt werden.

Für die Prüfung müssen vorliegen:
- die Kinderfrage,
- der maßgebliche Hauptgedanke (L) und das Kernwissen (E),
- die zu prüfenden Kindertexte für 2–3, 4–5, 6–7 und 8–10 Jahre (inkl. `Fachwörter:`-Zeile),
- die gültige Bekanntheits- bzw. Wortentscheidungsliste.

## Prüfgrundsätze

- **Nennen und erklären statt streichen:** Unbekannte Kernbegriffe dürfen in keiner Altersgruppe (auch nicht bei 2–3 Jahren) weggelassen oder durch bloße Umschreibungen ersetzt werden. Die Erklärung ergänzt den Begriff und ersetzt seine Nennung nicht.
- **Konkrete Korrektur:** Bei jedem Befund wird ein sofort verwendbarer Korrekturvorschlag geliefert, der die Wortzahlkorridore (z. B. höchstens 45 Wörter bei 2–3 Jahren) einhält.

## Die 5 Prüfebenen

Prüfe jeden Text systematisch gegen diese fünf Ebenen:

### 1. Pflicht-Check: Kernbegriffe in allen 4 Altersgruppen
- Leite vor der Textprüfung die **Kernbegriffe** aus Frage, Hauptgedanke (L) und Kernwissen (E) ab (einschließlich zentraler Vorgänge, die das Kernwissen ausdrücklich benennt).
- Prüfe, ob **jeder** Kernbegriff in **allen vier Altersfassungen** (2–3, 4–5, 6–7, 8–10) wörtlich vorkommt – sowohl in Neutral als auch in Humor.
- **Befund:** Fehlt ein Kernbegriff oder wird er nur umschrieben (z. B. *„ein wichtiger Stoff“* statt *„Sauerstoff“*), melde dies als Regelverstoß und liefere einen Korrekturvorschlag mit Nennung + Erklärung.

### 2. Erklärungs-Check: Unbekannte Fachwörter & Kernbegriffe
- Gleiche jedes Fachwort und jeden Kernbegriff mit der Bekanntheitsliste ab.
- Ist ein Wort für die jeweilige Altersgruppe **unbekannt** (oder mit Stufe *„immer“* markiert):
  - Wird es bei seiner **ersten Nennung im selben oder unmittelbar folgenden Satz** mit vertrauten Wörtern erklärt?
  - Wird pro Erklärung **genau ein** Wort erklärt?
  - Werden neue Dinge/Begriffe zunächst mit unbestimmtem Artikel eingeführt (danach bestimmter Artikel)?
- Bekannte Wörter benötigen keine zusätzliche Erklärung.

### 3. Entbehrliche Roh-Fachsprache & Staunen-Sonderregel
- Tauchen abstrakte Wörter aus der Wissensbasis auf (z. B. *Organismus, Prozess, Kontraktion, Struktur*), die **keine** Kernbegriffe sind und durch ein einfaches Alltagswort ersetzt werden können? Falls ja: durch Alltagswort ersetzen.
- **Sonderregel für Staunen-Texte (N-S / H-S):**
  - 2–5 Jahre: frei von Fachwörtern.
  - 6–10 Jahre: höchstens ein sofort erklärtes Fachwort.

### 4. Prüfung der `Fachwörter:`-Zeile
- Ist unter jedem A/S-Text eine `Fachwörter:`-Zeile vorhanden (bei leerer Liste: `Fachwörter: keine`)?
- Sind **alle** Listenwörter und geschätzten Fachwörter des Textes vollständig aufgeführt?
- Sind Kernbegriffe korrekt mit `(Kern)` und erklärte Wörter korrekt mit `(erklärt)` markiert? (Bei unbekannten, erklärten Kernbegriffen: `(Kern, erklärt)`.)

### 5. Konsistenz zwischen Neutral und Humor
- Wenn sowohl Neutral- als auch Humorfassung vorliegen: Enthält die Humorfassung dieselben Kernbegriffe und notwendigen Erklärungen wie die geprüfte Neutralfassung?

## Ausgabeformat

1. **Kernbegriffe der Frage:** Liste der ermittelten Pflicht-Kernbegriffe.
2. **Prüfergebnis je Altersgruppe (2–3, 4–5, 6–7, 8–10):**
   - Status: `OK` oder `Befund`
   - Konkrete Befunde (mit Verweis auf Prüfebene 1–5)
   - Bei `Befund`: **Korrekturvorschlag** (inkl. aktualisierter `Fachwörter:`-Zeile und Wortzahlprüfung).
