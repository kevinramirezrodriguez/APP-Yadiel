# Yadiel aprende jugando

App web instalable (PWA) con 9 modos para Yadiel: letras, figuras, números, colores, sílabas, fruta que cae, botes de colores y "¿cómo hace el animal?".
Funciona sin internet una vez instalada.

## 1. Subirla a GitHub y publicarla (gratis, con GitHub Pages)

1. Entra a https://github.com/new y crea un repositorio, por ejemplo `yadiel-app` (público).
2. Sube **todo el contenido de esta carpeta** (incluida `.nojekyll`).
   - Fácil: en el repositorio vacío, "uploading an existing file" y arrastra los archivos y carpetas.
   - Con git:
     ```
     git init
     git add .
     git commit -m "Yadiel aprende jugando"
     git branch -M main
     git remote add origin https://github.com/TU_USUARIO/yadiel-app.git
     git push -u origin main
     ```
3. En el repositorio: **Settings → Pages → Build and deployment → Source: "Deploy from a branch" → Branch: `main` / `(root)` → Save.**
4. En 1-2 minutos la app queda en `https://TU_USUARIO.github.io/yadiel-app/`.

## 2. Instalarla en Android

1. Abre esa dirección en **Chrome** del teléfono o tablet.
2. Toca el botón **📲 Instalar** del menú de la app (o el menú ⋮ de Chrome → *Instalar aplicación*).
3. Queda con su icono en la pantalla de inicio y abre en pantalla completa, sin barra del navegador.

Notas: el micrófono (modo "Repite conmigo") solo funciona desde la dirección `https://`, no desde un archivo local.
Al abrir "Repite conmigo" por primera vez Chrome pide permiso para el micrófono.

## 3. Voces realistas (tipo ElevenLabs)

Sin este paso la app usa la voz en español del teléfono. Con este paso usa audios grabados con una voz realista y emotiva.
El script crea un .mp3 por frase (766 frases, unos 11,300 caracteres) y los sonidos reales de los animales.

**Opción A — ElevenLabs** (la más natural; de paga)
1. Crea una cuenta, copia tu API key (Developers → API Keys) y elige una voz en *Voices → Voice Library* (filtra por español, mujer). Copia su **Voice ID**.
2. En esta carpeta:
   ```
   set ELEVENLABS_API_KEY=tu_clave        (Windows)      export ELEVENLABS_API_KEY=tu_clave   (Mac/Linux)
   python tools/generar_audios.py --provider elevenlabs --voice-id ID_DE_LA_VOZ
   ```
   También genera 12 sonidos reales de animales (Sound Effects de ElevenLabs).
   Calcula antes el costo con `python tools/generar_audios.py --dry-run`.

**Opción B — Edge TTS** (gratis, voces neuronales de Microsoft)
```
pip install edge-tts
python tools/generar_audios.py --provider edge --voice es-MX-DaliaNeural
```

Luego sube la carpeta `audio/` a GitHub (el script llena `audio/manifest.json`) y sube el número `VERSION` en `sw.js` (`v1` → `v2`) para que los teléfonos descarguen los audios.

Consejos:
- Si una sílaba suena mal, edita su campo `say` en `tools/phrases.json`, borra su .mp3 de `audio/` y vuelve a ejecutar el script (solo genera lo que falta).
- Más emotiva en ElevenLabs: baja `--stability` (por ejemplo 0.3) y sube `--style` (por ejemplo 0.6).
- Sonidos de animales propios: copia tu .mp3 a `audio/` y añade en `audio/manifest.json` una línea como `"animal:perro": "audio/perro.mp3"`.

## 4. Actualizar la app

Cambia los archivos en GitHub, sube el número `VERSION` de `sw.js` y espera 1-2 minutos. La app se actualiza sola la próxima vez que se abra con internet.

## Archivos

- `index.html`: toda la app.
- `manifest.webmanifest`, `sw.js`, `icons/`: lo que hace que sea instalable y funcione sin internet.
- `audio/`: voces y sonidos (empieza vacía).
- `tools/`: `generar_audios.py` y `phrases.json` (lista de frases).
