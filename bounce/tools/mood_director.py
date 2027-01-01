"""Automatic Story Look, Lighting, Shader & Environment Director.

Inspects a Short's full script + beat context and decides the optimal visual profile
(set mood, lighting look, HDRI sky, wet puddles, wind particles, and camera feel)
when a beat does not explicitly force its own "look".
"""
import re

SNOW_WINTER_RE = re.compile(
    r"\b(snow|snowing|christmas|winter|blizzard|frost|freeze|freezing|cold|christmas eve|fireplace)\b",
    re.I,
)
ROMANCE_RE = re.compile(
    r"\b(crush|love|date|kiss|marry|married|wedding|girlfriend|boyfriend|valentine|heart|blush|mia|rizz|princess|forever|umbrella|flower|flowers|rose|roses|poppy|poppies)\b",
    re.I,
)
SAD_RAIN_RE = re.compile(
    r"\b(rain|umbrella|cry|crying|tears|sad|lonely|broke|goodbye|hospital|grave|funeral|missed|empty|alone|sorry|died|dying)\b",
    re.I,
)
SPOOKY_NIGHT_RE = re.compile(
    r"\b(midnight|ghost|goblin|monster|curse|cursed|shadow|night|dark|haunted|scary|freeze|froze|vanish|moon|11:59|new year|dead|graveyard|star|stars|eclipse|morning|candle)\b",
    re.I,
)
GOLDEN_RICH_RE = re.compile(
    r"\b(sunset|golden|rich|castle|king|crown|champion|win|trophy|million|karma|talent|fly|flying|hero|morning|coin|coins|gold|sun)\b",
    re.I,
)
FIGHT_AURA_RE = re.compile(
    r"\b(fight|punch|uppercut|ko|knockdown|knockout|ring|gloves|glove|sword|duel|blade|aura|mog|mogging|slam|hit|smash|brawl|threat|pit|sparring)\b",
    re.I,
)

# Sets that stay indoors should keep their indoor look unless explicitly overridden
INDOOR_SETS = {"school_hall", "school_hall_night", "cafeteria", "bedroom", "dining_room", "doctor_office", "elevator", "interior"}


def choose_story_profile(full_text, beat_text="", set_name="baseplate"):
    """Return dict(look, wind, puddles, cam_style, hook_faces) tailored to Shxeesh Cinema atmospheric mood."""
    combined = f"{full_text or ''} {beat_text or ''}".strip()
    is_indoor = (set_name in INDOOR_SETS) or str(set_name).endswith("_room")

    # Winter / blizzard beats get snow wind + purple-indigo moonlit or golden hearth contrast
    if SNOW_WINTER_RE.search(beat_text or ""):
        hf = {"shxeesh": "worried_plead", "mia": "teary", "max": "serious", "zoe": "concerned", "leo": "sad_dot"}
        if is_indoor:
            return dict(look="room" if set_name == "bedroom" else "hall_night", wind="dust_motes", puddles=False, cam_style="dramatic", hook_faces=hf)
        return dict(look="moonlit", wind="snow", puddles=True, cam_style="dramatic", hook_faces=hf)

    # Determine dominant emotional/visual atmosphere from story & current beat
    if SPOOKY_NIGHT_RE.search(beat_text or "") or (SPOOKY_NIGHT_RE.search(combined) and not ROMANCE_RE.search(beat_text or "")):
        hf = {"shxeesh": "shocked", "mia": "worried_plead", "max": "scared", "zoe": "scared", "leo": "shocked"}
        if is_indoor:
            return dict(look="hall_night", wind="dust_motes", puddles=False, cam_style="dramatic", hook_faces=hf)
        return dict(look="moonlit", wind="sakura", puddles=True, cam_style="dramatic", hook_faces=hf)

    if SAD_RAIN_RE.search(beat_text or ""):
        hf = {"shxeesh": "concerned", "mia": "worried_plead", "max": "sad_dot", "zoe": "crying_sob", "leo": "pensive"}
        if is_indoor:
            return dict(look="room" if set_name == "bedroom" else "hall_night", wind="dust_motes", puddles=False, cam_style="soft", hook_faces=hf)
        return dict(look="rainy_twilight", wind="rain", puddles=True, cam_style="glide", hook_faces=hf)

    if FIGHT_AURA_RE.search(beat_text or "") or FIGHT_AURA_RE.search(combined):
        hf = {"shxeesh": "mog_aura_smirk", "mia": "confident", "max": "furious_scowl", "zoe": "shocked", "leo": "excited_yell"}
        if is_indoor:
            return dict(look="hall", wind="dust_motes", puddles=False, cam_style="hero", hook_faces=hf, pacing_mode="fight_mog")
        return dict(look="sakura_dusk", wind="sakura", puddles=True, cam_style="hero", hook_faces=hf, pacing_mode="fight_mog")

    if ROMANCE_RE.search(beat_text or "") or ROMANCE_RE.search(combined):
        hf = {"shxeesh": "mog_side_eye", "mia": "flirty", "max": "furious_scowl", "zoe": "shock_blush", "leo": "cocky_side"}
        if is_indoor:
            return dict(look="room" if set_name == "bedroom" else "hall", wind="dust_motes", puddles=False, cam_style="glide", hook_faces=hf, pacing_mode="couple_tension")
        return dict(look="sakura_dusk", wind="sakura", puddles=True, cam_style="glide", hook_faces=hf, pacing_mode="couple_tension")

    if GOLDEN_RICH_RE.search(beat_text or "") or GOLDEN_RICH_RE.search(combined):
        hf = {"shxeesh": "confident", "mia": "flirty", "max": "shocked", "zoe": "amazed", "leo": "excited_yell"}
        if is_indoor:
            return dict(look="hall_night" if SPOOKY_NIGHT_RE.search(combined) else "room" if set_name == "bedroom" else "hall",
                        wind="dust_motes", puddles=False, cam_style="hero", hook_faces=hf)
        return dict(look="sakura_dusk" if ROMANCE_RE.search(combined) else "golden", wind="sakura", puddles=True, cam_style="hero", hook_faces=hf)

    # Default outdoor atmosphere favors signature purple twilight (sakura_dusk) with drifting sakura petals & leaves
    hf = {"shxeesh": "confident", "mia": "shy_uwu", "max": "cocky_side", "zoe": "curious", "leo": "happy_blep"}
    if is_indoor:
        return dict(look="room" if set_name == "bedroom" else "hall", wind="dust_motes", puddles=False, cam_style="standard", hook_faces=hf)
    return dict(look="sakura_dusk", wind="sakura", puddles=True, cam_style="glide", hook_faces=hf)
