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
python make_video.py final <name> [--keep-clips]     full 1080x1920 -> ALL SHORTS/<N>_<name>/<N>_<name>.mp4 (+ dual thumbnails + auto-clean)
python make_video.py clean [name]                    remove temporary bounce/clips render caches
python new_character.py ...                          make a character (see CHARACTERS.md)
```

## Rules for every video (the house style)

Full rules: **bounce/STORY_PIPELINE.md**. Read it before staging a video. The main ones:

- **True Audio + Visual Seamless Loop, Intro Impact Burst & Per-Shot Dual Thumbnails (`settings.json` -> `"story"` & `"camera"`):**
  - **NO thumbnail inside the video (`first_frame_thumbnail: false`):** the encoded Short MUST loop cleanly (`Frame 1 == Last Frame` visually & musically via `seamless_visual_loop: true` + `seamless_audio_loop: true`). Frame 1 is the real opening frame of the loop — never replace Frame 1 with a static poster.
  - **Quick Opening Impact Animation (`intro_impact_frame: true`, `intro_impact_dur_sec: 0.16`):** ALWAYS start every Short with a crisp, quick `~0.16s` Sakuga anime impact burst right after Frame 1 (`t = 1/fps .. 0.18s`, so the seamless loop closure stays intact while every viewer immediately sees an impact flash at the start), plus impact frames throughout key moments.
  - **Per-Shot Folder Structure (`per_shot_folders: true`, NO `ALL SHORTS/thumbnail/` folder, NO loose `.mp4` files in `ALL SHORTS/`):** every finished Short lives inside its own numbered directory `ALL SHORTS/<N>_<slug>/` containing 3 files:
    1. `<N>_<slug>.mp4` — final 1080x1920 video.
    2. `<N>_<slug>_thumb_custom.png` — bespoke clickable Thumbnail 1 created separately (never copied from video frames, zero text unless requested).
    3. `<N>_<slug>_thumb_impact.png` — impact-frame Thumbnail 2 taken from a real impact frame in the shot (keeping a swear/high-hook viral word if one lands on an impact frame, otherwise rendering the coolest impact frame cleanly with zero text).
  - **One-at-a-time reference workflow & YouTube Metadata on Approval:** generate ONE reference Short at a time, inspect/perfect it with the user, and ONLY start the next reference (`R3`, `R4`, ...) after user approval. Whenever a Short is approved/finalized, ALWAYS output its **Caption** (punchy ~8–10 word hook + 1 emoji, matching `I Rigged New Year's Midnight So He Freezes First 🎆`) and **Description** (1 crisp ~20–22 word summary sentence ending with exact 3 hashtags `#roblox #shorts #<StoryTag>` — `#roblox` and `#shorts` ALWAYS all lowercase!) before moving to the next shot.
- **Places:** every line plays in the place it names; backgrounds have extras (`life`); no shot over 3 s.
- **The picture shows what the line says:** every object, place and action a line names is on screen. `check`
  enforces it.
- **No overlaps, no back-of-head shots, nothing blocked or tiny.** `check` reports all of it.
- If the user gives their own script, use it word for word unless they ask for changes.
- You cannot hear the audio. Say so, and ask the user to listen to the voice and music.
- **Reference-Reel 1:1 Production & Expanding Living World (`settings.json` -> `"story"`):**
  - **No blind one-shot batches (`one_shot_batches: false`, `workflow_mode: "reference_reel_1to1"`):** instead of generating batches of generic one-shots, the user sends downloaded reference reels they like. For each reference reel: study it frame-by-frame, write our own adapted script matching its exact pacing, hook, humor/drama beats, and staging with our cast, build bespoke **1:1 AAA environments, buildings, props, camera work, and lighting** matching that reference reel (reusing existing AAA assets ONLY when they already fit cleanly, otherwise sculpting new high-detail sets/props), and recreate the shot 1:1 at maximum quality.
  - **Continuously Expanding World & Seamless Map (`expanding_world_map: true`, `no_empty_world_voids: true`):** every new venue/environment built for a reel MUST be placed cleanly onto the shared **Shxeesh Living World** (`bounce/render/aaa_world.py` + `tools/world_map.py -> assets/world_map.png` + `README.md`) with logic that fills surrounding blocks, roads, parks, and scenery smoothly so zero blank areas are left untouched and the town expands into one cohesive world.
- **Canonical Cast Hierarchy & Story Relationships (`settings.json` -> `"cast"."relationships"`):**
  - **Order:** `shxeesh` (lead, mogging hero), `mia` (co-lead), `max` (rival), `zoe`, `lily`, `leo`, `grandma`, `dad`, `mom`, `noob` (+ bespoke story NPCs via `tools/upgrade_hair_and_npcs.py`).
  - **Couples:** `Shxeesh` & `Mia` are a couple; `Max` & `Zoe` are a couple; `Lily` & `Leo` are a couple.
  - **Siblings:** `Shxeesh` & `Lily` are brother and sister; `Max` & `Noob` are brothers (`Max` has ONLY `Noob` as brother); `Leo` & `Zoe` are brother and sister.
  - **Family:** `Grandma`, `Dad`, and `Mom` are the grandmother, father, and mother of `Shxeesh` and `Lily`.
- **Default length, Shxeesh Cinema Story Design & seamless loop (`settings.json` -> `"story"`):** every **FINAL encoded Short video (`ALL SHORTS/<N>_<name>/<N>_<name>.mp4` `ffprobe` runtime including pauses, `cut_audio` beats, SFX tails, and post)** targets **30 seconds** and stays strictly within **30 to 40 seconds** (`min_seconds: 30`, `max_seconds: 40`, `target_seconds: 30`, `duration_scope: "final_video_total"` — unless a reference reel asks for different pacing).
  - **Shxeesh Universe Niche, Aura Play & Uncensored Dialogue (`narrative_style: "shxeesh_cinematic"`, `allow_uncensored_slang_no_slurs: true`):** build a recurring **character-driven cinematic universe** (`Shxeesh` = hyper-confident, deadpan **mogging** lead; `Mia` = teasing/loyal GF; `Max` = loudmouth rival; `Zoe`, `Leo`, `Lily`, `Mom`, `Dad`, `Grandma`, `Noob` + **custom AAA story NPCs** via `tools/upgrade_hair_and_npcs.py`). Every Short is a complete standalone story (`30–40s`) opening *in media res* right as the music beat drops, escalating through raw comedy/unhinged turns or wow-factor reveals using **uncensored swear words where natural (strictly ZERO racial slurs/hate speech)**, delivering a cold **aura-play reversal** (`Shxeesh` mogging throughout), and looping seamlessly back into Frame 1 (`seamless_visual_loop: true`).
  - **STRICT LOCKED BOUNDARIES (NEVER alter voice):** keep our **locked voices** (`am_adam` 1.30x `+5.0` st + seductive `4D` female voice + `shxeesh -> sheesh` pronunciation) untouched!
- **High-detail bespoke 3D props required (NO chunky blocks, NO cheap 2D rule HUD banners):** always build rich, detailed multi-part 3D props in `bounce/render/proplib.py` + `bounce/core/propinfo.py` tailored to each story's gimmick (`bespoke_props_required: true`, `detailed_multipart_props_only: true`) — sculpted curves, beveled moldings, collars/hardware, fine trim details, and distinct sub-parts, NEVER chunky/placeholder blocks. **Never use 2D `rule_banner` HUD cards** (`hud_rule_banner: false`): convey the premise purely through detailed 3D staging, custom props, expressions, and animation.
- **Voice, Global "Sheesh" Pronunciation & Multi-Speaker Dialogue (locked):** main narrator always uses `kokoro` (`am_adam`), speed `1.30`, `+5.0` semitones (`pitch_semitones: 5.0`), and `max_pause: 0.14` (configured in `settings.json`). `audio_tools/make_voice.py` automatically replaces **`shxeesh` -> `sheesh` in ANY context** (character name, school/building signs, handles, compound words) before TTS synthesis so every speaker always pronounces it smoothly in one word as `"sheesh"` (`narrate.py` preserves forced alignment timing). Single-narrator scripts run identically as normal. In multi-voice reels (`plan.json` beat `"speaker"` or `[mia: ...]` / `[shxeesh: ...]` / `[harish: ...]`), female dialogue voices use the locked seductive `4D` profile (`mix:af_heart:0.46,af_nicole:0.38,af_aoede:0.16`, `female_speed: 0.90`, `female_pitch_semitones: -1.0`), 1st-person protagonist lines (`shxeesh` / `harish` / `hero`) use `hero_voice` (`mix:am_adam:0.55,am_fenrir:0.45`, `hero_speed: 1.12`, `hero_pitch_semitones: 2.0`), and narration keeps `am_adam` (`1.30x`, `+5 st`). **CRITICAL (`female_first_person_only: true` + `hero_first_person_only`):** character `"speaker"` beats MUST ONLY contain **1st-person dialogue spoken BY that character** — NEVER 3rd-person speech tags (`"she teased"`, `"Shxeesh said"`) or narrator loop-back wrap lines (enforced by `picture_check.py`). Always isolate narrator tags and loop-back endings into their own separate narrator beats. Slow down mid-video dramatic moments ONLY when needed for effect.
- **Audio folder & Copyright-Free Rule (`settings.json` -> `"audio"`):** all songs live in `sound effects and songs/songs/` and all SFX live in `sound effects and songs/sound effect/` (with 100% original synthesized SFX in `copyright_free/` and CC0 foley in `assets/sfx/`).
  - **Songs & Dynamic Music Curve (`copyright_free_songs_only: true`, `default_song: "bg song- aura eyes remastered.mp3"`):** ALWAYS use `sound effects and songs/songs/bg song- aura eyes remastered.mp3` on every Short. At `0.0s -> 1.0s` (`intro_music_hook_sec: 1.0`), music plays loud & immediate into a `1.0s` beat drop right before the opening hook phrase; during narration, `dynamic_music_curve: true` swells music in pauses/aura payoffs (~124%) and ducks dynamically under speech (`music_duck: 0.38`) while looping seamlessly back into `0.0s` (`seamless_audio_loop: true`). Only switch songs if the user explicitly asks.
  - **SFX Restraint & Quality (`restraint_sfx_only: true`, `no_auto_ui_sfx: true`, `use_user_sfx_under_sec: 2.0`):** DO NOT add too many sound effects or place SFX where unnecessary. Never add synthetic UI pops/ticks/dings on floating signs, reaction icons, or minor cuts, and do not stack noisy effects. Only place **~5–8 purposeful, popular viral/Foley SFX** per 30–40s video at key comedic/story payoffs (`vine_boom`, `huss` [`HUSS HUSS HUSS`], `huh`, `record_scratch`, `cha_ching`, `slap`, `glass_crash`, `body_fall`, `electric_zap`, `camera_whoosh`, `snap`, `tick_beep`, `gasp` from `sound effects and songs/sound effect/`), strictly blocking copyrighted game/TV/YouTube rips (`Mario`, `GTA`, `Among Us`, `Spongebob`, `Discord`, `Roblox`, `y2mate`, `yt1s`).
- **Sound effects punch (only where placed):** selected key story sound effects must hit cleanly and clearly alongside the narration — never buried (`audio` settings in `settings.json` + `audio_tools/mix.py`).
- **Core Cast + Expandable Story NPCs & AAA World (`assets/cast_lineup.jpg`, `assets/world_map.png`):** the 10 recurring stars keep their signature roles (`shxeesh`, `mia`, `max`, `zoe`, `mom`, `dad`, `grandma`, `leo`, `lily`, `noob` with distinct high-poly UGC 3D hairs and `67` crisp anime-style faces including `mog_default`, `mog_mewing`, `mog_side_eye`, `mog_cold_stare`, `mog_aura_smirk`). Every story can ALSO create reusable bespoke **AAA story NPCs** (`tools/upgrade_hair_and_npcs.py -> create_npc(...)`) matching full 3D hair/clothing/face detail. Environments live inside one expanding CC0 PBR `.gltf` **Shxeesh Living World** (`bounce/render/aaa_world.py` + `tools/world_map.py -> assets/world_map.png`, zero blocky fallback structures).
- **Floating signs note:** `_sign` text is centered vertically in `bounce/render/sets.py`; keep sign labels concise so they sit cleanly inside their boxes.
- **Final output folder (`ALL SHORTS`), build timings & auto-cleanup:** `make_video.py final <name>` exports finished `1080x1920` Shorts into per-shot folders `ALL SHORTS/<N>_<name>/<N>_<name>.mp4` along with `_thumb_custom.png` & `_thumb_impact.png` (sequentially numbered starting at `1`; remakes overwrite their existing numbered folder, configured via `story.numbered_exports: true` & `story.per_shot_folders: true`), verifies byte size + `ffprobe` video/audio streams, logs timings to `ALL SHORTS/.build_timings.json`, **automatically deletes `bounce/clips/<name>/`**, and sweeps any older already-exported clip folders inside `bounce/clips/` (`auto_cleanup_clips: true`). Report **ONLY the total start-to-finish build time in minutes** (no step-by-step breakdown details!).
- **Lossless GPU/CPU optimizations:** Blender renders `final` at **16 samples + GPU OpenImageDenoise (`CompositorNodeDenoise` with Normal & Diffuse Color Albedo passes)** + uncompressed temp PNGs (`compression = 0`); `bounce/tools/story_render.py` + `bounce/tools/post.py` stream graded, FX-burned, captioned, watermarked RGB24 frames in parallel 48-frame RAM chunks straight into NVIDIA GPU **`h264_nvenc`** (`-preset p7 -tune hq -rc vbr -cq 16 -spatial_aq 1 -temporal_aq 1 -rc-lookahead 24`, fallback `libx264 -crf 17`), skipping intermediate `frames/*.png` writes and redundant contact sheets during `final`. Previews use 4 samples (`540x960`).
- **Watermark & Horizontal Bouncy Subtitles (`settings.json` -> `"watermark"`, `"captions"`):** word captions use bold ALL CAPS (`Montserrat-900`) strictly **horizontal** (`tilt_deg: 0.0`, zero tilt!) with overshoot spring bounce (`overshoot_bounce: true`) and romantic pink / gold / red keyword highlights. The watermark handle **`@shxeesh.roblox`** is small, **outline-free** (`stroke: 0` with soft shadow, `opacity: 0.50`), tucked cleanly horizontal **beneath** the active subtitle word so it bounces in lockstep without overlapping letters, while still appearing and disappearing periodically (`cycle_sec: 3.8`, `show_sec: 2.4`, `fade_sec: 0.25`) so it cannot be statically cropped/traced.
- **Facial expressions (`settings.json` -> `"faces"`):** all `70` PNGs in `assets/generated/faces/` (sheet: `assets/expressions_sheet.jpg`) work universally AND in per-character eye colors (`<char>_<expr>.png`): `man_idle`, `girl_idle`, `woman_idle`, `noob_idle`, 5 mogging faces, 4 hero originals (`hero_shxeesh`, `hero_mia`, `hero_max`, `hero_zoe`), 35 expressions (`happy`, `sad`, `angry`, `confused`, `pleased`, `pain`, `scared`, `serious`, `silly`, `flirty`, `nervous`, `tired`, `shocked`, `irritated`, `wtf`, `rage`, `disgusted`, `confident`, `drunk`, `concerned`, `curious`, `pouty`, `sick`, `laughing`, `embarrassed`, `incredulous`, `bored`, `snooty`, `cold`, `calm`, `crying`, `devious`, `pensive`, `excited`, `triumph`), and 22 anime/meme expressions (`xd_laugh`, `squint_awkward`, `smug_blep`, `shock_blush`, `stare_blush`, `puppy_beg`, `chaotic_blep`, `dizzy`, `shy_uwu`, `unimpressed`, `cat_frown`, `cocky_side`, `angry_pout`, `furious_scowl`, `worried_plead`, `crying_sob`, `happy_blep`, `excited_yell`, `confused_sweat`, `sad_dot`, `freaky`, `fang_grin`). Legacy move names (`neutral`/`idle`, `shock`, `cry`, `smug`, `grin`, `scream`, etc.) alias automatically in Blender. Use these expressions actively in every Short.
- **Channel-branded building & prop signs (`settings.json` -> `"branding"`, visual-only on signs):** never put random placeholder names (and no longer put `SHXEESH`) on background buildings, schools, shops, banners, or prop signs — always use **`shreesh`** (`SHREESH SCHOOL`, `SHREESH PIZZA`, etc.) or our set cast names (`Mia`, `Max`, `Zoe`, `Leo`, `Lily`, `Grandma`, etc.). *(Character name stays `shxeesh` and watermark handle is `@shxeesh.roblox`.)* **Spoken script rule (`visual_only_never_spoken_places: true`):** NEVER say `"shxeesh school"`, `"shreesh school"`, `"shxeesh pizza"`, `"shreesh pizza"`, etc. out loud in the spoken script/narration — just say **"school"**, **"the pizza place"**, **"the cafe"**, **"the shop"** naturally while the 3D background signs show the branding visually.
- **Mood Director, Cinema Visual Tier, Lighting/DOF & Atmospheric Worlds (`settings.json` -> `"director"`, `"camera"`):** `bounce/tools/mood_director.py` inspects every Short's script + beat mood and chooses atmospheric environments (`sakura_dusk`, `moonlit`, `golden`, `rainy_twilight`, `hall`, `hall_night`, `room`) with CC0 Poly Haven HDRI skies, wet puddle floor reflections, distant hazy **mountain silhouettes** (`distant_mountains`), warm overhead **fairy/lantern strings**, weathered PBR ground-base brick (`_brick_mat`), deep **creamy shallow-DOF bokeh** (`bokeh_max_size: 110.0`, `7–17 px` medium/close blur), horizon Moon/Sun disc, soft volumetric `sunbeams` on dusk/golden/sakura_dusk, controlled indoor fill (zero blown-out ceiling glare) with glowing warm lamps + `dust_motes`, lush **background sakura trees**, and 3D particles (`sakura`, `autumn`, `leaves`, `fireflies`, `rain`, `snow`, `dust_motes`). `bounce/tools/grade.py` defaults to **`"cinema"`** (cool blue-violet shadow split-tone + warm amber highlight lift + subtle highlight halation). `shots.py`, `act.py`, & `plan_story.py` combine smooth camera slides (`slide_l`, `slide_r`, `glide`, `crane`), OTS (`ots`), low-hero angles, subtle Dutch tilt, expressive narrative poses (`slump`, `clutch_chest`, `lean_whisper`, `offer_both`, `plead`), and 3D/post FX (`confetti`, `shockwave`, `embers`, `flash`, `vignette`, `speed_lines`, `glitch`) + impact shakes. Also generate a **standalone zero-text clickable thumbnail** (`ALL SHORTS/thumbnail/<N> <name>.png`) for every Short built specifically for max click appeal (`seductive/expressive/dramatic close-up + optional 2D manga doodles, never copied from video frames`).
- **Global watermark timing:** `story_render.py` passes `--no-watermark` to segment renders and applies the small pulsing bottom-middle watermark once across the full joined video timeline.

## Long-form video settings (once in a while — V2 Minimal Editorial Style)

When the user occasionally asks for a **long-form YouTube tutorial (`3–4 min`)**, follow the locked V2 editorial style in `D:\Bytedance\YT\shxeesh-longform\LONGFORM_STYLE_GUIDE.md` (so `reference.mp4` is no longer needed):
- **Visual aesthetic:** Minimal pure-white studio (`#FAFAFA`/`#FFFFFF` radial paper backdrop, `#0B0F17` ink, `#0066FF` Cobalt accents, `Montserrat 800/900` + `Georgia` italic serif mixed-weight headlines, light-mode rounded shadow cards, clean `9:16` tilted/flat vertical video cards, blurred horizontal 5-panel storyboard mosaic, zero dark HTML/website chrome, zero bottom burned captions, minimal channel branding).
- **3D Avatar Host:** Render transparent RGBA EEVEE sequences of `shxeesh` (`talk`, `point`, `react`, `wave`, `600x780`) via Blender and composite directly onto white beside/below cards without collisions.
- **Voice & Audio:** Same locked Shorts voice (`kokoro am_adam`, `+5.0` st, `1.30x`), crossfade-looped `bg song- aura eyes remastered.mp3` tucked gently under narration, subtle crisp transition SFX (`whoosh` / `snap` / `pop`), plus full embedded `1080x1920` Short showcase segment.
- **Script & Budget:** Keep to `3–4 min` (~480–580 words), creator-first (skip `.venv`/pip/JSON internals; show 1-prompt Antigravity setup, idea/script approval UI, preview contact sheets, full Short demo, and workflow recap); keep helper packages/assets lightweight (`< 100 MB`).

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
