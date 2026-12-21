#!/usr/bin/env python3
"""Kopfkino: nimmt alle Sätze der App mit der Google-Stimme Vindemiatrix auf.

Start im Terminal:  python3 aufnahme.py
Der API-Schlüssel wird abgefragt und nirgends gespeichert.
Ergebnis: Ordner ~/Downloads/kopfkino-audio und die Datei ~/Downloads/kopfkino-audio.zip
"""
import base64, getpass, json, os, shutil, subprocess, sys, time

SAETZE_URL = "https://my-project-26.github.io/kopfkino/audio/saetze.json"
STIMME = "de-DE-Chirp3-HD-Vindemiatrix"
ZIEL = os.path.expanduser("~/Downloads/kopfkino-audio")
API = "https://texttospeech.googleapis.com/v1/text:synthesize?key="


def satz_id(text):
    # FNV-1a, gleiche Rechnung wie in der App (über UTF-16-Zeichen)
    h = 0x811C9DC5
    daten = text.encode("utf-16-le")
    for i in range(0, len(daten), 2):
        h ^= daten[i] | (daten[i + 1] << 8)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return format(h, "08x")


def curl(args, eingabe=None):
    r = subprocess.run(["curl", "-sS", "--max-time", "60"] + args,
                       input=eingabe, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace").strip())
    return r.stdout


def aufnehmen(schluessel, text):
    anfrage = json.dumps({
        "input": {"text": text},
        "voice": {"languageCode": "de-DE", "name": STIMME},
        "audioConfig": {"audioEncoding": "MP3", "sampleRateHertz": 24000},
    }).encode()
    antwort = json.loads(curl(["-X", "POST", "-H", "Content-Type: application/json",
                               "--data-binary", "@-", API + schluessel], anfrage))
    if "audioContent" not in antwort:
        fehler = antwort.get("error", {})
        raise RuntimeError(f"{fehler.get('code')} {fehler.get('status')}: {fehler.get('message')}")
    return base64.b64decode(antwort["audioContent"])


def main():
    print("Lade die Satzliste …")
    saetze = json.loads(curl(["-L", SAETZE_URL]))
    for s in saetze:
        if satz_id(s["text"]) != s["id"]:
            sys.exit("Die Satzliste passt nicht zur Rechnung im Skript. Bitte Claude Bescheid geben.")
    print(f"{len(saetze)} Sätze, {sum(len(s['text']) for s in saetze)} Zeichen.")

    schluessel = getpass.getpass("API-Schlüssel einfügen (wird nicht angezeigt) und Enter: ").strip()
    if not schluessel:
        sys.exit("Kein Schlüssel eingegeben.")

    os.makedirs(ZIEL, exist_ok=True)
    fertig = fehler = 0
    for n, s in enumerate(saetze, 1):
        datei = os.path.join(ZIEL, s["id"] + ".mp3")
        if os.path.exists(datei) and os.path.getsize(datei) > 1000:
            fertig += 1
            continue
        for versuch in range(4):
            try:
                ton = aufnehmen(schluessel, s["text"])
                with open(datei, "wb") as f:
                    f.write(ton)
                fertig += 1
                print(f"[{n}/{len(saetze)}] {s['text'][:60]}")
                break
            except RuntimeError as e:
                meldung = str(e)
                if ("429" in meldung or "RESOURCE_EXHAUSTED" in meldung or "503" in meldung) and versuch < 3:
                    time.sleep(10 * (versuch + 1))
                    continue
                print(f"[{n}/{len(saetze)}] FEHLER: {meldung}")
                if ("403" in meldung or "400" in meldung) and fertig == 0:
                    sys.exit("Abbruch: Schlüssel oder API stimmt nicht. Ist die Text-to-Speech-API aktiviert?")
                fehler += 1
                break
        time.sleep(0.2)

    print(f"\nFertig: {fertig} Aufnahmen, {fehler} Fehler.")
    if fertig:
        shutil.make_archive(ZIEL, "zip", ZIEL)
        print(f"Zip-Datei: {ZIEL}.zip  -> diese Datei im Chat an Claude schicken.")
        subprocess.run(["open", "-R", ZIEL + ".zip"])


if __name__ == "__main__":
    main()
