#!/usr/bin/env python3
"""Kopfkino: 20-Sekunden-Demo mit verschiedenen Google-Stimmen, Atempausen und ruhiger Musik.

Start im Terminal:  python3 demo.py
Ergebnis: ~/Downloads/kopfkino-demo/demo-achernar.wav, demo-sulafat.wav, demo-vindemiatrix.wav
"""
import base64, getpass, json, math, os, struct, subprocess, sys, wave

API = "https://texttospeech.googleapis.com/v1/text:synthesize?key="
MUSIK = "https://raw.githubusercontent.com/my-project-26/kopfkino/main/tools/musik-demo.wav"
ZIEL = os.path.expanduser("~/Downloads/kopfkino-demo")
SR = 22050
STIMMEN = ["Achernar", "Sulafat", "Vindemiatrix"]
SAETZE = [
    ("Mach es dir bequem, im Sitzen oder Liegen, und schließ die Augen.", 2.0),
    ("Atme tief durch die Nase ein … und langsam durch den Mund aus.", 2.0),
    ("Noch einmal. Ein … und lang aus.", 3.5),
    ("Und ein drittes Mal. Mit jedem Ausatmen wirst du ruhiger.", 2.0),
]


def curl(args, eingabe=None):
    r = subprocess.run(["curl", "-sS", "-f", "--max-time", "90"] + args, input=eingabe, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace").strip() or r.stdout.decode(errors="replace"))
    return r.stdout


def sprich(schluessel, stimme, text):
    daten = {"input": {"text": text},
             "voice": {"languageCode": "de-DE", "name": f"de-DE-Chirp3-HD-{stimme}"},
             "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": SR}}
    r = subprocess.run(["curl", "-sS", "--max-time", "90", "-X", "POST", "-H", "Content-Type: application/json",
                        "--data-binary", "@-", API + schluessel], input=json.dumps(daten).encode(), capture_output=True)
    antwort = json.loads(r.stdout or b"{}")
    if "audioContent" not in antwort:
        f = antwort.get("error", {})
        raise RuntimeError(f"{f.get('code')} {f.get('status')}: {f.get('message')}")
    roh = base64.b64decode(antwort["audioContent"])
    if roh[:4] == b"RIFF":  # WAV-Kopf überspringen
        roh = roh[roh.find(b"data") + 8:]
    return [s / 32768 for s in struct.unpack("<%dh" % (len(roh) // 2), roh[: len(roh) // 2 * 2])]


def main():
    print("Lade die Musik …")
    musik_roh = curl(["-L", MUSIK])
    musik_roh = musik_roh[musik_roh.find(b"data") + 8:]
    musik = [s / 32768 for s in struct.unpack("<%dh" % (len(musik_roh) // 2), musik_roh[: len(musik_roh) // 2 * 2])]

    schluessel = getpass.getpass("API-Schlüssel einfügen (wird nicht angezeigt) und Enter: ").strip()
    if not schluessel:
        sys.exit("Kein Schlüssel eingegeben.")
    os.makedirs(ZIEL, exist_ok=True)
    aw = 1 - math.exp(-2 * math.pi * 4500 / SR)  # Höhen sanft abrunden, wie in der App
    for stimme in STIMMEN:
        try:
            mix = list(musik)
            t = 1.5
            for text, pause in SAETZE:
                v = sprich(schluessel, stimme, text)
                o, lp, fe = int(t * SR), 0.0, int(0.04 * SR)
                for j, x in enumerate(v):
                    if o + j >= len(mix):
                        mix.append(0.0)
                    lp += aw * (x - lp)
                    mix[o + j] += (0.55 * lp + 0.45 * x) * 0.95 * min(1, j / fe)
                t += len(v) / SR + pause
            ende = int(min(len(mix), 22 * SR))
            mix = mix[:ende]
            for i in range(int(3 * SR)):  # ausblenden
                mix[ende - 1 - i] *= i / (3 * SR)
            pfad = os.path.join(ZIEL, f"demo-{stimme.lower()}.wav")
            with wave.open(pfad, "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
                w.writeframes(struct.pack("<%dh" % len(mix), *[int(max(-1, min(1, s)) * 32767) for s in mix]))
            print(f"fertig: demo-{stimme.lower()}.wav")
        except RuntimeError as e:
            print(f"{stimme}: FEHLER {e}")
    subprocess.run(["open", ZIEL])


if __name__ == "__main__":
    main()
