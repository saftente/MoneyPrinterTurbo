# Akku-Short: Warum hält der Akku gefühlt länger, wenn er fast leer ist? (TikTok / YouTube Shorts, 9:16, Deutsch)

Status: **fertig gerendert** (71,8 s; 1080×1920, 30 fps, −14 LUFS, Endkontrolle bestanden).
MP4 nach dem Render: `work/akku_short.mp4` (git-ignoriert). Alle 19 Szenen sind **eigene Animationen**
(`tools/animate.py`, Grundbausteine aus `projects/mic-short`), kein Stockmaterial. Diagramme sind schematisch.

## Ablauf

Wie `projects/mic-short`: `gemini_voice.py` → bei Fehlern `patch_voice.py <satznummern>` → Padding → `align.py`
→ `verify_take.py --scenes` → `animate.py` → `group_subs.py` → `make_bgm.py` → `render.sh` → Endabnahme mit
`verify_take.py work/akku_short.mp4 --scenes`.

Vertonung dieses Videos: eine Aufnahme (70,7 s, 2,7 Wörter/s), danach drei Sätze gezielt neu gesprochen.
„umgekehrt“ wurde zu „ungekehrt“ verschliffen und nach einer weiteren fehlerhaften Lesung umformuliert
(„Manchmal passiert sogar das Gegenteil“). Aus „unterscheidet sich je nach Hersteller“ wurde
„hängt vom Hersteller ab“, weil „unterscheidet“ als „und erscheidet“ gelesen wurde. Eingesetzte Sätze liegen
auf dem Lautheitsniveau ihrer Nachbarn, die Schnittstellen sind ohne Klicks.
`patch_voice.py` setzt jetzt gelungene Sätze auch dann ein, wenn ein anderer im selben Lauf scheitert.
`verify_take.py` schreibt „%“ als „Prozent“ aus und behandelt Homophone wie „fasst“/„fast“ als gleich.

## Animationen

Zwei Akkus (schnell 100→90 % / langsam 5→4 %) ab dem ersten Bild · Akku mit unbekanntem Inhalt · Akku-Chip,
der „schätzt“ · Stromfluss mit gezählten mAh und Voltmeter · schematische Spannungskurve mit markiertem flachem
Bereich · Kurve sackt bei Kälte und Last ab · Schätzung mit Unsicherheitsband, die nachkorrigiert wird ·
angezeigter Akkustand (ungleichmäßig) gegen tatsächliche Energie (gleichmäßig) · neuer und alter Akku, beide
„100 %“, der alte mit kleinerem Speicher · „1 % = 1 %“ · Nutzung schrumpft bei sinkendem Akku · Studie mit
Akku-Angst ab 20 % und durchgestrichenen Videos · Energiesparmodus: Helligkeit sinkt, Hintergrund-Aktualisierung
aus, 5G → 4G, Verbrauchsbalken fällt (jeweils beim gesprochenen Wort) · „Zeit pro Prozent“ wird länger
(schematisch) · Handy im Schnee schaltet sich bei 8 % ab · drei Handys mit unterschiedlichen Anzeigekurven.

## Faktencheck

| Aussage im Video | Einordnung | Quelle |
|---|---|---|
| „Dein Handy kann die Restenergie nicht direkt messen. Ein kleiner Chip schätzt sie: Er zählt, wie viel Strom fließt, und misst die Spannung.“ | Ladestand von Smartphones wird per Coulomb-Zählung geschätzt; Fuel-Gauge-Chips kombinieren das mit Spannungsmessung | Battery University BU-903 (How to Measure State-of-charge), BU-602 (How does a Battery Fuel Gauge Work) |
| „Die Spannung eines Lithium-Ionen-Akkus ändert sich über weite Strecken nur wenig, und schon Kälte oder hohe Last lassen sie einsacken.“ | Zusammenhang Ladestand–Ruhespannung ist nichtlinear; spannungsbasierte Schätzung wird durch Last und Temperatur verfälscht | BU-903; Apple „iPhone battery and performance“ (Impedanz steigt bei Kälte und niedrigem Ladestand) |
| „Die Schätzung ist also unsicher, und der Chip muss immer wieder nachkorrigieren.“ | Coulomb-Zähler driften, Fehler sind unvermeidbar, Kalibrierung/Korrektur nötig | BU-603 (How to Calibrate a „Smart“ Battery); DigiKey „Count those coulombs“ |
| „Deshalb sinkt die Anzeige mal schneller, mal langsamer.“ | Folge der Schätzung und ihrer Korrekturen (Erklärung); die genaue Glättung ist herstellerspezifisch und nicht veröffentlicht | wie oben |
| „Und ein alter Akku fasst weniger: Hundert Prozent sind dann einfach weniger Energie.“ | Prozentanzeige bezieht sich auf die aktuelle volle Kapazität (Full Charge Capacity), die mit dem Alter sinkt | BU-603; Apple „iPhone battery and performance“ |
| „Die letzten Prozente halten also nicht grundsätzlich länger.“ | Kein Beleg, dass die letzten Prozente allgemein mehr Energie enthalten; Verhalten je nach Gerät | – |
| „In einer Studie mit über 2.000 Nutzern spürten die meisten ab etwa 20 Prozent Akku-Angst und verzichteten eher auf Videos.“ | Umfrage mit über 2.000 Nutzern; 91,88 % kennen Akku-Angst, meist ab etwa 20 %, danach verzichten viele eher auf Videos | Tang et al. (2020), arXiv:2004.07662; IEEE-Fassung „Investigating Low-Battery Anxiety of Mobile Users“ |
| „Und der Energiesparmodus dimmt das Display, stoppt Hintergrund-Aktualisierungen und schaltet oft 5G ab.“ | Apple: Helligkeit reduziert, Hintergrundaktualisierung aus, 5G auf den meisten Geräten aus (Ausnahmen iPhone 12/13 bei Streaming); Pixel: weniger Hintergrundaktivität, 5G → 4G, dunkles Design | Apple Support 101604; Google Pixel-Hilfe/Blog „Battery Saver“ |
| „Weniger Verbrauch heißt: Jedes Prozent hält länger.“ | Folgt aus geringerer Leistungsaufnahme; der Balken im Bild ist schematisch | – |
| „Bei Kälte oder altem Akku kann sich ein Handy bei niedrigem Akkustand plötzlich ausschalten.“ | Apple: Risiko unerwarteter Abschaltungen steigt bei niedrigem Ladestand, chemisch gealtertem Akku und Kälte | Apple „iPhone battery and performance“ |
| „Wie genau die Anzeige rechnet, hängt vom Hersteller ab.“ | Fuel-Gauge-Algorithmen und Anzeige-Glättung sind herstellerspezifisch | – |

Zeitwahrnehmung: Eine Studie, die belegt, dass sich die empfundene Zeit bei niedrigem Akku ändert, habe ich nicht
gefunden; das Video behauptet es deshalb nicht. Belegt ist nur die Verhaltensänderung (Akku-Angst, weniger Videos).

## Veröffentlichung

**TikTok-Caption:** Von 100 auf 90 % in Minuten, aber die letzten 5 % halten ewig? 🔋 So berechnet dein Handy den Akkustand wirklich, und warum die Anzeige trickst. #akku #handy #technik #smartphone #wissen

**YouTube-Shorts-Titel (73 Zeichen):** Warum der letzte Akku-Prozent ewig hält 🔋 #akku #technik #shorts
