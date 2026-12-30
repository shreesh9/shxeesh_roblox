# SHXEESH Roblox Engine Setup Free — built by Shreesh

Automated vertical **"In this town..."** Roblox-style 3D story Shorts rendered with Blender, offline Kokoro TTS, PocketSphinx word-synced captions, and spring-physics animation.

![shxeesh character cast lineup](assets/cast_lineup.jpg)

---

## Requirements

- **OS:** Windows 10/11 (tested on Windows 11), macOS, or Linux
- **Python:** **3.10 – 3.13** (**Python 3.13 recommended** — `pocketsphinx` does not build cleanly on Python 3.14 yet)
  - Download: <https://www.python.org/downloads/>
- **Blender:** **4.2 or newer** (tested on **Blender 5.3.1**)
  - Download free: <https://www.blender.org/download/>
- **FFmpeg:** required for audio mixing, pitch shifting, and video muxing
  - Windows: `winget install -e --id Gyan.FFmpeg`
  - macOS: `brew install ffmpeg`
  - Linux (Debian/Ubuntu): `sudo apt-get install -y ffmpeg`
- **Disk Space:** ~1.5 GB free (Blender + ~340 MB Kokoro voice model downloaded on setup + rendered clips)
- **Cost:** **100% free** to run locally (no API keys required; offline Kokoro TTS is the default voice).

---

## Quick Start

Run every command from the project root folder:

```bash
# 1. Clone the repository
git clone https://github.com/shreesh9/shxeesh_roblox.git
cd shxeesh_roblox

# 2. Create and activate a Python 3.13 virtual environment
# Windows PowerShell:
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# python3.13 -m venv .venv && source .venv/bin/activate

# 3. Install pinned Python dependencies
pip install -r requirements.txt

# 4. Copy starter config (setup_check.py also creates these automatically)
cp settings.example.json settings.json
cp .env.example keys.env

# 5. Verify Blender, FFmpeg, Python packages, and download free Kokoro voice models (~340 MB)
python setup_check.py --fix

# 6. See the bundled 10-character upgraded 3D cast
python make_video.py cast

# 7. Render the tiny built-in setup-test demo (~8 seconds -> bounce/clips/demo/out.mp4)
python make_video.py demo
```

---

## Step-by-Step Tutorial

New to coding or Blender? Read **[TUTORIAL.md](TUTORIAL.md)** for a beginner-friendly walkthrough from zero to your first rendered video.

### Pipeline Overview

1. **Create a clip:** `python make_video.py new my_story --text "In this town, ..."`
2. **Stage `plan.json`:** Define `cast`, `beats` (`text`, `set`, `look`, `place`, `do`, `signs`, `turkeys`/creatures, `props`, `shots`). See [bounce/STORY_PIPELINE.md](bounce/STORY_PIPELINE.md) and [examples/demo/plan.json](examples/demo/plan.json).
3. **Generate narration + captions sync:** `python make_video.py voice my_story --target 30`
   - Default story pacing: **30–40 seconds** final total runtime (30s target, never over 40s) with seamless loop-back ending back into `"In this town..."` (`settings.json` -> `"story"`).
   - Default voice: **Kokoro (`am_adam`)**, `speed: 1.3`, `pitch_semitones: 5.0`, `max_pause: 0.14` (downloads automatically into `.cache/kokoro/` during setup).
   - Optional cloud voices: set `"provider": "edge"` (free Microsoft Edge TTS) or `"provider": "elevenlabs"` (requires `ELEVENLABS_API_KEY` in `keys.env` / `.env`).
   - **Built-in 100% copyright-free audio pack & seamless mix:** `assets/copyright_free/` includes 5 original mood music loops + 12 punchy viral SFX (regenerable anytime via `python audio_tools/build_copyright_free.py`). `audio_tools/mix.py` handles beat-matched cosine crossfade looping, vocal-pocket EQ, smooth fades/ducking, and restrained purposeful SFX placement. Short (`<= 2.0s`) optional `.mp3`/`.wav` clips also work in `assets/sfx/custom/`.
   - **Built-in visual upgrades:** 10 sculpted 3D characters (`shxeesh`, `mia`, `max`, `zoe`, `mom`, `dad`, `grandma`, `leo`, `lily`, `noob`) with curvy Woman/Girl & stylized R6 rigs + 3D layered outfits/shoes, **62 universal Roblox face expressions** (`assets/generated/faces/`), pop-in 3D reaction icons (`"do": "react"`), image-card floating signs (`"image"` + `"yaw"`), gold/red keyword caption highlights, automatic camera impact shake, customizable school/shop branding, and an optional bottom-middle pulsing watermark in `settings.json`.
4. **Validate staging:** `python make_video.py check my_story` (fix all reported issues until `0 problem(s)`).
5. **Preview & render final:**
   - Quick preview + contact sheets: `python make_video.py preview my_story`
   - Full `1080x1920` MP4: `python make_video.py final my_story` -> sequentially numbered `ALL SHORTS/1 my_story.mp4` (and auto-cleans temporary `bounce/clips/my_story/`)
   - Re-mix audio/captions only: `python make_video.py post my_story`

Character customization (mix-and-match offline or optional Roblox API key) is documented in **[CHARACTERS.md](CHARACTERS.md)**.

---

## Troubleshooting

- **`pocketsphinx` fails to install:** You are likely running Python 3.14+. Use Python **3.13** (`py -3.13 -m venv .venv`).
- **`Blender was not found`:** Install Blender 4.2+ from <https://www.blender.org/download/> or set `"blender": "path/to/blender.exe"` in `settings.json` (or `BLENDER` in `.env` / `keys.env`). Portable Blender in `./blender_app/` is also detected automatically.
- **`FFmpeg` missing right after install:** Close and reopen your terminal so the updated `PATH` loads.
- **Kokoro download fails offline:** Check internet access once for the ~340 MB one-time model download into `.cache/kokoro/`, or temporarily set `"provider": "edge"` in `settings.json`.
- **Rendering slows down your PC:** Lower `"render_jobs": 1` in `settings.json`.

---

## License & Credits

- **Engine & Scripts:** [MIT License](LICENSE) — built on **Town Story Engine** by Town Story Engine contributors, customized and maintained as **shxeesh — built by Shreesh**.
- **Custom Character Designs (`shxeesh`, `mom`, `dad`, `mia`, `leo`, `max`, `sam`, `zoe`, `lily`, `bob`, `grandma`, `noob`):** All Rights Reserved by Shreesh (personal channel cast; ask permission before reusing/rebranding the `shxeesh` cast as your own mascot).
- **Third-Party Assets & Tools:**
  - **Sound effects (`assets/sfx/`):** Kenney (*Impact Sounds*, *RPG Audio*, *Interface Sounds*, CC0 1.0) and BigSoundBank (Joseph Sardin, royalty-free — do not resell raw audio files). See [assets/sfx/LICENSES.md](assets/sfx/LICENSES.md).
  - **Textures (`assets/textures/`):** ambientCG (Grass004, Concrete034, Asphalt010, CC0 1.0). See [assets/textures/LICENSES.md](assets/textures/LICENSES.md).
  - **Fonts (`assets/fonts/`):** Fredoka and Montserrat (SIL Open Font License).
  - **Roblox avatar geometry & bundled props:** Belong to Roblox and respective creators, bundled only so the demo works out of the box under Roblox's terms. Not affiliated with Roblox Corporation.
  - **Voice synthesis:** Kokoro ONNX (`kokoro-onnx`, Kokoro-82M weights downloaded during setup).
