# Step-by-Step Tutorial: Zero to Your First Video

Follow these steps in order to go from a fresh clone to your first rendered vertical video (`out.mp4`).

---

## 1. Install Required Programs

1. **Python 3.13** (3.10–3.13 supported; **avoid 3.14** because `pocketsphinx` does not build on it yet):
   - Download from <https://www.python.org/downloads/> and tick **"Add python.exe to PATH"**.
2. **Blender 4.2 or newer** (tested on **5.3.1**):
   - Download from <https://www.blender.org/download/> and install with standard options (or place a portable copy in `blender_app/`).
3. **FFmpeg**:
   - Windows: open PowerShell and run `winget install -e --id Gyan.FFmpeg`, then **close and reopen** your terminal.
   - macOS: `brew install ffmpeg`
   - Linux: `sudo apt-get install -y ffmpeg`

---

## 2. Clone & Install Dependencies

```bash
git clone https://github.com/shreesh9/shxeesh_roblox.git
cd shxeesh_roblox

# Create Python 3.13 virtual environment
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1    # macOS/Linux: source .venv/bin/activate

# Install pinned packages
pip install -r requirements.txt
```

---

## 3. Run Automatic Setup Check

```bash
python setup_check.py --fix
```

What this does automatically:
- Creates your private `settings.json` (from `settings.example.json`) and `keys.env` (from `.env.example`) — both ignored by Git.
- Verifies Python, FFmpeg, and Blender.
- Downloads the free 3D street and furniture models from Poly Haven into `assets/aaa_glb/` (one time).
- Downloads the free offline **Kokoro TTS** voice files (`~340 MB` one-time download into `.cache/kokoro/`).

When every line shows `[OK]`, you will see **`ALL READY!`**.

---

## 4. Test With the Built-In Demo Video

```bash
python make_video.py cast
python make_video.py demo
```

This runs the tiny original setup test story (`examples/demo/script.txt` featuring `shxeesh` and `mia`):
1. Generates narration (`kokoro` `am_adam` at `1.30x` speed, `+5.0` semitones) and aligns captions.
2. Runs `check` (`0 problem(s)`).
3. Renders a fast preview (`540x960`) to `bounce/clips/demo/out.mp4`.

Open `bounce/clips/demo/out.mp4` and confirm both video and sound play cleanly!

---

## 5. Make Your Own Story Short

```bash
# 1. Start a new clip
python make_video.py new my_story --text "In this town, every time you lie, your shoes squeak. ..."

# 2. Edit bounce/clips/my_story/plan.json (use examples/demo/plan.json as your template)

# 3. Build narration & word timings (e.g. target <= 55 seconds)
python make_video.py voice my_story --target 55

# 4. Validate staging (fix any reported issues until 0 problems)
python make_video.py check my_story

# 5. Render quick preview and check sheet_01.jpg, sheet_02.jpg...
python make_video.py preview my_story

# 6. Render full 1080x1920 vertical YouTube Short
python make_video.py final my_story
```

Optional extras:
- **Background music:** drop any instrumental MP3/WAV at `bounce/clips/<name>/audio/music.mp3`, then run `python make_video.py post <name>`.
- **Custom SFX:** drop `.mp3`/`.wav` effects in `assets/sfx/custom/` (e.g., `boom.mp3`) and reference `"boom"` in `plan.json`!
- **New characters:** see [CHARACTERS.md](CHARACTERS.md).
