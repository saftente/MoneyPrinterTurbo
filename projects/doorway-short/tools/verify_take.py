"""Accept a voice take only if Whisper hears the script word for word.

  python3 projects/doorway-short/tools/verify_take.py <audio-or-video>            whole file
  python3 projects/doorway-short/tools/verify_take.py <audio-or-video> --scenes   also scene by scene

--scenes cuts the file at the shotlist times (after align.py) and checks each scene's line on its own.
Over the whole file Whisper can "hear" a swallowed word from context ("dir" heard right overall,
"ihr" in isolation); scene by scene there is no such help. (exit 1 on any difference)
"""
import difflib, re, sys
from pathlib import Path
from faster_whisper import WhisperModel
ROOT = Path(__file__).resolve().parents[1]
m = WhisperModel(str(ROOT.parents[1] / "models/whisper-medium"), device="cpu", compute_type="int8")
norm = lambda x: re.sub(r"[^a-zäöüß0-9]", "", x.lower())
NUM = {"endlossfilm": "endlosfilm", "soverlässig": "zuverlässig",  # Whisper spellings over the whole file; scene windows hear the words right
       "radwanski": "radvansky", "radvanski": "radvansky", "radwansky": "radvansky", "radwanskis": "radvanskys", "radvanskis": "radvanskys", "radwanskys": "radvanskys"}
script = [NUM.get(norm(w), norm(w)) for w in (ROOT / "script.txt").read_text(encoding="utf-8").replace("*", "").split()]
def compare(path, words, edges_ok=False):
    """Differences between words and what Whisper hears. edges_ok: ignore words heard before the
    first or after the last expected word (they leak in from the neighbouring scene)."""
    segs, _ = m.transcribe(path, language="de", word_timestamps=True, beam_size=5)
    # Whisper writes "100 %" or "5%": spell the sign out so "Prozent" is not lost by norm()
    toks = [t for s in segs for w in s.words for t in w.word.replace("%", " Prozent").split()]
    heard = [NUM.get(norm(t), norm(t)) for t in toks if norm(t)]
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=words, b=heard, autojunk=False).get_opcodes():
        j0, j1_ = "".join(words[i1:i2]), "".join(heard[j1:j2])
        if op == "equal" or j0 == j1_ or NUM.get(j0, j0) == NUM.get(j1_, j1_):
            continue
        if edges_ok and op == "insert" and (i1 == 0 or i1 == len(words)):
            continue
        # last expected word(s) written split plus a neighbour word leaking in ("Endlosfilm" -> "endlos film sondern")
        if edges_ok and op == "replace" and i2 == len(words) and j1_.startswith(j0):
            continue
        if edges_ok and op == "replace" and i1 == 0 and j1_.endswith(j0):
            continue
        out.append((words[i1:i2], heard[j1:j2]))
    return out

bad = compare(sys.argv[1], script)
print("whole file differences:", bad)
if "--scenes" in sys.argv:
    import json, subprocess, tempfile
    shots = json.loads((ROOT / "shotlist.json").read_text(encoding="utf-8"))
    for k, sh in enumerate(shots):
        # Very short scenes (< 1.5 s) are checked together with their neighbours: half a second of audio
        # alone is too little for Whisper ("öffnest TikTok" became "öffne das"). Still no whole-file context.
        group = shots[max(0, k - 1):k + 2] if sh["end"] - sh["start"] < 1.5 else [sh]
        words = [NUM.get(norm(w), norm(w)) for g in group for w in g["line"].split() if norm(w)]
        with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
            # 0.15 s margin each side so cut-off word edges are not counted as errors
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(max(0, group[0]["start"] - 0.15)), "-to", str(group[-1]["end"] + 0.15),
                            "-i", sys.argv[1], "-ac", "1", "-ar", "16000", tmp.name], check=True)
            d = compare(tmp.name, words, edges_ok=True)
        if d:
            print(f"  scene {sh['id']:>2}: {d}")
            bad += d
sys.exit(1 if bad else 0)
