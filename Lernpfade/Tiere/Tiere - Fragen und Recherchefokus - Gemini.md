# Tiere – Fragen, Recherchefokus und Gemini-Prompt

Arbeitsgrundlage sind die vier finalen PDFs im [Drive-Ordner Tiere](https://drive.google.com/drive/folders/1kcbgJSOLhEMj-9s6O4ObD06qxfWowPFT) und der Fragenkatalog 2.1. Die Tabellen übernehmen den Katalogwortlaut und den Recherchefokus. Die Zuordnung folgt der Reihenfolge in den PDFs.

**64 Verwendungen, 63 verschiedene Katalogfragen, 28 Stationen.** F02300 kommt in zwei Lernpfaden vor. F00221 und F01904 sind im Katalog als *heikel* markiert.

### Welche IDs sinnvoll sind

Jede Frage behält ihre **globale Fragen-ID** als Schlüssel für die Wissensbasis. Die **LP-ID** kennzeichnet den Lernpfad, die **Stations-ID** seinen Abschnitt. Die Zuordnung steht bei der Verwendung der Frage. So kann etwa `F02300` in `TIERE-LP02-S04` und `TIERE-LP03-S02` vorkommen und denselben Wissensbaustein nutzen. Wenn eine Anwendung eine eindeutige Kennung pro Vorkommen benötigt, reicht die Kombination `TIERE-LP02-S04/F02300`.

## 1. Prompt für Gemini

Kopiere den Prompt in Gemini und hänge diese Markdown-Datei als Arbeitsliste an.

```text
Du erstellst die fachliche Wissensbasis für die vier LERNWELT-Lernpfade der Hauptkategorie Tiere. Verwende dafür den geladenen Skill `lernwelt-wissensrecherche-standard`. Die Markdown-Datei „Tiere – Fragen und Recherchefokus – Gemini“ ist deine Arbeitsliste.

Arbeite die 63 verschiedenen Fragen-IDs in Teil 2 in der Reihenfolge ihres ersten Auftretens ab. Behalte Fragen-ID und Katalogwortlaut bei. Nutze den zugehörigen Recherchefokus als Arbeitsauftrag und die Stationsangaben als Kontext für passende Beispiele. Erstelle pro Fragen-ID genau einen Wissensbaustein und gib darin alle Stationen an, die ihn verwenden. F02300 gehört zu TIERE-LP02-S04 und TIERE-LP03-S02 und erhält einen gemeinsamen Baustein.

Behandle Verweise auf andere Fragen als Hinweise zum Zuschnitt oder zur Wiederverwendung. Bei einem Verweis auf eine gemeinsame Wissensbasis nutze den bestehenden Baustein, wenn er vorliegt. Für F02397 ist F02396 die gemeinsame Basis. Teil 3 enthält dafür den vollständigen Recherchefokus. Wenn der Baustein fehlt, erstelle einmal eine gemeinsame Fassung und weise beide IDs aus. Ein Quellen- oder Querverweis außerhalb der Arbeitsliste löst keinen zusätzlichen eigenständigen Rechercheauftrag aus.

Prüfe fachliche Aussagen anhand geeigneter, verlässlicher Quellen. Verwende bei veränderlichen Angaben aktuelle Primärquellen. Bei F01904 nenne für Beispiele die Quelle und den Stand der Schutzbewertung. Kennzeichne offene oder umstrittene Befunde. Erfinde keine Quellen, Belege oder Links. Falls kein Quellenzugriff möglich ist, markiere die betroffenen Bausteine als noch zu verifizieren. Formuliere die als heikel markierten Themen sachlich, altersbewusst und ohne Dramatisierung.

Gib die Wissensbasis auf Deutsch als Markdown aus. Beginne pro Baustein mit der unveränderten Frage und ID, dann mit einem einfachen Kernsatz. Nutze kurze Stichpunkte mit fett gesetzten Stichwörtern, konkrete Beispiele und eine verständliche Alltagssprache. Lege den Schwerpunkt auf den Recherchefokus. Altersfassungen, Einführungen und Brückentexte sind ein späterer Arbeitsschritt.

Verwende pro Baustein dieses Muster:

## Fxxxxx – Originalfrage
**Verwendung**  Stations-ID(s)
Kernsatz als direkte Antwort.

- **Stichwort**  Kurze Erklärung.
- **Beispiel**  Anschauliches Beispiel aus dem fachlichen Kontext.

**Quellen**  Verifizierte Links mit kurzem Quellentitel.

Schließe mit einer Abdeckungskontrolle ab. Liste bearbeitete IDs, offene Prüfungen und bei einer Teilausgabe die nächste noch offene ID auf. Teil 4 führt den Honigbienen-Vorschlag separat. Er gehört erst nach Freigabe und Vergabe einer Fragen-ID in die Wissensbasis.
```

## 2. Fragen und Recherchefokus nach Lernpfad

### TIERE-LP01 · Woran erkennen wir, zu welcher Gruppe ein Tier gehört?

18 Katalogfragen in 7 Stationen.

#### TIERE-LP01-S01 · Körper der Tiere

**UK** Körper der Tiere (K02-U01)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00184` | Was ist ein Tier? | Erkläre, was Tiere als Gruppe von Lebewesen ausmacht, und zeige die Spannweite vom Schwamm bis zum Hund. F02088 führt in die Einteilung der Tiere ein. |
| Vertiefung | `F00185` | Welche Körperteile haben Tiere? | Vergleiche an wenigen Tierarten Körperteile für Wahrnehmung, Nahrungsaufnahme und Fortbewegung. Zeige, welche Teile häufig vorkommen und wie unterschiedlich sie aussehen können. F00189 erklärt die Vielfalt der Körperformen. |

#### TIERE-LP01-S02 · Auffällige Körpermerkmale

**UK** Warum sehen Tiere so aus? (K02-U24)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F01845` | Warum haben manche Tiere Streifen oder Flecken? | Vergleiche mögliche Funktionen von Streifen und Flecken bei verschiedenen Tierarten. F02330 prüft die Erklärungen speziell für Zebras. |
| Vertiefung | `F00190` | Warum hat eine Giraffe einen langen Hals? | Erkläre, welche Vorteile ein langer Hals Giraffen etwa bei der Nahrungssuche bringt. Prüfe die Belege für verschiedene Erklärungen, wie der lange Hals im Laufe der Evolution entstand. F00189 behandelt unterschiedliche Körperformen allgemein. |

#### TIERE-LP01-S03 · Tierarten erkennen

**UK** Tierarten & Vergleiche (K02-U21)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00313` | Was ist eine Tierart? | Erkläre den Begriff Tierart anhand eines geeigneten Beispiels. Zeige, wie Merkmale, Verwandtschaft und bei vielen Tieren die Möglichkeit gemeinsamer fruchtbarer Nachkommen bei der Einordnung helfen. F00312 erklärt die Entstehung neuer Arten. |
| Vertiefung | `F00312` | Warum gibt es so viele verschiedene Tierarten? | Erkläre anhand eines Beispiels, wie sich getrennte Populationen über viele Generationen zu verschiedenen Arten entwickeln können. Zeige die Rolle von Variation, Lebensbedingungen und Zeit. F00313 erklärt den Begriff Tierart. |

#### TIERE-LP01-S04 · Von Tierarten zu Tiergruppen

**UK** Tiergruppen: Wirbeltiere & wirbellose Tiere (K02-U22)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F02088` | In welche Gruppen kann man Tiere einteilen? | Gib einen Überblick über die Einteilung von Tieren nach Verwandtschaft. Nutze Wirbeltiere und wirbellose Tiere zur Orientierung und zeige, dass die Wirbellosen viele unterschiedliche Gruppen umfassen. F02237 und F02239 nennen Gruppen und Beispiele. |
| Vertiefung | `F02235` | Was sind Wirbeltiere? | Wirbeltiere über die Wirbelsäule erklären und verschiedene Tiergruppen als Beispiele zeigen. Gemeinsame Wissensbasis mit F02236. |
| Vertiefung | `F02238` | Was sind wirbellose Tiere? | Erkläre den Sammelbegriff wirbellose Tiere über das Fehlen einer Wirbelsäule. Zeige kurz die Vielfalt der Körperformen. F02239 stellt konkrete Gruppen und Beispiele vor, F02235 erklärt Wirbeltiere. |
| Vertiefung | `F02242` | Was unterscheidet Säugetiere, Vögel, Fische, Reptilien und Amphibien voneinander? | Vergleiche Säugetiere, Vögel, Fische, Reptilien und Amphibien anhand typischer Merkmale wie Körperbedeckung, Atmung und Fortpflanzung. Nutze passende Ausnahmen, damit kein einzelnes Merkmal überbewertet wird. F02241 zeigt das Bestimmen an einem Tier. |

#### TIERE-LP01-S05 · Säugetiere erkennen

**UK** Säugetiere (K02-U14)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F01841` | Was ist ein Säugetier? | Definiere Säugetiere anhand gemeinsamer Merkmale wie Milchbildung und Haaren in mindestens einer Lebensphase. Nutze auch ein weniger offensichtliches Beispiel. F02076 vertieft Milch als Nahrung, F01903 die Einordnung von Walen. |
| Vertiefung | `F01902` | Bin ich auch ein Säugetier? | Wende die Säugetiermerkmale auf Menschen an und zeige an Milchbildung und Haaren, warum sie dazugehören. F01841 definiert die Gruppe allgemein. |

#### TIERE-LP01-S06 · Vögel erkennen

**UK** Vögel (K02-U15)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00273` | Was ist ein Vogel? | Erkläre, woran man Vögel erkennt, und nutze Federn als Merkmal, das auch flugunfähige Vögel haben. F00274 vertieft die Aufgaben der Federn, F00276 das Fliegen. |
| Vertiefung | `F00274` | Warum haben Vögel Federn? | Vergleiche, wie verschiedene Federn beim Wärmen, Fliegen und bei der Verständigung helfen. F00276 erklärt den Flug, F00279 die Rolle der Flügel bei Pinguinen. |

#### TIERE-LP01-S07 · Fische und Wale vergleichen

**UK** Fische & Meerestiere (K02-U16), Tiergruppen: Wirbeltiere & wirbellose Tiere (K02-U22)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00281` | Was ist ein Fisch? | Erkläre, woran man Fische typischerweise erkennt, und gib Beispiele für Knochen- und Knorpelfische. F00282 und F00283 vertiefen Kiemen und Flossen, F01903 grenzt Wale ab. |
| Vertiefung | `F00282` | Wie atmen Fische unter Wasser? | Erkläre, wie Wasser an den Kiemen vorbeiströmt und gelöster Sauerstoff ins Blut gelangt. F00285 behandelt die Grenzen der Kiemenatmung an Land, F00286 die Luftatmung von Walen. |
| Vertiefung | `F00286` | Wie atmen Wale? | Erkläre die Luftatmung von Walen und warum sie dafür zur Oberfläche kommen. F00287 vertieft das Auftauchen bei Delfinen, F01843 stellt Meeressäuger vor. |
| Vertiefung | `F02241` | Wie erkenne ich, zu welcher Gruppe ein Tier gehört? | Zeige an einem konkreten Tier, wie man beobachtbare Merkmale Schritt für Schritt prüft und die Gruppe bestimmt. Verwende ein zweites Merkmal, wenn Körperform oder Lebensraum allein zu einem falschen Schluss führen können. F02242 vergleicht die Merkmale der Wirbeltiergruppen. |

### TIERE-LP02 · Wie kommt ein Tier in seiner Umwelt zurecht?

15 Katalogfragen in 7 Stationen.

#### TIERE-LP02-S01 · Lebensräume

**UK** Zuhause & Lebensräume von Tieren (K02-U05)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00214` | Was ist ein Lebensraum (Tiere)? | Definiere Lebensraum anhand der Bedingungen, die eine Tierart zum Leben und zur Fortpflanzung braucht. F00215 zeigt Beispiele für Lebensräume, F00216 vertieft Schutz- und Ruheplätze. |
| Vertiefung | `F00215` | Wo leben Tiere? | Zeige an Beispielen, welche Tiere in Wald, Gewässer, Wüste oder anderen Lebensräumen leben. F00214 erklärt den Begriff, F00217 bis F00219 vertiefen einzelne Lebensweisen. |

#### TIERE-LP02-S02 · Nahrung

**UK** Tiernahrung & Fressen (K02-U04)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00206` | Was fressen Tiere? | Gib anhand konkreter Tiere einen Überblick über pflanzliche und tierische Nahrung sowie Mischkost. Die Begriffe vertiefen F00207 bis F00209, die Gründe für unterschiedliche Ernährung erklärt F00210. |
| Vertiefung | `F00210` | Warum fressen verschiedene Tiere unterschiedliche Nahrung? | Erkläre, wie Körperbau, Verdauung und verfügbare Nahrung die Ernährungsweisen verschiedener Tierarten prägen. F01594 vertieft, warum manche Tiere andere Tiere fressen. Gemeinsame Wissensbasis mit F01596. |

#### TIERE-LP02-S03 · Wahrnehmung

**UK** Sinne der Tiere (K02-U02)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00192` | Was sind die Sinne der Tiere? | Gib einen Überblick über Sinne, mit denen Tiere Nahrung, Gefahren und Artgenossen wahrnehmen. Zeige an Beispielen, dass ihre Sinne je nach Lebensweise unterschiedlich ausgeprägt sind. F02075 vertieft Wahrnehmungen, die dem Menschen fehlen. |
| Vertiefung | `F02075` | Haben Tiere Sinne, die Menschen nicht haben? | Stelle Wahrnehmungen vor, für die Menschen kein entsprechendes Sinnesorgan haben, etwa das Erkennen elektrischer Felder bei manchen Fischen. Ordne Echoortung als besondere Nutzung des Hörens ein. F00192 bietet den Überblick über Tiersinne. |

#### TIERE-LP02-S04 · Angeborenes Verhalten

**UK** Instinkte der Tiere (K02-U23)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F02300` | Woher wissen Tiere, was sie tun müssen, ohne es zu lernen? | Angeborenes Verhalten allgemein mit Menschenfragen abstimmen. F02301 gezielt auf Tierbabys beziehen. |
| Vertiefung | `F02305` | Woher wissen Tiere, was sie essen können und was giftig ist? | Zeige anhand von Tieren, wie Geruch, Geschmack, Beobachtung und Erfahrung bei der Nahrungswahl zusammenspielen. Erkläre, warum Tiere dabei auch Fehler machen. F00210 behandelt die unterschiedlichen Ernährungsweisen von Tierarten. |

#### TIERE-LP02-S05 · Fortbewegung

**UK** Fortbewegung von Tieren (K02-U03)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00199` | Wie bewegen sich Tiere fort? | Vergleiche Laufen, Kriechen, Schwimmen und Fliegen anhand passender Tiere. Zeige jeweils, welche Körperteile die Bewegung ermöglichen. F00200, F00202 und F00276 vertiefen einzelne Bewegungsarten. |
| Vertiefung | `F00200` | Warum laufen manche Tiere und andere kriechen? | Vergleiche die Fortbewegung eines laufenden Tiers mit der einer schlängelnden Schlange. Zeige, wie Beine oder Rumpfmuskeln und der Kontakt zum Boden Vortrieb erzeugen. F00199 gibt den Überblick. |

#### TIERE-LP02-S06 · Schutz vor Gefahr

**UK** Überleben & Schutz von Tieren (K02-U09)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00244` | Wie schützen sich Tiere? | Gib einen Überblick über Schutz durch Flucht, Verstecken, Körpermerkmale und Verhalten. Verwende je ein Beispiel. F00245 bis F00250 vertiefen einzelne Strategien. |
| Vertiefung | `F00245` | Was ist Tarnung? | Erkläre, wie Farbe, Form oder Verhalten ein Tier vor seinem Hintergrund schwerer erkennbar machen. F00250 behandelt das Nachahmen anderer Tiere, F01845 die Funktionen von Streifen und Flecken. |

#### TIERE-LP02-S07 · Überleben im Winter

**UK** Tiere im Winter (K02-U10)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F01898` | Wie kommen Tiere durch den Winter? | Vergleiche Überwinterungsstrategien als Antworten auf Kälte und knappe Nahrung. F01897 fragt nach Aufenthaltsorten, F01900 und F01901 vertiefen Insekten und Vögel. |
| Vertiefung | `F02306` | Woher wissen Tiere, dass der Winter kommt? | Erkläre, welche Anzeichen Tiere nutzen, um sich auf den Winter vorzubereiten. F01898 behandelt Überwinterungsstrategien, F01901 den Aufenthalt von Vögeln. |
| Vertiefung | `F01900` | Wo sind die Insekten im Winter? | Erkläre Überwinterungsorte und Entwicklungsstadien bei Insekten. F01897 gibt den Überblick über Tiere. |

### TIERE-LP03 · Wie leben Tiere miteinander?

16 Katalogfragen in 7 Stationen.

#### TIERE-LP03-S01 · Fürsorge für den Nachwuchs

**UK** Tierfamilien & Tierbabys (K02-U06)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00225` | Warum kümmern sich manche Tiereltern um ihre Babys? | Erkläre, wie Füttern, Wärmen oder Bewachen die Überlebenschancen von Tierjungen verbessern können. F02350 vertieft Schutzstrategien, F02077 das Lernen von den Eltern. |
| Vertiefung | `F02350` | Wie schützen Tiere ihren Nachwuchs? | Vergleiche konkrete Schutzstrategien für Eier und Jungtiere, etwa Verstecken, Tragen oder Verteidigen. F00225 erklärt den Nutzen elterlicher Fürsorge insgesamt. |

#### TIERE-LP03-S02 · Angeborenes Verhalten

**UK** Instinkte der Tiere (K02-U23)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F02300` | Woher wissen Tiere, was sie tun müssen, ohne es zu lernen? | Angeborenes Verhalten allgemein mit Menschenfragen abstimmen. F02301 gezielt auf Tierbabys beziehen. |
| Vertiefung | `F02301` | Woher wissen Tierbabys gleich nach der Geburt, was sie tun müssen? | Zeige an neugeborenen Tierjungen, welche Handlungen sie ohne Übung ausführen und welche Reize sie auslösen, etwa Saugen oder Folgen bei geeigneten Arten. F02300 erklärt angeborenes Verhalten allgemein, F02302 das Erkennen von Elterntieren. |
| Vertiefung | `F02397` | Was ist Mutterinstinkt? | Gemeinsame Wissensbasis unter F02396 führen. |

#### TIERE-LP03-S03 · Tierverhalten verstehen

**UK** Tierverhalten (K02-U08)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00236` | Was ist Tierverhalten? | Definiere Tierverhalten anhand beobachtbarer Handlungen beim Fressen, Ruhen, Lernen oder Zusammenleben. F02300 behandelt angeborenes Verhalten, F00241 erlerntes Verhalten. |
| Vertiefung | `F00237` | Warum spielen Tiere? | Erkläre anhand von Spielbewegungen oder spielerischen Kämpfen, welche Fähigkeiten Tiere dabei üben können. F00238 behandelt Auseinandersetzungen um Ressourcen und Rang. |
| Vertiefung | `F00241` | Können Tiere lernen? | Vergleiche Lernen durch Erfahrung, Beobachtung und Übung an konkreten Tierbeispielen. F02077 vertieft das Lernen von Eltern, F00242 das Erinnern. |

#### TIERE-LP03-S04 · Allein oder in der Gruppe

**UK** Tierverhalten (K02-U08)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00239` | Warum leben manche Tiere in Gruppen? | Erkläre verschiedene Gründe, aus denen Tiere in Gruppen leben. Eine Herde und ihr besonderer Nutzen sind der Schwerpunkt von F02353. |
| Vertiefung | `F00240` | Warum leben manche Tiere alleine? | Zeige an zwei Arten mit überwiegend einzelgängerischer Lebensweise, wie Nahrung, Platzbedarf oder Jagdverhalten eine Rolle spielen. Berücksichtige zeitweise Kontakte zur Paarung oder Jungenaufzucht. F00239 behandelt Gruppenleben. |

#### TIERE-LP03-S05 · Laute und menschliche Sprache

**UK** Tierkommunikation (K02-U07)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00228` | Wie verständigen sich Tiere? | Vergleiche Laut-, Sicht-, Geruchs- und Berührungssignale anhand konkreter Situationen. Zeige, welche Information ein anderes Tier daraus gewinnen kann. F00229, F00233 und F00234 vertiefen einzelne Signalwege. |
| Vertiefung | `F00229` | Warum machen Tiere Geräusche? | Erkläre, wann Tiere Laute zum Warnen, zur Kontaktaufnahme oder zur Partnersuche einsetzen. F00230 und F00231 vertiefen Hunde und Katzen, F00232 den Vogelgesang. |
| Vertiefung | `F02078` | Verstehen Tiere, was wir Menschen sagen? | Zeige anhand geeigneter Beispiele, wie Tiere gelernte Wörter und akustische Signale mit Handlungen oder Dingen verbinden. Unterscheide die Wirkung von Wörtern, Tonfall und Gesten. F02079 behandelt die umgekehrte Verständigungsrichtung. |

#### TIERE-LP03-S06 · Verständigung ohne Laute

**UK** Tierkommunikation (K02-U07)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00234` | Können sich Tiere verständigen, ohne ein Geräusch zu machen? | Vergleiche sichtbare Bewegungen, Berührung und andere lautlose Signale anhand konkreter Tierbeispiele. F00233 vertieft Gerüche als Signal, F00228 gibt den Überblick. |
| Vertiefung | `F00233` | Können sich Tiere über Gerüche verständigen? | Zeige, wie Duftmarken und Duftspuren Informationen über Anwesenheit, Revier oder Wege vermitteln. F00195 erklärt die Geruchswahrnehmung bei Hunden, F00234 stellt weitere lautlose Signale vor. |

#### TIERE-LP03-S07 · Zusammenleben bei Ameisen und Honigbienen

**UK** Insekten & andere Kleintiere (K02-U17)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00295` | Wie leben Ameisen zusammen? | Erkläre an einem Ameisenstaat, wie Fortpflanzung, Brutpflege, Nahrungssuche und Verständigung organisiert sind. F00296 behandelt die Kraft einzelner Ameisen. |

### TIERE-LP04 · Welche Verantwortung haben Menschen für Tiere?

15 Katalogfragen in 7 Stationen.

#### TIERE-LP04-S01 · Wildtiere

**UK** Wilde Tiere (K02-U11)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00251` | Was ist ein wildes Tier? | Erkläre, was ein wildes Tier ausmacht, und nutze ein Stadttier als Beispiel dafür, dass Wildtiere auch nahe bei Menschen leben. F00263 vergleicht Bauernhof- und Wildtiere, F01790 vertieft Stadttiere. |
| Vertiefung | `F00252` | Wie finden wilde Tiere Wasser und Futter? | Zeige an Tieren aus unterschiedlichen Lebensräumen, wie Sinne, Erfahrung und Bewegung beim Auffinden von Nahrung und Wasser helfen. F00206 behandelt die Nahrung selbst. |

#### TIERE-LP04-S02 · Bauernhoftiere

**UK** Bauernhoftiere (K02-U12), Bedrohte Tiere & Tierschutz (K02-U20)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00258` | Was ist ein Bauernhoftier? | Definiere Bauernhoftiere über die Haltung auf einem landwirtschaftlichen Betrieb und gib typische Beispiele. F00259 erklärt die Gründe für Nutztierhaltung, F00263 vergleicht gehaltene Tiere mit Wildtieren. |
| Vertiefung | `F00259` | Warum halten Menschen Nutztiere? | Gib einen Überblick über Zwecke der Nutztierhaltung, etwa Lebensmittel, Wolle oder Arbeit. F00260 und F00261 vertiefen Kühe und Hühner, F02254 die Herkunft konkreter Lebensmittel. |
| Vertiefung | `F02084` | Warum ist es wichtig, Tiere zu schützen? | Zeige an Beispielen, welchen Beitrag Tiere zu Ökosystemen leisten und warum der Schutz von Arten und Lebensräumen wichtig ist. F01906 behandelt konkrete Möglichkeiten zu helfen. |

#### TIERE-LP04-S03 · Haustiere

**UK** Haustiere (K02-U13)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00265` | Was ist ein Haustier? | Erkläre den Begriff Haustier im Sinn eines vom Menschen zu Hause gehaltenen Tiers und gib typische Beispiele. Ordne den weiteren Begriff des domestizierten Tiers kurz ein. F00266 behandelt die Gründe fürs Halten. |
| Vertiefung | `F00267` | Was braucht ein Haustier? | Vergleiche die täglichen Bedürfnisse zweier Haustierarten an Futter, Wasser, Platz, Rückzug und Pflege. F00270 vertieft Bewegung, F00272 die langfristige Verantwortung. |
| Vertiefung | `F00272` | Warum bedeutet ein Haustier Verantwortung? | Erkläre Verantwortung anhand von Aufgaben, die täglich und über Jahre anfallen, etwa Versorgung, Betreuung im Urlaub und die Organisation tierärztlicher Hilfe. F00267 beschreibt die Bedürfnisse des Tiers. |

#### TIERE-LP04-S04 · Begegnungen mit Tieren

**UK** Tiere verstehen & richtig mit ihnen umgehen (K02-U25), Wilde Tiere (K02-U11)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F02354` | Wie erkenne ich, ob ein Tier Kontakt möchte oder Abstand braucht? | Zeige an vertrauten Tieren, wie Körperhaltung, Bewegung und Situation Hinweise auf Kontaktbereitschaft oder Rückzug geben. Nutze für Hunde das Zusammenspiel mehrerer Signale. F02355 bis F02357 vertiefen einzelne Hundesignale. |
| Vertiefung | `F00255` | Warum sollten wir wilde Tiere nicht anfassen? | Erkläre, wie Nähe und Anfassen Wildtiere stressen und weshalb sie sich wehren können. Zeige, wie Kinder sie mit Abstand beobachten können. F01905 behandelt den Umgang mit verletzten Wildtieren. |

#### TIERE-LP04-S05 · Lebensraum und Lebensraumverlust

**UK** Zuhause & Lebensräume von Tieren (K02-U05)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F00216` | Warum brauchen Tiere ein Zuhause? | Erkläre, wofür Tiere sichere Plätze brauchen, etwa zum Ruhen, zum Schutz vor Wetter oder für ihre Jungen. Beziehe feste Bauten und wechselnde Verstecke ein. F00214 behandelt den gesamten Lebensraum. |
| Vertiefung | `F00221` *(heikel)* | Was passiert, wenn ein Tier seinen Lebensraum verliert? | Zeige, wie Lebensraumverlust Nahrung, Schutz und Fortpflanzung beeinträchtigt und wovon es abhängt, ob Tiere ausweichen können. F00318 behandelt das Aussterben ganzer Arten. |

#### TIERE-LP04-S06 · Warum Schutz nötig ist

**UK** Bedrohte Tiere & Tierschutz (K02-U20)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F01904` *(heikel)* | Gibt es Tiere, die es bald nicht mehr gibt? | Stelle ausgewählte bedrohte Tierarten anhand aktueller Schutzbewertungen vor. Erkläre, wie ein hohes Aussterberisiko festgestellt wird und warum der zukünftige Verlauf offen bleibt. F00318 erklärt Ursachen des Aussterbens. |

#### TIERE-LP04-S07 · Wie Hilfe aussieht

**UK** Bedrohte Tiere & Tierschutz (K02-U20)

| Rolle | Fragen-ID | Katalogfrage | Recherchefokus |
| --- | --- | --- | --- |
| Ankerfrage | `F01906` | Wie kann ich Tieren helfen? | Was kann ich in meiner Umgebung tun, um wild lebende Tiere und ihre Lebensräume zu schützen? |
| Vertiefung | `F01905` | Wer kümmert sich um verletzte wilde Tiere? | Erkläre, welche örtlichen Fachstellen verletzte Wildtiere aufnehmen oder Hilfe koordinieren. Veranschauliche, wie ein Kind aus Abstand eine erwachsene Person auf die Situation aufmerksam machen kann. F00255 behandelt Abstand zu Wildtieren allgemein. |

## 3. Gemeinsame Wissensbasis für F02397

Bei **F02397 „Was ist Mutterinstinkt?“** verweist der Fragenkatalog auf **F02396**. Der dort hinterlegte Recherchefokus lautet:

> Erkläre, was mit „Mutterinstinkt“ gemeint ist und wie sich Fürsorge bei Menschen und bei verschiedenen Tierarten zeigen kann. Prüfe an konkreten Beispielen, welche Rolle angeborene Reaktionen, Lernen und Erfahrung spielen. Berücksichtige individuelle Unterschiede und die Fürsorge durch andere Bezugspersonen. F02290 behandelt Instinkte allgemein, F00225 die Fürsorge bei Tiereltern. Gemeinsame Wissensbasis mit F02397.

## 4. Fragenvorschlag zu Honigbienen

**Wie leben Honigbienen zusammen?**

**Verwendung** `TIERE-LP03-S07` · Katalogvorschlag ohne Fragen-ID

**Recherchefokus** Aufgaben von Königin, Arbeiterinnen und Drohnen und ihr Zusammenspiel im Bienenvolk.
