# Spotlight-Short: Warum achten andere weniger auf dich, als du denkst? (TikTok / YouTube Shorts, 9:16, Deutsch)

Status: **fertig gerendert** (70,8 s; 1080×1920, 30 fps, −14 LUFS, Endkontrolle bestanden).
MP4 nach dem Render: `work/spotlight_short.mp4` (git-ignoriert). Alle 20 Szenen sind **eigene, figurenbasierte
Animationen** (`tools/animate.py`), kein Stockmaterial. Das T-Shirt-Motiv ist eine generische Cartoon-Figur,
keine reale Person.

## Ablauf

Wie `projects/battery-short`: `gemini_voice.py` → `patch_voice.py <satznummern>` bei Fehlern → Padding → `align.py`
→ `verify_take.py --scenes` → `animate.py` → `group_subs.py` → `make_bgm.py` → `render.sh` → Endabnahme.

**Stimme:** Das Tageskontingent des Gemini-Vollmodells war aufgebraucht, deshalb sprach das Lite-Modell
(`TTS_MODEL=gemini-3.8-flash-lite-tts`, gleiche Stimme Algenib und Sprechanweisung); auch der eine geflickte Satz
(Schlusssatz) stammt aus diesem Modell. Neu vertonen mit dem Vollmodell: `TTS_MODEL` weglassen und die Pipeline
erneut durchlaufen.

**Fehlerbehebungen in `patch_voice.py`:** Die Satzsuche brach beim ersten Fenster über 95 % Übereinstimmung ab.
Ein Fenster, das zusätzlich das letzte Wort des vorigen Satzes enthielt, gewann so gegen das exakte Fenster, und
„passiert“ wurde mit ersetzt. Jetzt gewinnt immer die beste Übereinstimmung. Geschnitten wird außerdem nur noch an
tatsächlich stillen Stellen (Pegelmessung), nicht in der Mitte geschätzter Wortgrenzen.

## Bildgeschichte

Hauptfigur stolpert → subjektive Sicht: dunkle Bühne, Scheinwerfer, starrende Augen („Alle haben's gesehen!“) →
dieselbe Szene hell aus Sicht der anderen, alle mit Gedankenblasen (Handy, Chat, Musik, Sorgen) → Begriff
Spotlight-Effekt → das peinliche Shirt fällt auf die Figur → Raum mit Tisch und vier Beobachtern, die Figur
kommt zur Tür herein → Balken 46 % geschätzt, 23 % tatsächlich → innere Sicht: Figur wächst, Herz klopft →
Skala mit Anker („eigenes Gefühl“), Korrektur endet weit über dem tatsächlichen Wert → Eingewöhnung mit Uhr
(15 min, die Figur entspannt sich) → Balken 51 % sofort / 37 % nach 15 min → die anderen im eigenen Kopf →
einer von vier Beobachtern hat das Shirt bemerkt → erwartetes vs. tatsächliches Urteil → der Scheinwerfer
erlischt → „deine Welt“ → Zoom aus: jede Figur hat ihre eigenen Kreise.
Die beiden dunklen Szenen stehen bewusst für die subjektive Wahrnehmung, im Kontrast zur hellen Realität.

## Faktencheck (Originalstudie gelesen)

Quelle der Zahlen: Gilovich, T., Medvec, V. H. & Savitsky, K. (2000). The Spotlight Effect in Social Judgment:
An Egocentric Bias in Estimates of the Salience of One's Own Actions and Appearance. *Journal of Personality and
Social Psychology, 78*(2), 211–222. doi:10.1037/0022-3514.78.2.211 (Volltext-PDF gelesen).

| Aussage im Video | Originalstudie |
|---|---|
| „Forscher ließen Studierende ein peinliches T-Shirt tragen und kurz einen Raum mit anderen betreten.“ | Studie 1: 15 Cornell-Studierende trugen ein T-Shirt mit Barry Manilow, betraten kurz einen Raum mit Beobachtern (2–6 pro Sitzung), die Fragebögen ausfüllten |
| „Die Träger schätzten: 46 Prozent konnten sagen, wer auf dem Shirt war. Tatsächlich waren es 23 Prozent, nur halb so viele.“ | Geschätzt 46 %, tatsächlich 23 % („exactly twice as high“); gemessen wurde, ob Beobachter sagen konnten, wer abgebildet war. Kontrollpersonen, die eine Videonachstellung sahen, schätzten deutlich niedriger als die Träger |
| „Dein Gehirn nimmt dieses Gefühl als Ausgangspunkt … korrigiert aber nicht genug.“ | Erklärung der Autoren: Menschen verankern sich am eigenen intensiven Erleben und korrigieren dann unzureichend für die Perspektive anderer (anchoring and adjustment). Studie 4: 73 % hatten andere Zahlen erwogen, davon nannten 77 % höhere als ihre Antwort |
| „Wer das Shirt schon 15 Minuten trug, bevor er reinging, schätzte nur noch 37 statt 51 Prozent.“ | Studie 5 (Northwestern, 30 Teilnehmende): sofort 51 %, nach 15 Minuten Eingewöhnung 37 % (t(28) = 2,26, p < .05) |
| „Unbemerkt bleibt also nicht alles.“ | 23 % erkannten das Motiv; Schätzungen korrelierten mit der tatsächlichen Erkennung (r = .50). Auch die Autoren schreiben, peinliche Momente bleiben „often“ unbemerkt, nicht immer |
| „Die stecken in ihrem eigenen Kopf …“ | Autoren: „Each of us is the center of our own universe.“ Die konkreten Beispiele (Gespräch, Handy, Sorgen) sind Illustration |
| „Aber wer etwas bemerkt, urteilt meist milder, als du denkst.“ | Savitsky, Epley & Gilovich (2001), *JPSP 81*(1), 44–56: Nach Missgeschicken erwarteten Betroffene härtere Urteile, als Beobachter tatsächlich fällten (aus Abstract/Zusammenfassungen, Volltext nicht gelesen) |

Zusätzlich im Original, nicht im Video: Studie 2 (T-Shirt, das man gern trägt) 48 % geschätzt vs. 8 % tatsächlich;
Studie 3: Teilnehmende einer Gruppendiskussion überschätzten, wie stark ihre positiven und negativen Beiträge auffielen.

## Veröffentlichung

**TikTok-Caption:** Du stolperst und denkst, alle haben's gesehen? 👀 In einem Experiment schätzten Leute 46 %, tatsächlich waren es 23 %. Das ist der Spotlight-Effekt, und so entsteht er. #psychologie #spotlighteffekt #selbstbewusstsein #wissen #lernenmittiktok

**YouTube-Shorts-Titel (77 Zeichen):** Niemand achtet so sehr auf dich, wie du denkst 👀 #psychologie #shorts
