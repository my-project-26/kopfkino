#!/usr/bin/env python3
"""Kopfkino: drei Hörproben von Vindemiatrix, sanfter und langsamer gesprochen.

Start im Terminal:  python3 probe.py
Ergebnis: ~/Downloads/kopfkino-probe/probe-1.mp3, probe-2.mp3, probe-3.mp3
"""
import base64, getpass, json, os, subprocess, sys

API = "https://texttospeech.googleapis.com/v1/text:synthesize?key="
ZIEL = os.path.expanduser("~/Downloads/kopfkino-probe")
SATZ = ("Atme tief durch die Nase ein … und langsam durch den Mund aus. "
        "Stell dir das Meer vor. Es ist weich … ruhig … und ganz nah.")
SANFT = ("Sprich wie eine Meditationslehrerin bei einer Einschlafreise: sehr sanft, warm, leise und "
         "fast flüsternd, langsam, mit weichen Wortenden und kleinen Pausen. Keine harte Betonung.")

PROBEN = [
    ("probe-1", "Gleiche Stimme wie bisher, nur langsamer",
     {"input": {"text": SATZ},
      "voice": {"languageCode": "de-DE", "name": "de-DE-Chirp3-HD-Vindemiatrix"},
      "audioConfig": {"audioEncoding": "MP3", "speakingRate": 0.85}}),
    ("probe-2", "Vindemiatrix mit Sprechanweisung: sanft und warm",
     {"input": {"text": SATZ, "prompt": SANFT},
      "voice": {"languageCode": "de-DE", "name": "Vindemiatrix", "modelName": "MODELL"},
      "audioConfig": {"audioEncoding": "MP3"}}),
    ("probe-3", "Vindemiatrix sanft und zusätzlich langsamer",
     {"input": {"text": SATZ, "prompt": SANFT + " Noch etwas langsamer und gedehnter."},
      "voice": {"languageCode": "de-DE", "name": "Vindemiatrix", "modelName": "MODELL"},
      "audioConfig": {"audioEncoding": "MP3", "speakingRate": 0.9}}),
]
MODELLE = ["gemini-2.5-flash-tts", "gemini-2.5-pro-tts", "gemini-2.5-flash-preview-tts"]


def anfrage(schluessel, daten):
    r = subprocess.run(["curl", "-sS", "--max-time", "90", "-X", "POST", "-H", "Content-Type: application/json",
                        "--data-binary", "@-", API + schluessel], input=json.dumps(daten).encode(), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace"))
    antwort = json.loads(r.stdout)
    if "audioContent" not in antwort:
        f = antwort.get("error", {})
        raise RuntimeError(f"{f.get('code')} {f.get('status')}: {f.get('message')}")
    return base64.b64decode(antwort["audioContent"])


def main():
    schluessel = getpass.getpass("API-Schlüssel einfügen (wird nicht angezeigt) und Enter: ").strip()
    if not schluessel:
        sys.exit("Kein Schlüssel eingegeben.")
    os.makedirs(ZIEL, exist_ok=True)
    modell = None
    for name, info, daten in PROBEN:
        versuche = [None] if daten["voice"].get("modelName") != "MODELL" else ([modell] if modell else MODELLE)
        for m in versuche:
            d = json.loads(json.dumps(daten))
            if m:
                d["voice"]["modelName"] = m
            try:
                ton = anfrage(schluessel, d)
                with open(os.path.join(ZIEL, name + ".mp3"), "wb") as f:
                    f.write(ton)
                if m:
                    modell = m
                print(f"{name}: {info}" + (f" ({m})" if m else ""))
                break
            except RuntimeError as e:
                letzter = str(e)
        else:
            print(f"{name}: FEHLER {letzter}")
    print(f"\nDie Proben liegen in {ZIEL}")
    subprocess.run(["open", ZIEL])


if __name__ == "__main__":
    main()
