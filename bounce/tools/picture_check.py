"""Picture check: does each beat STAGE what its line names? (user rule 2026-11-19)

The vocabulary is bounce/core/picture_words.json. For every word of a beat's text that is in it, the beat must carry
one of the listed kinds of evidence (a set, a named prop, a held item, a verb, a face, a creature, a bus, a crowd).
Waivers: "not_shown": {"word": "why"} in the beat; every waiver is printed so the user sees it.

    problems, waivers, warnings = check_plan(plan_dict)
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
VOCAB = json.load(open(os.path.join(HERE, "..", "core", "picture_words.json"), encoding="utf8"))["entries"]
import sys  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "core"))
import propinfo  # noqa: E402
RENDERABLE_HELD = set(propinfo.HAND)            # hand items the renderer builds (proplib + phone/camera)


def _evidence(b):
    ev = set()
    ev.add("set:" + b.get("set", ""))
    if b.get("set") in ("castle_plaza", "school_front"):
        ev.update({"prop:maze_door", "set:maze_gate"})
    for fc in (b.get("faces") or {}).values():
        if fc:
            ev.add("face:" + fc)
    for p in b.get("props", []):
        for nm in {p.get("name"), p.get("prop")} - {None}:
            ev.add("prop:" + nm.lower())
            if p.get("prop") or p.get("kind") == "model" or p.get("model"):
                ev.add("model:" + nm.lower())
        if p.get("prop") in ("homework", "homework_desk"):
            ev.add("prop:homework")
    for d in b.get("do", []):
        v = d.get("do")
        ev.add("verb:" + str(v))
        if v == "hold":
            item = d.get("item", "phone")
            ev.add("held:" + item)
            if item == "phone_dead":
                ev.add("held:phone")
            ev.add("held:*")
        if v == "selfie":
            ev.add("held:phone")
            if d.get("sink", 0.3):
                ev.add("verb:sink")
        if v == "photo":
            ev.add("held:" + d.get("item", "camera"))
        if d.get("face"):
            ev.add("face:" + d["face"])
        if v == "sit" and str(d.get("on", "")).startswith("swing"):
            ev.update({"verb:swing", "prop:swing"})
        if v == "sleep":
            ev.update({"verb:lie", "face:sleep"})
        if v in ("eat", "give") and d.get("item"):
            ev.add("held:" + d["item"])
            ev.add("held:*")
        if v == "ride":
            ev.add("prop:bike")
        if v == "bug":                                   # cooties stages: 0-1 spots, 2 antennae, 3 wings
            st = float(d.get("to", 1))
            ev.update({"bug:spots"} | ({"bug:antennae"} if st >= 2 else set()) | ({"bug:wings"} if st >= 3 else set()))
        if v == "draw":
            ev.update({"held:" + d.get("item", "marker"), "held:*"})
        if v == "scoop":
            ev.update({"verb:carry", "held:*"})
    for _n, st in (b.get("bugs") or {}).items():
        st = float(st)
        if st > 0:
            ev.update({"bug:spots"} | ({"bug:antennae"} if st >= 2 else set()) | ({"bug:wings"} if st >= 3 else set()))
    if b.get("flying"):
        ev.add("verb:fly")
    if b.get("signs"):
        ev.add("sign")
    for tk in b.get("turkeys", []):
        style = str(tk.get("style", "turkey"))
        ev.add("creature:" + style)
        ev.add("creature:" + style.partition(":")[0])
        if tk.get("walk"):                               # a creature walking counts as walking (the Gatekeeper)
            ev.update({"verb:walk", "verb:run"} if tk.get("speed", 5.5) > 7 else {"verb:walk"})
        if style.partition(":")[0] in ("beetle", "ladybug", "firefly", "cootie", "queen"):  # (dog is not a bug)
            ev.add("creature:bug")
    if b.get("bus") is not None:
        ev.add("bus")
    life = b.get("life", [0, 0])
    if b.get("followers") or (life and sum(life) >= 6):
        ev.add("crowd")
    return ev


def _words(text):
    return [w for w in re.findall(r"[a-z][a-z'\-]*", text.lower())]


_FEMALE_SPEAKERS = {"mia", "mom", "zoe", "lily", "grandma", "female", "girl", "teen"}
_HERO_SPEAKERS = {"shxeesh", "harish", "hero", "max", "leo", "dad", "noob"}
_THIRD_PERSON_SPEECH_RE = re.compile(
    r"\b(?:she|he|her|him|mia|mom|zoe|lily|grandma|shxeesh|harish|max|leo|dad|noob)\s+"
    r"(?:said|whispered|teased|blushed|laughed|smiled|smirked|added|replied|yelled|groaned|shouted|cried|gasped|turned|looked|stepped|sighed|grinned)\b"
    r"|\bproving\s+(?:why|how)\b|\breminding\s+(?:everyone|me|us)\s+(?:why|how)\b",
    re.I,
)


_BRANDED_PLACE_RE = re.compile(
    r"\b(?:shxeesh|shreesh)\s+(?:school|pizza|cafe|shop|store|mall|bakery|diner|mart|restaurant)\b",
    re.I,
)


def check_beat(b):
    """-> (missing [(word, need)], waived [(word, why)], warnings [str])"""
    ev = _evidence(b)
    words = set(_words(b["text"]))
    waive = {k.lower(): v for k, v in (b.get("not_shown") or {}).items()}
    missing, waived, warn = [], [], []
    sp = str(b.get("speaker") or "").lower().strip()
    if sp in _FEMALE_SPEAKERS or sp in _HERO_SPEAKERS:
        m3 = _THIRD_PERSON_SPEECH_RE.search(b.get("text") or "")
        if m3:
            missing.append(("speaker:%s" % sp, "1st-person dialogue only (move %r into a narrator beat)" % m3.group(0)))
    mb = _BRANDED_PLACE_RE.search(b.get("text") or "")
    if mb:
        missing.append((mb.group(0), "say just 'school'/'the pizza place' in narration (branding stays on signs only)"))
    txt_low = (b.get("text") or "").lower()
    for e in VOCAB:
        hit = next((w for w in e["words"] if w in words), None)
        if hit is None:
            continue
        if hit == "give" and re.search(r"\bgive\s+it\s+a\b", txt_low):
            continue
        if hit == "tears" and re.search(r"\btears\s+(?:across|through|past|up|down)\b", txt_low):
            continue
        ok = any(all(part in ev for part in need.split("+")) for need in e["need"])
        if ok:
            continue
        key = next((w for w in e["words"] if w in waive), None)
        if key:
            waived.append((hit, waive[key]))
        else:
            missing.append((hit, " or ".join(e["need"])))
    for d in b.get("do", []):
        if d.get("do") == "hold" and d.get("item", "phone") not in RENDERABLE_HELD:
            warn.append("held item %r is not built in the renderer yet (only %s)" % (d.get("item"), sorted(RENDERABLE_HELD)))
    for p in b.get("props", []):
        if p.get("name") and not (p.get("prop") or p.get("kind") == "model" or p.get("model")):
            warn.append("prop %r is a plain box (looks like a placeholder)" % p["name"])
    return missing, waived, warn


def check_plan(plan):
    out = []
    for i, b in enumerate(plan["beats"]):
        m, w, x = check_beat(b)
        out.append((i, m, w, x))
    return out


_SPOKEN_NAME_RE = re.compile(
    r"\b(shxeesh|sheesh|harish|mia|max|zoe|leo|lily|mom|dad|grandma|noob)\b", re.I
)
_FIGHT_HINT_RE = re.compile(
    r"\b(fight|punch|uppercut|ko|knockdown|ring|gloves|sword|duel|aura|mog|slam|hit|smash)\b", re.I
)
_ROMANCE_HINT_RE = re.compile(
    r"\b(crush|love|date|prom|kiss|marry|girlfriend|boyfriend|heart|blush|shy|rose)\b", re.I
)


def check_script_style(plan):
    """Enforce tight low-word-count scripts, minimal spoken names, SFX punch, fight mogging & couple tension."""
    warns = []
    beats = plan.get("beats") or []
    full_text = " ".join(str(b.get("text") or "") for b in beats)
    words = _words(full_text)
    max_w, max_names = 88, 3
    try:
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        cfg = json.load(open(os.path.join(root, "settings.json"), encoding="utf8")).get("story") or {}
        max_w = int(cfg.get("max_words", max_w))
        max_names = int(cfg.get("max_spoken_character_names", max_names))
    except Exception:
        pass
    if len(words) > max_w:
        warns.append(f"SCRIPT WORDY ({len(words)} words > max {max_w}): trim chatter to match reference reel cadence")
    names_used = _SPOKEN_NAME_RE.findall(full_text)
    if len(names_used) > max_names:
        warns.append(f"TOO MANY SPOKEN NAMES ({len(names_used)} > {max_names}: {names_used}): let faces/voices carry identity")
    sfx_cnt = sum(len(b.get("sfx") or []) for b in beats)
    all_faces = {
        str(d.get("face") or "").lower()
        for b in beats for d in (b.get("do") or []) if d.get("face")
    }
    if _FIGHT_HINT_RE.search(full_text):
        if not any(f.startswith("mog_") for f in all_faces):
            warns.append("FIGHT MOG MISSING: stage mog_* expressions (mog_aura_smirk/mog_cold_stare) in fight beats")
        if sfx_cnt < 4:
            warns.append(f"FIGHT SOUND LIGHT ({sfx_cnt} sfx): layer punchy impacts/booms/snaps on hits and aura reveals")
    if _ROMANCE_HINT_RE.search(full_text):
        if not any(f in {"flirty", "stare_blush", "shy_uwu", "shock_blush"} for f in all_faces):
            warns.append("COUPLE TENSION LIGHT: use flirty/stare_blush/shy_uwu faces and breathing pauses instead of filler talk")
    return warns


if __name__ == "__main__":
    import sys
    p = json.load(open(sys.argv[1], encoding="utf8"))
    bad = 0
    for i, m, w, x in check_plan(p):
        for word, need in m:
            bad += 1
            print("beat %2d PICTURE: line says %r but the beat stages none of: %s" % (i, word, need))
        for word, why in w:
            print("beat %2d waived %r: %s" % (i, word, why))
        for s in x:
            print("beat %2d warn: %s" % (i, s))
    print(bad, "picture problem(s)")
