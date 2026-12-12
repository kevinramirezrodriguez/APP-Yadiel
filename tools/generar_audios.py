#!/usr/bin/env python3
"""
Genera las voces realistas (y los sonidos de animales) de "Yadiel aprende jugando".

Lee tools/phrases.json, crea un .mp3 por frase en ../audio/ y escribe ../audio/manifest.json.
La app usa esos .mp3 automáticamente; si falta alguno, usa la voz del teléfono para esa frase.

Es reanudable: si se corta, vuelve a ejecutarlo y solo genera lo que falta.

OPCIÓN A - ElevenLabs (voz más realista y emotiva; de paga, 1 voz = ~11,300 caracteres)
    set ELEVENLABS_API_KEY=tu_clave            (Windows)   |   export ELEVENLABS_API_KEY=tu_clave
    python generar_audios.py --provider elevenlabs --voice-id ID_DE_LA_VOZ
    # Además de la voz, genera los sonidos REALES de animales (sound effects de ElevenLabs).

OPCIÓN B - Edge TTS (gratis, voces neuronales de Microsoft, sin clave)
    pip install edge-tts
    python generar_audios.py --provider edge --voice es-MX-DaliaNeural
    # (no genera sonidos de animales; la app usa los sintetizados o los que tú agregues)

Pruebas sin gastar nada:  python generar_audios.py --dry-run
"""
import argparse, asyncio, hashlib, json, os, sys, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AUDIO = os.path.join(ROOT, "audio")
MANIFEST = os.path.join(AUDIO, "manifest.json")


def fid(key):
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def load_manifest():
    try:
        with open(MANIFEST, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_manifest(m):
    os.makedirs(AUDIO, exist_ok=True)
    tmp = MANIFEST + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, MANIFEST)


def http_post(url, headers, body, retries=4):
    data = json.dumps(body).encode("utf-8")
    for n in range(retries):
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "ignore")[:300]
            if e.code in (429, 500, 502, 503) and n < retries - 1:
                time.sleep(3 * (n + 1)); continue
            raise RuntimeError(f"HTTP {e.code}: {msg}")
        except urllib.error.URLError as e:
            if n < retries - 1:
                time.sleep(3 * (n + 1)); continue
            raise RuntimeError(str(e))


def eleven_tts(text, a):
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{a.voice_id}?output_format=mp3_44100_128"
    body = {"text": text, "model_id": a.model,
            "voice_settings": {"stability": a.stability, "similarity_boost": 0.8, "style": a.style,
                               "use_speaker_boost": True, "speed": a.speed}}
    return http_post(url, {"xi-api-key": a.key, "Content-Type": "application/json", "Accept": "audio/mpeg"}, body)


def eleven_sfx(prompt, a):
    url = "https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128"
    body = {"text": prompt, "duration_seconds": 2.5, "prompt_influence": 0.5}
    return http_post(url, {"xi-api-key": a.key, "Content-Type": "application/json", "Accept": "audio/mpeg"}, body)


def edge_tts_save(text, path, a):
    import edge_tts  # pip install edge-tts
    async def run():
        await edge_tts.Communicate(text, a.voice, rate=a.rate, pitch=a.pitch).save(path)
    asyncio.run(run())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", choices=["elevenlabs", "edge", "test"], default="elevenlabs")
    ap.add_argument("--voice-id", help="ElevenLabs: ID de la voz (ElevenLabs > Voices > Voice Library, filtra por Español)")
    ap.add_argument("--voice", default="es-MX-DaliaNeural", help="Edge: nombre de la voz (es-MX-DaliaNeural, es-US-PalomaNeural...)")
    ap.add_argument("--model", default="eleven_multilingual_v2")
    ap.add_argument("--stability", type=float, default=0.40, help="ElevenLabs: más bajo = más emotiva (0-1)")
    ap.add_argument("--style", type=float, default=0.45, help="ElevenLabs: exageración de estilo (0-1)")
    ap.add_argument("--speed", type=float, default=0.92, help="ElevenLabs: velocidad (0.7-1.2)")
    ap.add_argument("--rate", default="-5%", help="Edge: velocidad")
    ap.add_argument("--pitch", default="+6Hz", help="Edge: tono")
    ap.add_argument("--only", choices=["voz", "sfx"], help="generar solo voces o solo sonidos de animales")
    ap.add_argument("--force", action="store_true", help="regenerar aunque ya exista")
    ap.add_argument("--dry-run", action="store_true", help="solo cuenta frases y caracteres")
    a = ap.parse_args()

    with open(os.path.join(HERE, "phrases.json"), encoding="utf-8") as f:
        items = json.load(f)
    if a.provider == "edge":
        items = [i for i in items if i["kind"] == "voz"]
    if a.only:
        items = [i for i in items if i["kind"] == a.only]

    voz = [i for i in items if i["kind"] == "voz"]
    sfx = [i for i in items if i["kind"] == "sfx"]
    chars = sum(len(i.get("say") or i["key"]) for i in voz)
    print(f"Voces: {len(voz)} frases, {chars:,} caracteres · Sonidos de animales: {len(sfx)}")
    if a.dry_run:
        return

    a.key = os.environ.get("ELEVENLABS_API_KEY", "")
    if a.provider == "elevenlabs":
        if not a.key:
            sys.exit("Falta la variable ELEVENLABS_API_KEY.")
        if not a.voice_id and voz:
            sys.exit("Falta --voice-id (el ID de la voz que elegiste en ElevenLabs).")

    os.makedirs(AUDIO, exist_ok=True)
    manifest = load_manifest()
    done = fail = 0
    for n, it in enumerate(items, 1):
        key = it["key"]
        rel = f"audio/{fid(key)}.mp3"
        path = os.path.join(ROOT, rel)
        if not a.force and os.path.exists(path) and manifest.get(key) == rel:
            continue
        try:
            if a.provider == "test":
                open(path, "wb").write(b"")
            elif a.provider == "edge":
                edge_tts_save(it.get("say") or key, path, a)
            elif it["kind"] == "sfx":
                open(path, "wb").write(eleven_sfx(it["prompt"], a))
            else:
                open(path, "wb").write(eleven_tts(it.get("say") or key, a))
            manifest[key] = rel
            done += 1
            if done % 10 == 0:
                save_manifest(manifest)
            print(f"[{n}/{len(items)}] {key}")
        except Exception as e:
            fail += 1
            print(f"[{n}/{len(items)}] ERROR en '{key}': {e}", file=sys.stderr)
    save_manifest(manifest)
    print(f"\nListo: {done} nuevos, {fail} con error. Manifest: {MANIFEST}")
    if fail:
        print("Vuelve a ejecutar el script para reintentar los que fallaron.")


if __name__ == "__main__":
    main()
