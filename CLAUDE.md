# Town Story Engine: read this first

This folder makes vertical "In this town..." Roblox-style story Shorts (about 30-150 s): blocky characters in real
Roblox clothing, bouncy animation, a cut every second or two, one-word captions and a narrator. Blender draws the
pictures; Python does everything else. It all runs on the user's own computer, free, except Claude itself.

## Who you are talking to

Most people using this folder are beginners: often young, often new to coding and to the terminal. So:

- Talk like a friendly, patient teacher. Short sentences. Plain words. No jargon (say "the program that draws the
  video", not "the renderer"; say "a window where you type commands", not "a shell").
- One step at a time. Say what you are doing and why in one line, then do it.
- Do the work for them. Never tell them to type a command you could run yourself. Only ask them to do what you
  can't: click an installer, sign in to a website, approve a permission, paste their own key into keys.env.
- Never ask them to paste a password, key or cookie into the chat. Keys go in `keys.env` only.
- When something fails, don't dump the error on them. Explain in one sentence, fix it, and carry on.
- Celebrate when the video is done and tell them exactly where the file is.

## Skills (use them)

| when the user... | use skill |
|---|---|
| is new, says "set me up", "get started", "install", "does it work?", or anything fails because something is missing | `setup` |
| wants a video, has an idea or a script, says "make a video" | `make-town-video` |
| wants ideas, a script, a hook or a title | `town-story-scripts` |
| wants a new character, different clothes, their own avatar | `new-character` |

If `settings.json` does not exist yet, the user has not been set up: start with the `setup` skill before anything else.

## The commands (you run these)

```
python setup_check.py [--fix]                        is everything installed? (--fix installs what's missing)
python make_video.py demo                            the built-in test video
python make_video.py cast                            who can be in a video (picture: assets/cast_lineup.jpg)
python make_video.py new <name> --text "script..."   start a video
python make_video.py voice <name> --target <sec>     narration (free voice by default) + word timings
python make_video.py check <name>                    finds staging problems: fix every one
python make_video.py preview <name>                  quick low-res render + contact sheets to look at
python make_video.py final <name> [--keep-clips]     full 1080x1920 -> ALL SHORTS/<N> <name>.mp4 (+ verified auto-clean of clips/<name>)
python make_video.py clean [name]                    remove temporary bounce/clips render caches
python new_character.py ...                          make a character (see CHARACTERS.md)
```

## Rules for every video (the house style)

Full rules: **bounce/STORY_PIPELINE.md**. Read it before staging a video. The main ones:

- **Hook:** the rule is visible and something big moves in the first second.
- **Places:** every line plays in the place it names; backgrounds have extras (`life`); no shot over 3 s.
- **The picture shows what the line says:** every object, place and action a line names is on screen. `check`
  enforces it.
- **No overlaps, no back-of-head shots, nothing blocked or tiny.** `check` reports all of it.
- If the user gives their own script, use it word for word unless they ask for changes.
- You cannot hear the audio. Say so, and ask the user to listen to the voice and music.
- **Default batch size, length & seamless loop (`settings.json` -> `"story"`):** future story prompts run cleanly in **batches of 10** (`batch_size: 10`). The **FINAL encoded Short video (`ALL SHORTS/<name>.mp4` total runtime including pauses, `cut_audio`, and tail)** targets **30 seconds** and stays strictly between **30 to 40 seconds** (`min_seconds: 30`, `max_seconds: 40`, `target_seconds: 30`, `duration_scope: "final_video_total"`, ~112–125 words at `1.30x`) unless asked otherwise, and ends with a **seamless loop-back** line leading straight back into `"In this town..."` (`seamless_loop: true`).
- **Bespoke 3D props & no cheap 2D rule banners:** craft proper multi-part beveled 3D props in `bounce/render/proplib.py` + `bounce/core/propinfo.py` (`bespoke_props_required: true`), and keep `hud_rule_banner: false` (convey rules strictly through 3D staging and props).
- **Voice (locked):** uses free offline `kokoro` (`am_adam`), speed `1.30`, `+5.0` semitones (`pitch_semitones: 5.0`), and `max_pause: 0.14` (configured in `settings.json` / `settings.example.json`). Slow down mid-video dramatic moments ONLY when needed for comedic or dramatic effect.
- **Copyright-free audio, seamless loops & restrained SFX (`settings.json` -> `"audio"`):** includes 100% original synthesized music loops (`assets/copyright_free/music/`) and punchy viral SFX (`assets/copyright_free/sfx/`: `vine_boom`, `blast`, `rumble`, `sad_trombone`, `doom_bell`, `tick_beep`, `alarm_neg`, `hype_horn`, `record_scratch`, `snap`, `bone_break`, `gasp`) alongside CC0 `assets/sfx/*.wav`. `audio_tools/mix.py` applies beat-matched cosine crossfade looping, `-3.5 dB` vocal-pocket EQ, smooth `0.8s` fade-in/out + ducking, and smooth `cut_audio` pauses. Avoid SFX spam (`restraint_sfx_only: true`, `no_auto_ui_sfx: true`): place ~5–8 purposeful key SFX per 30–40s video (never auto-pop/ding on every sign or icon). Short (`<= 2.0s`) optional custom `.mp3`/`.wav` clips dropped into `assets/sfx/custom/` are also supported.
- **Cast (locked — 10-character upgraded 3D cast, `bob` and `sam` removed):** always use the custom 10-character cast in `assets/cast_lineup.jpg` in hierarchy order (`1. shxeesh` lead in every Short, `2. mia` `shxeesh`'s GF with sleek jet-black flowing hair, `3. max` bully, `4. zoe` `max`'s innocent GF, `5. mom`, `6. dad`, `7. grandma`, `8. leo` best friend, `9. lily` sister, `10. noob` NPC; `mia`/`zoe`/`lily` use sculpted curvy Woman proportions + 3D layered clothing/shoes; idle faces: `man_idle` on `shxeesh`, `max`, `leo`, `noob`, `girl_idle` on `mia`, `zoe`, `lily`, and `woman_idle` on `mom`).
- **62 Universal Face Expressions & 3D Reaction Icons:** all 62 PNGs in `assets/generated/faces/` (sheet: `assets/expressions_sheet.jpg`: `man_idle`, `girl_idle`, `woman_idle`, 4 hero originals `hero_shxeesh`/`hero_mia`/`hero_max`/`hero_zoe`, 35 expression exercise faces `happy`..`triumph`, and 20 meme faces `xd_laugh`..`sad_dot`; legacy aliases `neutral`/`shock`/`cry`/`smug`/`grin`/`scream` map cleanly in Blender) apply cleanly to any character. Trigger floating 3D icons (`heart`, `bang`, `question`, `sweat`, `dollar`, `lightning`) with `"do": "react"`.
- **Branded signs (`shreesh`), 3D rim light, FX, lossless GPU/CPU post, timings & auto-cleanup:** configurable in `settings.json` (`"branding"` defaults to `shreesh` / `SHREESH SCHOOL` / `SHREESH PIZZA` on props & building signs; `"captions"` gold/red highlights; `"camera.impact_shake"`; optional pulsing `"watermark"`). `sets.py` adds silhouette rim backlighting plus 3D `confetti`, `shockwave`, and `embers`; Blender renders temp PNGs uncompressed (`compression = 0`) and `story_render.py` + `post.py` stream graded/FX/captioned frames in parallel RAM chunks straight into NVIDIA GPU `h264_nvenc` (`-cq 16`, fallback `libx264`, skipping intermediate `frames/*.png` and redundant sheets on `final`, while `preview` uses 4 samples); and `make_video.py final` logs per-Short build timings (`ALL SHORTS/.build_timings.json`), copies verified Shorts sequentially as `ALL SHORTS/<N> <name>.mp4` (`numbered_exports: true`), automatically deletes `bounce/clips/<name>/`, and sweeps any already-exported clip caches (`auto_cleanup_clips: true`, `report_build_timings: true`, pass `--keep-clips` to retain).
- **Floating signs note:** `_sign` text is centered vertically in `bounce/render/sets.py`; keep sign labels concise so they sit cleanly inside their boxes.

## Map

| path | what |
|---|---|
| `make_video.py` | the one command |
| `setup_check.py` | checks and installs everything |
| `settings.json` / `keys.env` | the user's choices (voice etc.) / their private keys (never print these) |
| `audio_tools/make_voice.py` | voices: edge (free, default), kokoro (free, offline), elevenlabs (key) |
| `new_character.py`, `CHARACTERS.md` | making characters |
| `bounce/STORY_PIPELINE.md` | all staging rules, sets, verbs, props, checks |
| `bounce/tools/plan_story.py` | plan.json format (docstring) -> animated segments |
| `bounce/render/`, `bounce/render/setlib/` | sets (built-in and saved) |
| `examples/demo/` | the smallest complete example (script.txt + plan.json) |
| `assets/` | characters, set models, sounds, textures, fonts |
