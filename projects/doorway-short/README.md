# Doorway-Short: Warum vergessen wir an der Tür, was wir wollten? (TikTok / YouTube Shorts, 9:16, Deutsch)

Status: **fertig gerendert** (73,1 s; 1080×1920, 30 fps, −14 LUFS, Endkontrolle bestanden).
MP4 nach dem Render: `work/doorway_short.mp4` (git-ignoriert). Alle 21 Szenen sind **eigene, figurenbasierte
Animationen** (`tools/animate.py`), kein Stockmaterial. Die Hauptfigur ist eine generische Cartoon-Figur; der
Psychologe Radvansky wird nicht dargestellt, nur genannt.

Länge: Gewünscht waren 40–60 s, „wenn nötig länger“. Das Skript erklärt Ereignisgrenzen, Situationsmodell,
das Originalexperiment, die vorgestellte Tür, die gescheiterte Replikation und was (nicht) hilft. Ohne einen
dieser Punkte wäre die Erklärung unvollständig oder einseitig, deshalb 73 s.

## Ablauf

Wie `projects/spotlight-short`: `gemini_voice.py` → `patch_voice.py <satznummern>` bei Fehlern → Padding →
`align.py` → `verify_take.py --scenes` → `animate.py` → `group_subs.py` → `make_bgm.py` → `render.sh` → Endabnahme.

```bash
python3 projects/doorway-short/tools/gemini_voice.py --voice Algenib
python3 projects/doorway-short/tools/patch_voice.py projects/doorway-short/work/voice/Algenib.wav 2 3
ffmpeg -y -i projects/doorway-short/work/voice/Algenib.wav -af "adelay=150:all=1,apad=pad_dur=1.4" projects/doorway-short/work/voice/Algenib_padded.wav
python3 projects/doorway-short/tools/align.py projects/doorway-short/work/voice/Algenib_padded.wav
python3 projects/doorway-short/tools/verify_take.py projects/doorway-short/work/voice/Algenib_padded.wav --scenes
python3 projects/doorway-short/tools/animate.py
python3 projects/doorway-short/tools/group_subs.py
python3 projects/doorway-short/tools/make_bgm.py projects/doorway-short/work/bgm.wav && ffmpeg -y -i projects/doorway-short/work/bgm.wav -b:a 192k projects/doorway-short/assets/bgm_groove.mp3
./projects/doorway-short/render.sh
python3 projects/doorway-short/tools/verify_take.py projects/doorway-short/work/doorway_short.mp4 --scenes
```

## Vertonung

Eine Aufnahme mit dem Gemini-Vollmodell (Stimme Algenib), danach einzelne Sätze neu gesprochen:
- Satz 10 („hat das getestet“ war als „hat es getestet“ gelesen) und Satz 13 („zusätzliche“ statt „zusätzlicher“).
- Satz 3 „Forscher nennen das den Doorway-Effekt“ wurde zweimal verschliffen („vorstandenen“). Er heißt jetzt
  „Das nennt sich Doorway-Effekt.“ Die erste Neulesung begann ohne Anlaut („Es nennt sich“), deshalb wurden
  die Sätze 2 und 3 gemeinsam neu gesprochen, damit „Das“ nicht am Anfang der Aufnahme steht.
- Ende: 1,4 s Stille statt 0,8 s. Sonst lag „Wasser holen!“ in der 1,5-s-Schlussblende und wurde leiser.

**Fehlerbehebungen in den Werkzeugen**
- `patch_voice.py` vergleicht Sätze jetzt auf Zeichenebene. Whisper schreibt „Doorway Effekt“ als zwei Wörter,
  das Skript „Doorway-Effekt“ als eines; der Wortlistenvergleich hatte die korrekte Neulesung deshalb abgelehnt.
- `verify_take.py`: „Radwanski“ = Radvansky (Aussprache) sowie die Schreibvarianten „Endlossfilm“ und
  „so verlässig“ (nur in der Gesamtdatei; in jedem Szenenfenster hört Whisper „Endlosfilm“ und „zuverlässig“).
- `check_tail.py --words`: Das Video endet mit „Ach ja: … Wasser holen!“ innerhalb der letzten 3 s. Ein Pegelsprung
  genau am Beginn eines gesprochenen Wortes (laut geprüften Wortzeiten) gilt jetzt als Sprache, nicht als Störgeräusch.
- Untertitel in Schriftgröße 82 statt 88: „Gedächtnisbelastung“ war breiter als die erlaubte Zeile und brach als
  „Gedächtnisbelastun / g“ um.

**Endabnahme:** Das Transkript des fertigen MP4 stimmt über die ganze Datei mit dem Skript überein. Szene für Szene
meldet das Prüffenster einmal „reicht“ statt „reichte“ (Szene 15); drei andere Ausschnitte aus Sprachspur und MP4
hören alle „reichte“ (Wahrscheinlichkeit 0,93–0,97), also ein Fehlalarm. Alle 20 Schnitte bildgenau, −14,1 LUFS,
letzte 3 s ohne Störgeräusch (Ende −74,8 dBFS).

## Bildgeschichte

Eine durchgehende Wohnung (Wohnzimmer | Tür | Küche) mit mitfahrender Kamera: Die Figur sitzt auf dem Sofa,
Gedankenblase mit einem Glas Wasser, das leere Glas steht auf dem Beistelltisch → sie steht auf, geht durch die Tür,
die Gedankenblase platzt beim Wort „vergessen“, Fragezeichen in der Küche → Kamera fährt auf die leuchtende Tür
(„Schuld: die Tür?“) → Begriff Doorway-Effekt → Gehirn mit Filmstreifen „Endlosfilm?“, durchgestrichen → der
Streifen zerfällt in Folgen (Sofa, Tür, Küche) → leuchtende Ereignisgrenze zwischen zwei Folgen → dieselbe Grenze
im Türrahmen, die Küche wird beim Betreten heller → im Kopf: Modell „Wohnzimmer“ rückt nach hinten, Modell
„Küche“ baut sich auf → die Absicht fällt nicht in den Papierkorb → sie steckt in der alten Folge, im Nebel, der
Weg dorthin ist lang → Klemmbrett „Test“ → zwei Versuchsräume: Kiste von Tisch A nach B, gleiche Strecke, einmal
mit Tür → schematische Fehlerbalken und zwei gleich lange Wege → vorgestellte (gestrichelte) Tür in der
Gedankenblase → „Aber:“ vier Experimente der Replikation, drei „kein klarer Effekt“, Exp. 2 mit Gedächtnislast
„mehr Verwechslungen“ → „LÖSCHEN“-Knopf durchgestrichen, die Figur stolpert über die Schwelle, die Gedankenblase
wackelt nur → Rückweg ins Wohnzimmer, Fragezeichen bleibt → das leere Glas leuchtet → „Ach ja!“, Gedankenblase
wie am Anfang, die Figur nimmt das Glas und geht wieder Richtung Küche (Loop zum Start).

## Faktencheck

| Aussage im Video | Einordnung | Quelle |
|---|---|---|
| „Dein Gehirn speichert Erlebtes nicht als Endlosfilm, sondern in Abschnitten … Wo eine Szene endet, liegt eine Ereignisgrenze.“ | Theorie der Ereignissegmentierung bzw. des Ereignismodells: Erleben wird in Ereignisse gegliedert, an Grenzen wird das Modell aktualisiert | Radvansky & Copeland (2006); Radvansky, Krawietz & Tamplin (2011), Einleitung/Diskussion |
| „Und eine Tür ist so eine Grenze … Dein Gehirn baut ein neues Situationsmodell auf …“ | Erklärung der Autoren (Event Horizon Model / Ortsaktualisierung): Ein Raumwechsel ist eine Ereignisgrenze, ein neues Ereignismodell wird gebildet | Radvansky & Copeland (2006); Radvansky et al. (2011) |
| „Die Absicht von eben ist dabei nicht gelöscht. Sie steckt im alten Abschnitt und ist deshalb schwerer abrufbar.“ | Erklärung der Autoren: Informationen aus dem vorherigen Ereignis sind weniger zugänglich, nicht gelöscht. Getestet wurde Erinnerung an Gegenstände; die Übertragung auf Absichten ist Interpretation | Radvansky et al. (2011) |
| „Versuchspersonen trugen Gegenstände von Tisch zu Tisch, mal im selben Raum, mal durch eine Tür. Nach der Tür machten sie mehr Fehler, obwohl der Weg gleich lang war.“ | Experiment in echten Räumen: Gegenstände in einer Kiste von Tisch zu Tisch getragen, gleiche Strecke mit oder ohne Tür; nach dem Raumwechsel mehr Gedächtnisfehler. Im Video ohne Zahlen, Balken schematisch | Radvansky, Krawietz & Tamplin (2011), *QJEP 64*(8), 1632–1645 |
| „In einer anderen Studie reichte sogar eine nur vorgestellte Tür.“ | Teilnehmende stellten sich den Weg durch Räume nur vor; auch dann mehr Vergessen | Lawrence & Peterson (2016, online 2014), *Memory 24*(1), 12–20 |
| „Eine neuere Studie fand den Effekt in vier Experimenten nicht zuverlässig, nur unter zusätzlicher Gedächtnisbelastung.“ | Vier Experimente (VR, VR mit Arbeitsgedächtnis-Last, Video, echte Bewegung): insgesamt kein signifikanter Türeffekt; nur in Exp. 2 (VR mit Last) mehr Fehlalarme bei ähnlichen falschen Gegenständen. Autoren bezweifeln die Robustheit des Effekts (Volltext gelesen) | McFadyen, Nolan, Pinocy, Buteri & Baumann (2021), *BMC Psychology 9*, 41 |
| „Und zurückgehen? In Radvanskys Experiment brachte das nichts.“ | In einem weiteren Experiment kehrten Teilnehmende in den Ausgangsraum zurück; die Erinnerung wurde dadurch nicht besser | Radvansky et al. (2011); Zusammenfassungen u. a. BPS Research Digest |
| „Helfen kann aber ein Hinweis von vorhin, zum Beispiel das leere Glas.“ | Allgemeines Prinzip der Gedächtnisforschung (Abrufhinweise, Encoding Specificity), **nicht** aus Radvanskys Studien; im Video bewusst vorsichtig formuliert („kann“) | Tulving & Thomson (1973), Encoding-Specificity-Prinzip |

Die Fehlerbalken zeigen nur die Richtung (mehr Fehler nach der Tür), keine Messwerte. Die Aufschrift „7 3 9“ steht
symbolisch für die zusätzliche Merkaufgabe, sie ist nicht das Material der Studie.

## Veröffentlichung

**TikTok-Caption:** Küche betreten und plötzlich vergessen, was du wolltest? 🚪🧠 Schuld könnte die Tür sein. Was die Forschung dazu sagt, und warum der Effekt umstritten ist. #psychologie #gedächtnis #doorwayeffekt #wissen #lernenmittiktok

**YouTube-Shorts-Titel (68 Zeichen):** Warum du an der Tür vergisst, was du wolltest 🚪 #psychologie #shorts
