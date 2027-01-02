"""R5 "Strawberry Milk": Lily's crush pays her in milk to teach him how to confess. To another girl, she thinks."""
import math
from collections.abc import Callable
from dataclasses import dataclass, replace

import bpy

from film import props as P
from film.actor import Puppet
from film.script import Act, Cam, Key, Line, Shot, Thing, Vec

CAST = ("lily", "leo", "noob", "shxeesh")
LEAD = .55                                      # the song opens alone
WHITE, PINK, SUN, LIME, BLUE = "#ffffff", "#ff9ad0", "#ffd98a", "#c8f08a", "#9fd8ff"


def tell(say: str, show: str, speed: float, pause: float) -> Line:
    """Lily telling the story."""
    return Line("lily", say, show, speed, 0., 1., pause, WHITE)


def lily(say: str, show: str, speed: float, pitch: float, gain: float, pause: float) -> Line:
    """Lily in the scene."""
    return Line("lily", say, show, speed, pitch, gain, pause, PINK)


def leo(say: str, show: str, speed: float, pause: float) -> Line:
    return Line("leo", say, show, speed, 0., 1., pause, SUN)


def noob(say: str, show: str, speed: float, pause: float) -> Line:
    return Line("noob", say, show, speed, 0., 1., pause, LIME)


def bro(say: str, show: str, speed: float, pause: float) -> Line:
    return Line("shxeesh", say, show, speed, 0., 1., pause, BLUE)


LINES: list[Line] = [
    tell("My crush pays me in strawberry *milk to teach him how to confess.", "My crush pays me in strawberry MILK to teach him how to confess.", 1.16, .22),
    tell("To *another girl.", "To ANOTHER girl.", 1.0, .55),
    tell("I've liked Leo since the day he fell down the *stairs waving at me.", "I've liked Leo since the day he fell down the STAIRS waving at me.", 1.22, .30),
    leo("I need to tell a girl I *like her.", "I need to tell a girl I LIKE her.", 1.02, .16),
    lily("Cool! *Love that for you.", "Cool! LOVE that for you.", 1.1, 1.0, 1.1, .32),
    tell("Lesson one, *eye contact.", "Lesson one, EYE contact.", 1.16, .18),
    tell("He lasted one *second and fell in the *fountain.", "He lasted one second and fell in the FOUNTAIN.", 1.2, .62),
    leo("How was that?", "How was that?", 1.0, .30),
    lily("Wet.", "WET.", .95, -.4, 1.0, .40),
    tell("Lesson two, I made him practise on *Noob.", "Lesson two, I made him practise on NOOB.", 1.18, .22),
    leo("I really *like you.", "I really LIKE you.", .92, .45),
    noob("*Nobody's ever said that to me.", "NOBODY'S ever said that to me.", 1.0, .25),
    tell("They went for *pizza. I wasn't *invited.", "They went for PIZZA. I wasn't INVITED.", 1.12, .34),
    tell("Lesson three, I asked what she's *like.", "Lesson three, I asked what she's LIKE.", 1.18, .22),
    leo("She's *loud. She cheats at *Uno. She thinks nobody *notices.", "She's LOUD. She cheats at UNO. She thinks nobody NOTICES.", 1.08, .25),
    lily("She sounds *awful.", "She sounds AWFUL.", .98, -.3, 1.0, .35),
    leo("She's *perfect.", "She's PERFECT.", .86, .55),
    tell("I never drank the milk. I kept every carton on my *shelf.", "I never drank the milk. I kept EVERY carton on my SHELF.", 1.14, .22),
    tell("Yes, I know how that *sounds.", "Yes, I KNOW how that sounds.", 1.16, .30),
    tell("*Six lessons in, he still couldn't finish a sentence.", "SIX lessons in, he still couldn't finish a sentence.", 1.18, .14),
    tell("So I wrote the whole confession *for him.", "So I wrote the WHOLE confession for him.", 1.12, .22),
    lily("Just read her *this. Bridge, tonight, seven o'clock.", "Just read her THIS. BRIDGE, tonight, SEVEN o'clock.", 1.08, -.2, 1.0, .25),
    leo("Will *you be there?", "Will YOU be there?", .95, .30),
    lily("Why would *I be there?", "Why would I be there?", .94, .2, .95, .55),
    tell("That night I was crying in bed when my *brother walked in and drank my *milk.", "That night I was CRYING in bed when my BROTHER walked in and DRANK my MILK.", 1.18, .12),
    lily("That was from *LEO!", "THAT was from LEO!", 1.05, 1.6, 1.25, .22),
    bro("Why's there a *letter on the bottom?", "Why's there a LETTER on the bottom?", 1.04, .45),
    tell("I turned over the next one. Then *all of them.", "I turned over the next one. Then ALL of them.", 1.1, .28),
    tell("I. T. S. Y. O.", "I. T. S. Y. O.", .9, .25),
    lily("It's *yo? Yo *what?", "It's YO? Yo WHAT?", 1.0, 1.2, 1.15, .40),
    bro("*U.", "U.", .85, .60),
    tell("I have never run so fast in my *life. I forgot my *shoes.", "I have never RUN so fast in my LIFE. I forgot my SHOES.", 1.2, .30),
    leo("You're two hours *late.", "You're TWO hours LATE.", .98, .22),
    lily("You *failed six lessons!", "You FAILED six lessons!", 1.04, 1.2, 1.2, .35),
    leo("If I *passed, you'd stop coming.", "If I PASSED, you'd stop coming.", .92, .60),
    lily("Then *say it.", "Then SAY it.", .90, -.2, .95, .40),
    leo("You're loud. You *cheat at Uno. And I fell in a fountain because you *looked at me.", "You're LOUD. You CHEAT at UNO. And I fell in a FOUNTAIN because you LOOKED at me.", .98, .55),
    lily("*Six out of ten.", "SIX out of ten.", .95, -.2, 1.0, .20),
    leo("*Six?", "SIX?!", 1.0, .25),
    lily("You need more *lessons.", "You need more LESSONS.", .95, .3, 1.0, .35),
    tell("So now, every single *Friday,", "So now, every single FRIDAY...", 1.14, .12),
]
# caption words with their own colour: pink for love, green for things and numbers, red for bad news
HOT: dict[str, str] = {"MILK": "#ff7ab8", "CRUSH": "#ff7ab8", "LIKE": "#ff7ab8", "LOVE": "#ff7ab8", "CONFESS": "#ff7ab8", "ANOTHER": "#ff4d4d", "FELL": "#ff4d4d", "STAIRS": "#ff4d4d", "FOUNTAIN": "#7dff6b", "EYE": "#7dff6b", "ONE": "#7dff6b",
                        "LIKED": "#ff7ab8", "PERFECT": "#ff7ab8", "LEO": "#ff7ab8", "LOOKED": "#ff7ab8", "FRIDAY": "#ff7ab8", "AWFUL": "#ff4d4d", "CRYING": "#ff4d4d", "INVITED": "#ff4d4d", "LATE": "#ff4d4d", "FAILED": "#ff4d4d", "FAIL": "#ff4d4d", "NOOB": "#7dff6b", "PIZZA": "#7dff6b", "UNO": "#7dff6b", "CARTON": "#7dff6b", "SHELF": "#7dff6b", "LETTER": "#7dff6b", "SHOES": "#7dff6b", "SIX": "#7dff6b", "TWO": "#7dff6b", "SEVEN": "#7dff6b", "BRIDGE": "#7dff6b", "U": "#7dff6b"}
G, PLAZA = 1.17, 1.27                           # paving heights on Market Street and round the fountain
STREET: Vec = (1.5, -60., G)
GIVE = {"rx": 58., "rz": 15., "lx": 58., "lz": -15.}
POCKETS = {"rx": -8., "lx": -8., "ro": 7., "lo": 7.}


def props() -> dict[str, bpy.types.Object]:
    out = {"milk": P.carton("milk", False), "crushed": P.carton("crushed", True), "stairs": P.stairs(), "tear": P.tear(), "tear2": P.tear()}
    out |= {n + i: P.mark(n, z) for n, z, ids in (("vein", .5, ("",)), ("sweat", .5, ("", "2")), ("bang", .9, ("",)), ("spark", .6, ("1", "2", "3", "4", "5"))) for i in ids}
    out |= {f"dust{i}": P.group(f"dust{i}", [o]) for i, o in enumerate(P.puffs(6, "#f3e7da", 9))}
    out |= {"page": P.page(), "cards": P.cards(5, 0), "cards2": P.cards(3, 2), "pillow": P.pillow(), "shoes": P.sneakers(), "table": P.table(), "pizza": P.pizza()}
    out |= {"let" + c: P.lettered(c) for c in "ITSYOU"}
    out["bedroom"] = P.bedroom([P.carton(f"shelf{i}", False) for i in range(12)])
    return out | {f"drop{i}": P.group(f"drop{i}", [o]) for i, o in enumerate(P.drops(30, 3))}


def outfits(cast: dict[str, Puppet]) -> dict[tuple[str, str], tuple[list[bpy.types.Object], list[bpy.types.Object]]]:
    return {}


def by(at: Vec, x: float, y: float, z: float) -> Vec:
    return (at[0] + x, at[1] + y, at[2] + z)


def sparkles(t: float, who: str) -> list[Thing]:
    places = ((-1.1, 1.3), (1.15, .9), (-.9, -.2), (1.3, 1.9), (.2, 2.3))
    return [Thing(f"spark{i + 1}", f"{who}:Head", [(t + .09 * i, {"x": x, "y": .5, "z": z, "s": .01, "d": .01}), (t + .09 * i, {"s": 1, "ry": 90, "d": .3}), (t + .5 + .09 * i, {"s": .01, "ry": 200, "d": .35, "soft": 1})], True) for i, (x, z) in enumerate(places)]


def dust(at: Vec, t: float) -> list[Thing]:
    return [Thing(f"dust{i}", "", [(t, {"x": at[0], "y": at[1] - .6, "z": at[2] + .3, "s": .1, "d": .01}), (t, {"x": at[0] + 2.6 * math.sin(i * 1.05), "y": at[1] - .8 + .5 * math.cos(i * 2.), "z": at[2] + .5 + .3 * (i % 3), "s": .55, "d": .4}), (t + .35, {"s": .01, "d": .5, "soft": 1})]) for i in range(6)]


def splash(at: Vec, t: float) -> list[Thing]:
    """Thirty blobs thrown up and out, then down again; the front ones come at the lens."""
    out = []
    for i in range(30):
        a, r = i * 2.4, 1.4 + 2.6 * ((i * 7) % 10) / 10
        top = 3.2 + 2.8 * ((i * 3) % 7) / 7
        x, y = at[0] + r * math.sin(a), at[1] + r * math.cos(a) - (5. if i % 4 == 0 else 1.)
        out.append(Thing(f"drop{i}", "", [(t, {"x": at[0], "y": at[1], "z": at[2], "s": .6, "d": .01}), (t, {"x": (at[0] + x) / 2, "y": (at[1] + y) / 2, "z": at[2] + top, "s": 1.5, "d": .34, "soft": 1}), (t + .34, {"x": x, "y": y, "z": at[2] - 1.2, "d": .42, "soft": 1})]))
    return out


def splash_at(lines: list[tuple[float, float]]) -> float:
    a, b = lines[6]
    return a + .84 * (b - a)


def shots(lines: list[tuple[float, float]]) -> list[Shot]:
    out: list[Shot] = []

    def s(i: int, k: float) -> float:
        return lines[i][0] + k * (lines[i][1] - lines[i][0])

    def add(t0: float, t1: float, a: Cam, b: Cam, acts: list[Act], things: list[Thing], **kw: object) -> None:
        out.append(Shot(round(t0, 3), round(t1, 3), "day", -48., a, b, acts, things=things, **kw))
    m = STREET
    # 1 the carton slides at the lens, him behind it
    add(0, s(0, .17), Cam(by(m, 0, 0, 4.4), 7.4, 3, 3), Cam(by(m, 0, 0, 4.3), 6.3, 0, 2), [Act("leo", m, 180, [(0, {"rx": 20, "lx": 20, "rz": 15, "lz": -15, "hp": -4}), (.05, GIVE | {"rx": 84., "lx": 84., "lean": -5., "hp": 2., "d": .3}), (.62, {"hr": 8})], [(0, "shy"), (.6, "hopeful")])],
        [Thing("milk", "leo:Torso", [(0, {"y": .8, "z": -.2, "rz": 180, "s": .9}), (.05, {"y": 2.0, "z": 1.02, "s": .82, "d": .3})])])
    # 2 pays me: she takes it, trying to look normal
    add(s(0, .17), s(0, .44), Cam(by(m, 0, 0, 4.7), 9.4, -12, 2), Cam(by(m, 0, 0, 4.8), 8.7, -9, 2),
        [Act("leo", by(m, -1.35, .1, 0), 214, [(0, GIVE), (.35, {"rx": 10, "lx": 10, "rz": 0, "lz": 0})], [(0, "hopeful")]), Act("lily", by(m, 1.35, 0, 0), 146, [(0, {"rx": 20, "lx": 20}), (.18, GIVE), (.5, {"hp": 8, "hr": -6})], [(0, "calm"), (.3, "shy")])],
        [Thing("milk", "lily:Torso", [(0, {"y": 2.1, "z": .5, "rz": 180, "s": .9}), (.2, {"y": 1.42, "d": .25})])])
    # 3 MILK: the carton fills the picture
    add(s(0, .44), s(0, .64), Cam(by(m, 0, -1.6, 4.0), 4.6, 6, 2), Cam(by(m, 0, -1.6, 4.05), 3.8, -3, 1), [Act("lily", m, 180, [(0, GIVE | {"hp": 4., "rx": 80., "lx": 80.})], [(0, "hopeful")])], [Thing("milk", "lily:Torso", [(0, {"y": 1.55, "z": 1.02, "rz": 168, "s": .84}), (.05, {"rz": 192, "d": .6, "soft": 1})]), *sparkles(.05, "lily")], stop=.5)
    # 4 teach him how to confess
    add(s(0, .64), s(1, -.10), Cam(by(m, 0, 0, 4.6), 9.8, 10, 2), Cam(by(m, 0, 0, 4.7), 9.0, 7, 2),
        [Act("lily", by(m, -1.4, 0, 0), 205, [(0, {"rx": 20, "lx": 20}), (.05, {"lx": 118, "lz": 6, "lean": 3}), (.45, {"lx": 96, "lz": 22}), (.75, {"lx": 124, "lz": 2})], [(0, "smug")]), Act("leo", by(m, 1.4, .1, 0), 158, [(0, {"rx": 84, "rz": 32, "lx": 84, "lz": -32, "hp": 8}), (.5, {"hp": -4}), (.75, {"hp": 10})], [(0, "hopeful")])], [])
    # 5 to another girl: the smile dies
    add(s(1, -.10), s(2, -.05), Cam(by(m, 0, 0, 4.6), 5.6, -5, 1), Cam(by(m, 0, 0, 4.65), 4.0, -1, 0), [Act("lily", m, 180, [(0, GIVE | {"hr": 6., "rx": 72., "lx": 72.}), (.34, {"hr": 0, "hp": 5, "d": .15})], [(0, "happy"), (.30, "stunned"), (.74, "deadpan")])],
        [Thing("milk", "lily:Torso", [(0, {"y": 1.35, "z": .95, "rz": 180, "s": .58}), (.95, {"z": 1.12, "y": 1.25, "d": .2})])], shakes=[(.32, .10)])
    # 6 I've liked Leo since
    add(s(2, -.05), s(2, .33), Cam(by(m, .2, 0, 4.5), 6.0, -14, 1), Cam(by(m, .2, 0, 4.55), 5.3, -10, 1), [Act("lily", m, 172, [(0, GIVE | {"hp": 8.}), (.3, {"hr": -10, "hp": -5, "hy": 12})], [(0, "shy"), (.45, "soft")])], [Thing("milk", "lily:Torso", [(0, {"y": 1.15, "z": .55, "rz": 180, "s": .85})]), *sparkles(.35, "lily")])
    # 7 the stairs
    st: Vec = (1.5, -57.5, G)
    place = Thing("stairs", "", [(0, {"x": st[0], "y": st[1], "z": st[2]})])
    wave: list[Key] = [(0, {"rx": 150, "ro": 16})] + [(.1 + .16 * i, {"ro": 42 if i % 2 else 4, "d": .15}) for i in range(4)]
    trip = s(2, .60) - s(2, .33)
    fall: list[Key] = [*wave, (trip - .12, {"y": -.5, "d": .15}), (trip, {"tx": -62, "lx": 150, "lo": 40, "rl": 40, "ll": -40, "y": -1.6, "d": .2, "soft": 1}), (trip + .16, {"tx": -250, "y": -4.2, "z": -2.3, "d": .30, "soft": 1}), (trip + .44, {"tx": -450, "y": -7.0, "z": -5.3, "rl": 10, "ll": -10, "d": .26, "soft": 1})]
    add(s(2, .33), s(2, .60) + .72, Cam(by(st, 0, 0, 5.8), 14.2, 9, 1), Cam(by(st, 0, -1.2, 3.9), 12.6, 5, 5), [Act("leo", by(st, 0, 5.9, 4.06), 180, fall, [(0, "happy"), (trip, "shocked"), (trip + .3, "squeeze")])], [place, *dust(by(st, 0, -1.4, 0), trip + .62)], shakes=[(trip + .66, .30)], stop=.8)
    low = by(st, 0, -1.9, -1.55)
    add(s(2, .60) + .72, s(3, -.08), Cam(by(st, 0, -2.6, 1.5), 8.4, 14, 7), Cam(by(st, 0, -2.6, 1.6), 7.4, 10, 6), [Act("leo", low, 180, [(0, {"tx": -90, "rl": 8, "ll": -8, "rx": 168, "lx": 30, "lo": 40, "hp": 72}), (.12, {"ro": 40, "d": .14}), (.28, {"ro": 0, "d": .14}), (.44, {"ro": 40, "d": .14}), (.60, {"ro": 0, "d": .14})], [(0, "squeeze"), (.2, "happy")])], [place], stop=.8)
    # 8 I need to tell a girl I like her
    add(s(3, -.08), s(3, .58), Cam(by(m, 0, 0, 4.5), 7.2, 8, 1), Cam(by(m, 0, 0, 4.5), 6.3, 5, 1), [Act("leo", m, 176, [(0, POCKETS), (.3, {"rx": 92, "rz": 38, "hp": 6}), (.6, {"hp": -2})], [(0, "calm")])], [])
    add(s(3, .58), s(4, -.05), Cam(by(m, 0, 0, 4.6), 4.9, -6, 0), Cam(by(m, 0, 0, 4.6), 4.5, -4, 0), [Act("leo", m, 184, [(0, {"rx": 92, "rz": 38}), (.12, {"hy": 9, "hr": -8, "hp": 2})], [(0, "shy")])], [])
    # 9 cool, love that for you
    add(s(4, -.05), s(4, .40), Cam(by(m, 0, 0, 4.6), 5.4, 3, 1), Cam(by(m, 0, 0, 4.6), 4.9, 0, 1), [Act("lily", m, 180, [(0, GIVE | {"hr": -8.}), (.05, {"sq": .06}), (.25, {"sq": 0, "hr": 7})], [(0, "happy")])], [Thing("milk", "lily:Torso", [(0, {"y": 1.2, "z": .5, "rz": 180, "s": .85})])], shakes=[(.05, .06)])
    add(s(4, .40), s(4, .80), Cam(by(m, 0, -1.5, 3.75), 4.2, -8, 2), Cam(by(m, 0, -1.5, 3.8), 3.7, -4, 1), [Act("lily", m, 180, [(0, GIVE), (.10, {"rz": 23, "lz": -23, "d": .1})], [(0, "happy")])], [Thing("crushed", "lily:Torso", [(0, {"y": 1.5, "z": .8, "rz": 180, "s": .85}), (.1, {"s": 1.0, "d": .1}), (.22, {"s": .9})])], shakes=[(.1, .14)], stop=.5)
    add(s(4, .80), s(5, -.04), Cam(by(m, 0, 0, 4.6), 4.9, 2, 0), Cam(by(m, 0, 0, 4.6), 4.5, 0, 0), [Act("lily", m, 180, [(0, GIVE), (.1, {"hr": 5})], [(0, "happy"), (.22, "twitch")])], [Thing("crushed", "lily:Torso", [(0, {"y": 1.2, "z": .5, "rz": 180, "s": .9})]), Thing("vein", "lily:Head", [(.24, {"x": -.55, "y": .6, "z": 1.0, "s": .01, "d": .01}), (.24, {"s": 1})], True)])
    # 10 lesson one: eye contact, in front of the fountain
    f: Vec = (0., -10.6, PLAZA)
    add(s(5, -.04), s(5, .50), Cam(by(f, 0, 0, 4.7), 11.4, 16, 3), Cam(by(f, 0, 0, 4.8), 10.2, 9, 3), [Act("lily", by(f, -1.5, 0, 0), 250, [(0, {"rx": 20}), (.1, {"rx": 88, "rz": 10})], [(0, "calm")]), Act("leo", by(f, 1.5, 0, 0), 110, [(0, POCKETS), (.2, {"lean": 4})], [(0, "calm")])], [], stop=.8)
    add(s(5, .50), s(6, -.04), Cam(by(f, 0, 0, 4.6), 8.2, 0, 0), Cam(by(f, 0, 0, 4.6), 7.3, 0, 0), [Act("lily", by(f, -1.12, 0, 0), 222, [(0, {"hp": 0}), (.1, {"lean": -5})], [(0, "calm"), (.3, "soft")]), Act("leo", by(f, 1.12, 0, 0), 138, [(0, {"hp": 0}), (.35, {"lean": 5})], [(0, "calm"), (.3, "stunned")])], [])
    # 11 one second
    hit = splash_at(lines)
    add(s(6, -.04), s(6, .46), Cam(by(f, 0, 0, 4.6), 4.4, -6, 0), Cam(by(f, 0, 0, 4.65), 3.7, -3, 0), [Act("leo", f, 180, [(0, {"hp": 2}), (.55, {"hr": 7, "hp": -6, "sq": .04})], [(0, "stunned"), (.45, "shy"), (.78, "panic")])],
        [Thing("sweat", "leo:Head", [(.5, {"x": .66, "y": .4, "z": 1.0, "s": .01, "d": .01}), (.5, {"s": 1}), (.7, {"z": .6, "d": .6, "soft": 1})], True)], shakes=[(.78, .08)])
    # 12 into the fountain
    t0 = s(6, .46)
    d = hit - t0
    back: list[Key] = [(0, {"rx": 110, "rz": 20, "lx": 110, "lz": -20}), (.02, {"y": .9, "lean": 10, "d": d * .45, "soft": 1}), (d * .42, {"rx": 160, "ro": 40, "lx": 165, "lo": 40, "rl": 30, "d": .2}), (d * .5, {"tx": 104, "y": 3.9, "z": 1.5, "rl": 50, "ll": 34, "d": d * .30, "soft": 1}), (d * .80, {"z": -.1, "d": d * .20, "soft": 1}), (d, {"z": -1.5, "d": .25, "soft": 1})]
    add(t0, hit + .32, Cam(by(f, 0, 1.2, 4.6), 12.4, 6, 4), Cam(by(f, 0, 2.2, 4.6), 11.2, 3, 5), [Act("leo", f, 180, back, [(0, "panic"), (d * .45, "shocked")])], splash(by(f, 0, 4.6, 2.1), d), shakes=[(d, .30)], stop=.9)
    # 13 how was that?
    w: Vec = (0., -5.4, 1.25)
    bath: list[Key] = [(0, {"rl": 78, "ll": 78, "rx": 24, "lx": 24, "hp": -4}), (s(7, 0) - hit - .3, {"hr": 9, "hp": 4, "rx": 128, "rz": 14}), (s(7, .6) - hit - .32, {"hr": -4})]
    drip = [Thing(n, "leo:Head", [(b, {"x": x, "y": .78, "z": .05, "s": .01, "d": .01}), (b, {"s": 1.5, "d": .15}), (b + .15, {"z": -.75, "d": .45, "soft": 1}), (b + .6, {"s": .01, "d": .05})]) for n, x, b in (("tear", .44, .25), ("tear2", -.40, .55))]
    add(hit + .32, s(8, -.45), Cam(by(w, 0, 0, 4.7), 8.6, 5, 9), Cam(by(w, 0, 0, 4.8), 7.6, 2, 8), [Act("leo", w, 180, bath, [(0, "twitch"), (.3, "deadpan"), (s(7, 0) - hit - .3, "hopeful")])], drip, stop=.8)
    # 14 wet
    add(s(8, -.45), lines[9][0] - .05, Cam(by(f, 0, 0, 4.55), 5.8, -4, 1), Cam(by(f, 0, 0, 4.6), 5.3, -2, 1), [Act("lily", f, 180, [(0, GIVE | {"hp": 2., "rx": 72., "lx": 72.}), (.3, {"hr": 6})], [(0, "deadpan")])], [Thing("milk", "lily:Torso", [(0, {"y": 1.25, "z": 1.12, "rz": 180, "s": .58}), (.22, {"z": .95, "y": 1.35, "d": .15})])])
    return out + lessons(lines) + cartons(lines) + bridge(lines)


@dataclass(frozen=True)
class Spot:
    """A place seen from one side: r is to the right of the picture, f away from the lens."""
    base: Vec
    az: float
    sky: str
    sun: float

    def p(self, r: float, f: float, z: float) -> Vec:
        a = math.radians(self.az)
        return (self.base[0] + r * math.cos(a) - f * math.sin(a), self.base[1] + r * math.sin(a) + f * math.cos(a), self.base[2] + z)

    def cam(self, r: float, f: float, z: float, dist: float, turn: float, el: float) -> Cam:
        return Cam(self.p(r, f, z), dist, self.az + turn, el)

    def act(self, who: str, r: float, f: float, turn: float, keys: list[Key], looks: list[tuple[float, str]], walk: float) -> Act:
        """turn 0 faces the lens, positive turns to the right of the picture."""
        return Act(who, self.p(r, f, 0), 180 + self.az + turn, keys, looks, walk=walk)

    def shot(self, t0: float, t1: float, a: Cam, b: Cam, acts: list[Act], things: list[Thing], shakes: list[tuple[float, float]], stop: float, air: str) -> Shot:
        if len(acts) > 1:                           # room for two people side by side
            a, b = replace(a, dist=a.dist * 1.2), replace(b, dist=b.dist * 1.2)
        return Shot(round(t0, 3), round(t1, 3), self.sky, self.sun, a, b, acts, things=things, shakes=shakes, stop=stop, air=air)


LAKE = Spot((-43.5, -80.5, 1.04), 80., "day", -50.)
DUSK = Spot((1.5, -36., G), 0., "golden", -55.)
TREES = Spot(STREET, 0., "golden", -55.)
NIGHT = Spot(STREET, 0., "night", 150.)
ROOM = Spot((420., 420., 40.), 0., "night", 150.)
BRIDGE = Spot((91.7, 59.0, 3.62), 58., "night", 150.)
HOLD = {"y": 1.35, "z": .48, "rz": 180., "s": .74}
SIT = {"rl": 80., "ll": 80.}


def timer(lines: list[tuple[float, float]]) -> Callable[[int, float], float]:
    return lambda i, k: lines[i][0] + k * (lines[i][1] - lines[i][0])


def pop_mark(name: str, who: str, t: float, x: float, z: float) -> Thing:
    return Thing(name, f"{who}:Head", [(t, {"x": x, "y": .6, "z": z, "s": .01, "d": .01}), (t, {"s": 1})], True)


def lessons(lines: list[tuple[float, float]]) -> list[Shot]:
    """Noob, pizza, the Uno cheat, and the confession she writes for somebody else."""
    s, k, d, g = timer(lines), LAKE, DUSK, TREES
    out: list[Shot] = []
    # lesson two: Noob is pushed into the picture
    out.append(k.shot(s(9, 0) - .05, s(9, .55), k.cam(-.75, 0, 4.6, 9.8, -8, 2), k.cam(-.7, 0, 4.6, 8.9, -4, 2), [k.act("lily", 0, 0, -8, [(0, {"rx": 20}), (.1, {"rx": 92, "rz": -12, "ro": 30}), (.6, {"hr": 8})], [(0, "smug")], 0), k.act("leo", -1.9, .5, 30, [(0, POCKETS)], [(0, "hopeful")], 0)], [], [], .5, "petals"))
    out.append(k.shot(s(9, .55), s(10, 0) - .05, k.cam(0, 0, 4.4, 7.6, 6, 2), k.cam(0, 0, 4.4, 6.2, 2, 1), [k.act("noob", 0, 0, 0, [(0, {"y": 0, "sq": -.10, "rx": 40, "lx": 40}), (.12, {"sq": .05}), (.3, {"sq": 0, "hr": 12})], [(0, "stunned")], 0)], [], [(.05, .10)], .5, "petals"))
    out.append(k.shot(s(10, 0) - .05, s(10, 1) + .10, k.cam(0, 0, 4.5, 8.2, 5, 1), k.cam(0, 0, 4.6, 6.6, 2, 0), [k.act("leo", -1.05, 0, 48, [(0, {"rx": 10}), (.1, {"rx": 88, "rz": 20, "lx": 88, "lz": -20, "hp": 4})], [(0, "shy"), (.5, "hopeful")], 0), k.act("noob", 1.05, 0, -48, [(0, {"rx": 88, "rz": 24, "lx": 88, "lz": -24})], [(0, "calm"), (.7, "stunned")], 0)], [], [], .4, "petals"))
    out.append(k.shot(s(10, 1) + .10, s(11, .55), k.cam(0, 0, 4.5, 5.2, -5, 0), k.cam(0, 0, 4.6, 4.0, -2, 0), [k.act("noob", 0, 0, 0, [(0, {"hp": 0}), (.35, {"hr": 9, "hp": 5})], [(0, "stunned"), (.3, "hopeful"), (.75, "teary")], 0)], [*sparkles(.35, "noob"), Thing("tear", "noob:Head", [(.9, {"x": -.20, "y": .40, "z": .28, "s": .01, "d": .01}), (.9, {"s": 1.2, "d": .2}), (1.1, {"z": -.15, "d": .9, "soft": 1})])], [], .4, "petals"))
    out.append(k.shot(s(11, .55), s(12, 0) - .05, k.cam(0, 0, 4.6, 7.0, 3, 1), k.cam(0, 0, 4.6, 6.4, 1, 1), [k.act("noob", .75, 0, -62, [(0, {"rx": 60, "lx": 60}), (.1, {"rx": 74, "rz": 20, "lx": 74, "lz": -20, "lean": 8})], [(0, "crying")], 0), k.act("leo", -.75, .1, 40, [(0, {"rx": 20, "lx": 20}), (.12, {"lean": -5, "rx": 60, "ro": 30})], [(0, "stunned"), (.5, "panic")], 0)], [], [(.1, .08)], .4, "petals"))
    # pizza without her
    eat = [(0, {"rx": 52, "rz": 10, "lx": 52, "lz": -10, "hp": -6})] + [(.15 + .25 * i, {"hr": 7 * (-1) ** i, "d": .2}) for i in range(8)]
    out.append(d.shot(s(12, 0) - .05, s(12, .52), d.cam(0, 0, 4.4, 9.2, -10, 5), d.cam(0, 0, 4.4, 8.3, -6, 4), [d.act("noob", -.95, 0, 12, eat, [(0, "happy")], 0), d.act("leo", 1.15, .1, -14, [(0, {"rx": 30}), (.2, {"rx": 120, "rz": 20}), (.6, {"rx": 70})], [(0, "happy")], 0)], [Thing("pizza", "noob:Torso", [(0, dict(HOLD))])], [], .6, "petals"))
    out.append(d.shot(s(12, .52), s(13, 0) - .05, d.cam(-.3, 0, 4.5, 6.6, 6, 1), d.cam(-.6, 0, 4.6, 5.6, 4, 1), [d.act("lily", -.9, -.2, 4, [(0, GIVE), (.35, {"hp": 5, "hr": -5})], [(0, "deadpan"), (.55, "twitch")], 0), d.act("noob", 1.5, 5.5, 0, eat, [(0, "happy")], 0), d.act("leo", 3.2, 5.6, -14, [(0, {"rx": 70})], [(0, "happy")], 0)], [Thing("milk", "lily:Torso", [(0, {"y": 1.2, "z": .66, "rz": 180, "s": .68})]), Thing("pizza", "noob:Torso", [(0, dict(HOLD))])], [], .28, "petals"))
    # lesson three: what's she like
    a, b = s(14, .28), s(14, .62)
    out.append(g.shot(s(13, 0) - .05, s(14, 0) - .04, g.cam(0, 0, 4.6, 9.4, -9, 2), g.cam(0, 0, 4.6, 8.4, -5, 2), [g.act("lily", -1.3, 0, 34, [(0, {"rx": 70, "rz": 30, "lx": 50, "lz": -40}), (.8, {"hr": 9, "hp": 3}), (1.1, {"rx": 86, "rz": 10})], [(0, "calm"), (.9, "smug")], 0), g.act("leo", 1.3, .1, -34, [(0, POCKETS), (.9, {"hp": 9, "hy": 12})], [(0, "calm"), (.9, "shy")], 0)], [], [], .5, "petals"))
    out.append(g.shot(s(14, 0) - .04, a, g.cam(0, 0, 4.6, 5.6, 4, 0), g.cam(0, 0, 4.6, 5.1, 2, 0), [g.act("leo", 0, 0, -12, [(0, {"rx": 20}), (.1, {"rx": 100, "rz": 30, "hr": -6})], [(0, "soft")], 0)], [], [], .4, "petals"))
    # she cheats at Uno: one card goes behind her back
    out.append(k.shot(a, b, k.cam(0, 0, 4.0, 8.6, 10, 4), k.cam(.3, 0, 4.1, 7.4, 6, 3), [k.act("lily", .2, 0, -6, [(0, GIVE | {"hy": 20.}), (.25, {"lx": -35, "lo": 20, "hy": -24}), (.55, {"hr": 6})], [(0, "calm"), (.3, "smug")], 0), k.act("leo", -2.0, 1.2, 42, [(0, GIVE | {"hp": -10.}), (.35, {"hy": 10})], [(0, "calm"), (.45, "soft")], 0)], [Thing("cards", "lily:Torso", [(0, {"y": 1.35, "z": .85, "rz": 180, "s": .95})]), Thing("cards2", "lily:Left Arm", [(.2, {"y": -.1, "z": -1.9, "rz": 20, "s": .01, "d": .01}), (.2, {"s": .9, "d": .1})])], [], .5, "petals"))
    out.append(g.shot(b, s(15, 0) - .04, g.cam(0, 0, 4.6, 5.0, -4, 0), g.cam(0, 0, 4.65, 4.2, -1, 0), [g.act("leo", 0, 0, -6, [(0, {"rx": 20, "hr": -5}), (.4, {"hr": 6, "hp": 3, "hy": -8})], [(0, "soft"), (.55, "shy")], 0)], sparkles(.3, "leo"), [], .35, "petals"))
    out.append(g.shot(s(15, 0) - .04, s(16, 0) - .05, g.cam(0, 0, 4.6, 5.3, 5, 0), g.cam(0, 0, 4.6, 4.9, 3, 0), [g.act("lily", 0, 0, 8, [(0, {"rx": -6, "ro": 20, "lx": -6, "lo": 20}), (.4, {"hr": -8, "hp": -5})], [(0, "deadpan"), (.55, "fume")], 0)], [], [], .4, "petals"))
    out.append(g.shot(s(16, 0) - .05, s(16, .95), g.cam(0, 0, 4.65, 5.0, -3, 0), g.cam(0, 0, 4.7, 3.7, 0, 0), [g.act("leo", 0, 0, -8, [(0, POCKETS), (.3, {"hr": -6, "hy": -6, "d": .6, "soft": 1})], [(0, "soft"), (.3, "hopeful")], 0)], sparkles(.25, "leo"), [], .3, "petals"))
    out.append(g.shot(s(16, .95), s(17, 0) - .06, g.cam(0, 0, 4.65, 4.6, 3, 0), g.cam(0, 0, 4.65, 4.2, 1, 0), [g.act("lily", 0, 0, 6, [(0, {"rx": -6, "ro": 20, "lx": -6, "lo": 20}), (.15, {"hp": -9, "d": .5, "soft": 1})], [(0, "deadpan"), (.2, "sad")], 0)], [], [], .35, "petals"))
    # the shelf
    r = ROOM
    room = Thing("bedroom", "", [(0, {"x": r.base[0], "y": r.base[1], "z": r.base[2]})])
    out.append(r.shot(s(17, 0) - .06, s(17, .46), r.cam(.4, 0, 4.3, 7.8, -6, 1), r.cam(.4, 0, 4.3, 7.0, -3, 1), [r.act("lily", .4, 0, 14, [(0, GIVE), (.35, {"hp": -8, "hr": 7})], [(0, "soft")], 0)], [room, Thing("milk", "lily:Torso", [(0, {"y": 1.2, "z": .5, "rz": 180, "s": .8})])], [], .8, ""))
    out.append(r.shot(s(17, .46), s(18, 0) - .05, r.cam(3.4, 4.2, 5.5, 7.0, -14, -2), r.cam(5.8, 4.2, 5.9, 6.2, -5, -2), [], [room], [], .9, ""))
    out.append(r.shot(s(18, 0) - .05, s(19, 0) - .10, r.cam(3.2, 1.2, 4.6, 5.8, 5, 0), r.cam(3.2, 1.2, 4.6, 5.3, 2, 0), [r.act("lily", 3.2, 1.2, 0, [(0, {"rx": 0}), (.25, {"rx": 62, "ro": 50, "lx": 62, "lo": 50, "hr": 8}), (.85, {"rx": 20, "ro": 8, "lx": 20, "lo": 8, "hr": 0})], [(0, "deadpan"), (.5, "fume")], 0)], [room], [], .5, ""))
    # six lessons in
    gush: list[Key] = [(0, {"rx": 30, "lx": 30})] + [(.1 + .16 * i, {"rx": 62 if i % 2 else 24, "lx": 24 if i % 2 else 62, "ro": 14, "lo": 14, "hr": 7 * (-1) ** i, "d": .14}) for i in range(14)]
    out.append(d.shot(s(19, 0) - .10, s(19, .42), d.cam(0, 0, 4.6, 9.2, 8, 2), d.cam(0, 0, 4.6, 8.4, 5, 2), [d.act("leo", 1.2, 0, -32, gush, [(0, "panic")], 0), d.act("lily", -1.2, 0, 24, [(0, {"rx": -6, "ro": 20, "lx": -6, "lo": 20}), (.6, {"hp": 12})], [(0, "deadpan")], 0)], [Thing("sweat", "leo:Head", [(.1, {"x": .7, "y": .4, "z": 1.0, "s": 1, "d": .1}), (.5, {"z": .5, "d": .7, "soft": 1})], True)], [], .5, "petals"))
    out.append(d.shot(s(19, .42), s(20, 0) - .05, d.cam(0, 0, 4.6, 5.4, -5, 0), d.cam(0, 0, 4.6, 4.5, -2, 0), [d.act("leo", 0, 0, 0, gush, [(0, "panic"), (.55, "stunned"), (.9, "squeeze")], 0)], [Thing("sweat2", "leo:Head", [(0, {"x": -.68, "y": .4, "z": 1.0, "s": 1, "d": .1}), (.4, {"z": .5, "d": .7, "soft": 1})], True)], [(.9, .08)], .4, "petals"))
    out.append(d.shot(s(20, 0) - .05, s(20, .55), d.cam(0, -1.3, 3.9, 5.0, 8, 6), d.cam(0, -1.3, 3.95, 4.2, 4, 4), [d.act("lily", 0, 0, 0, [(0, GIVE | {"hp": -14.})], [(0, "sad")], 0)], [Thing("page", "lily:Torso", [(0, {"y": 1.4, "z": .75, "rz": 180, "rx": 0, "s": .78}), (.1, {"rz": 188, "d": .6, "soft": 1})])], [], .6, "petals"))
    out.append(d.shot(s(20, .55), s(21, 0) - .05, d.cam(0, 0, 4.65, 4.9, -6, 0), d.cam(0, 0, 4.7, 4.2, -3, 0), [d.act("lily", 0, 0, -6, [(0, {"hp": -10, "rx": 50}), (.35, {"hp": 0, "hr": 5})], [(0, "sad"), (.45, "teary"), (.95, "soft")], 0)], [], [], .35, "petals"))
    out.append(d.shot(s(21, 0) - .05, s(21, .40), d.cam(0, 0, 4.6, 8.8, 7, 2), d.cam(0, 0, 4.6, 8.0, 4, 2), [d.act("lily", -1.2, 0, 44, [(0, {"rx": 20, "lx": 20, "hp": 2}), (.05, {"rx": 84, "lx": 84, "rz": 15, "lz": -15, "lean": -5}), (.5, {"hy": -26})], [(0, "calm"), (.45, "sad")], 0), d.act("leo", 1.25, .1, -40, [(0, {"rx": 10}), (.35, {"rx": 74, "lx": 74, "rz": 15, "lz": -15, "hp": -8})], [(0, "stunned")], 0)], [Thing("page", "lily:Torso", [(0, {"y": 1.3, "z": .2, "rz": 180, "s": .8}), (.05, {"y": 2.0, "z": .85, "d": .25})])], [], .5, "petals"))
    out.append(d.shot(s(21, .40), s(22, 0) - .05, d.cam(0, 0, 4.6, 5.6, -7, 0), d.cam(0, 0, 4.6, 5.0, -5, 0), [d.act("lily", 0, 0, 20, [(0, {"rx": 10}), (.1, {"lx": 100, "lz": -40, "lo": 30, "hy": -20}), (.9, {"lx": 20, "hy": 0, "hp": -5})], [(0, "calm"), (1.0, "sad")], 0)], [], [], .4, "petals"))
    out.append(d.shot(s(22, 0) - .05, s(23, 0) - .05, d.cam(0, 0, 4.6, 5.4, 5, 0), d.cam(0, 0, 4.65, 4.5, 2, 0), [d.act("leo", 0, 0, -14, [(0, GIVE | {"hp": -8.}), (.15, {"hp": 2, "hr": -7})], [(0, "hopeful")], 0)], [Thing("page", "leo:Torso", [(0, {"y": 1.25, "z": .35, "rz": 180, "s": .74})])], [], .4, "petals"))
    out.append(d.shot(s(23, 0) - .05, s(23, .95), d.cam(0, 0, 4.6, 5.2, -4, 0), d.cam(0, 0, 4.65, 4.2, -1, 0), [d.act("lily", 0, 0, 12, [(0, {"hr": 6}), (.5, {"hr": -5, "hp": -3})], [(0, "happy"), (.75, "soft")], 0)], [], [], .35, "petals"))
    out.append(d.shot(s(23, .95), s(24, 0) - .08, d.cam(0, 0, 4.5, 8.8, 0, 2), d.cam(0, 1, 4.6, 10.0, 0, 2), [d.act("lily", -.9, 0, 0, [(0, {"y": 0, "hp": -12}), (.02, {"y": -1.3, "d": .7, "soft": 1})], [(0, "teary")], 2.2), d.act("leo", 1.2, 3.2, -20, [(0, GIVE | {"hy": 0.}), (.1, {"hp": -6})], [(0, "sad")], 0)], [Thing("page", "leo:Torso", [(0, {"y": 1.25, "z": .35, "rz": 180, "s": .74})])], [], .5, "petals"))
    return out


def letters_at(lines: list[tuple[float, float]]) -> list[float]:
    """When each letter is read out."""
    a, b = lines[28]
    return [a - .04 + i * (b - a + .1) / 5 for i in range(5)]


def cartons(lines: list[tuple[float, float]]) -> list[Shot]:
    """Crying, the brother, and the letters under the milk."""
    s, r = timer(lines), ROOM
    room = Thing("bedroom", "", [(0, {"x": r.base[0], "y": r.base[1], "z": r.base[2]})])
    table = Thing("table", "", [(0, {"x": r.p(0, -2.6, 0)[0], "y": r.p(0, -2.6, 0)[1], "z": r.base[2]})])
    out: list[Shot] = []

    def add(t0: float, t1: float, a: Cam, b: Cam, acts: list[Act], things: list[Thing], shakes: list[tuple[float, float]], stop: float) -> None:
        out.append(r.shot(t0, t1, a, b, acts, [room, *things], shakes, stop, ""))
    hug = SIT | {"rx": 62., "rz": 30., "lx": 62., "lz": -30., "hp": -8.}
    sob: list[Key] = [(0, dict(hug))] + [(.12 + .2 * i, {"sq": -.03 if i % 2 else .02, "d": .14}) for i in range(8)]
    tears = [Thing(n, "lily:Head", [(b, {"x": x, "y": .44, "z": .22, "s": .01, "d": .01}), (b, {"s": 1.3, "d": .1}), (b + .1, {"z": -.3, "d": .6, "soft": 1})]) for n, x, b in (("tear", -.2, .15), ("tear2", .2, .45))]
    pil = Thing("pillow", "lily:Torso", [(0, {"y": .95, "z": .55, "rz": 180, "s": .95})])
    add(s(24, 0) - .08, s(24, .40), r.cam(-2.4, 0, 3.6, 9.4, 32, 9), r.cam(-2.4, 0, 3.7, 7.6, 26, 8), [r.act("lily", -2.4, .75, 12, [(t, k | ({"z": -.25} if t == 0 else {})) for t, k in sob], [(0, "crying")], 0)], [pil, *tears], [], .8)
    # he strolls in, already drinking it
    sip = {"rx": 74., "rz": 30., "lx": 20., "hp": -3.}
    add(s(24, .40), s(24, .74), r.cam(2.9, 0, 4.5, 9.0, -6, 1), r.cam(3.1, 0, 4.6, 7.6, -3, 1), [r.act("shxeesh", 3.2, .2, -8, [(0, {"x": 4.5} | sip), (.01, {"x": 0, "d": .75, "soft": 1})], [(0, "calm")], 2.4)], [Thing("milk", "shxeesh:Torso", [(0, {"x": .1, "y": 1.05, "z": .62, "rz": 180, "s": .78})])], [], .7)
    add(s(24, .74), s(25, 0) - .03, r.cam(0, 0, 4.6, 5.6, 4, 0), r.cam(0, 0, 4.65, 4.3, 1, 0), [r.act("shxeesh", 0, 0, 0, [(0, GIVE | {"rx": 74., "lx": 74.}), (.2, {"hp": 6}), (.5, {"hp": 0})], [(0, "deadpan")], 0)], [Thing("milk", "shxeesh:Torso", [(0, {"y": 1.25, "z": 1.12, "rz": 180, "s": .58}), (.25, {"s": .54}), (.45, {"s": .58})])], [], .35)
    add(s(25, 0) - .03, s(25, .45), r.cam(-1.2, 0, 4.3, 6.6, -6, 1), r.cam(-1.2, 0, 4.5, 5.6, -3, 0), [r.act("lily", -1.2, .2, 24, [(0, {"sq": -.08, "rx": 40, "lx": 40}), (.06, {"sq": .07, "rx": 30, "ro": 40, "lx": 30, "lo": 40, "lean": -6}), (.3, {"sq": 0})], [(0, "stunned"), (.06, "angry")], 0)], [pop_mark("vein", "lily", .1, -.48, 1.1)], [(.06, .16)], .5)
    add(s(25, .45), s(26, 0) - .05, r.cam(0, 0, 4.65, 4.2, 3, 0), r.cam(0, 0, 4.65, 3.3, 0, 0), [r.act("lily", 0, 0, 8, [(0, {"hp": -4}), (.05, {"hp": 6, "sq": .04})], [(0, "shocked"), (.75, "teary")], 0)], [], [(.05, .28)], .4)
    # a letter on the bottom
    look = {"rx": 96., "rz": 18., "lx": 20., "hp": 6.}
    add(s(26, 0) - .05, s(26, .55), r.cam(.4, 0, 4.7, 7.2, -5, 1), r.cam(.4, 0, 4.8, 6.3, -2, 0), [r.act("shxeesh", .4, 0, 0, [(0, sip), (.1, look)], [(0, "calm"), (.3, "stunned")], 0)], [Thing("milk", "shxeesh:Torso", [(0, {"y": 1.05, "z": .6, "rz": 180, "s": .74}), (.1, {"x": .55, "y": 1.35, "z": 2.0, "rx": -60, "s": .74, "d": .3})])], [], .6)
    flip = [(0, {"rx": 20., "rz": 190.}), (.0, {"rx": -90., "rz": 180., "d": .28})]
    add(s(26, .55), s(27, 0) - .22, r.cam(0, 0, 4.6, 5.0, 2, 0), r.cam(0, 0, 4.6, 4.5, 0, 0), [r.act("lily", 0, 0, -10, [(0, {"hp": 0}), (.15, {"hy": 24, "hr": 6})], [(0, "teary"), (.25, "stunned")], 0)], [], [], .35)
    # she turns them over
    grab: list[Key] = [(0, GIVE | {"hp": -6.}), (.1, {"rx": 80, "lx": 80})]
    add(s(27, 0) - .22, s(27, .55), r.cam(4.6, 2.2, 4.9, 7.6, -12, 1), r.cam(4.6, 2.2, 4.9, 6.8, -8, 1), [r.act("lily", 4.4, 1.9, 150, [(0, {"rx": 20, "lx": 20}), (.12, {"rx": 100, "lx": 100}), (.55, {"yaw": -140, "rx": 62, "lx": 62, "d": .3})], [(0, "stunned")], 0)], [Thing("letI", "lily:Torso", [(.15, {"y": 1.3, "z": .9, "rz": 180, "s": .8, "d": .01})])], [], .7)
    frantic: list[Key] = [(0, {"rx": 60, "lx": 60, "hp": -10})] + [(.02 + .13 * i, {"rx": 120 if i % 2 else 40, "lx": 40 if i % 2 else 120, "side": 6 * (-1) ** i, "d": .12}) for i in range(10)]
    toss = [Thing("let" + c, "", [(0, {"x": r.p(x, -1.2, 0)[0], "y": r.p(x, -1.2, 0)[1], "z": r.base[2] + 3.0, "s": .8, "rz": 20 * x}), (.04 + .1 * i, {"x": r.p(x * 1.7, -1.6, 0)[0], "z": r.base[2] + 6.2, "rx": -150, "ry": 60 * x, "d": .35, "soft": 1}), (.42 + .1 * i, {"z": r.base[2] + 1.0, "rx": -400, "d": .4, "soft": 1})]) for i, (c, x) in enumerate(zip("TSYO", (-1.3, 1.2, -2., 1.9)))]
    add(s(27, .55), letters_at(lines)[0], r.cam(0, 0, 4.6, 9.4, 4, 3), r.cam(0, 0, 4.6, 8.4, 1, 3), [r.act("lily", 0, 0, 0, frantic, [(0, "panic")], 0)], toss, [(.1, .08), (.4, .08)], .7)
    # I. T. S. Y. O.
    for i, (c, t) in enumerate(zip("ITSYO", letters_at(lines))):
        end = letters_at(lines)[i + 1] if i < 4 else s(29, 0) - .05
        side = 1 if i % 2 else -1
        x, y, z = r.p(0, -1.2, 3.62)
        add(t, end, r.cam(0, -1.2, 4.3, 5.2, 4 * side, 0), r.cam(0, -1.2, 4.25, 4.5, 1 * side, 0), [r.act("lily", 0, .4, 0, [(0, {"rx": 70, "rz": 6, "lx": 70, "lz": -6, "hp": -5})], [(0, "stunned")], 0)], [Thing("let" + c, "", [(0, {"x": x, "y": y, "z": z, "rx": -20, "rz": 25 * side, "s": .92}), (.0, {"rx": -90, "rz": 4 * side, "d": .16})])], [(.12, .05)], .5)
    # it's yo
    row = [Thing("let" + c, "", [(0, {"x": r.p((i - 2.5) * .60, -2.9, 0)[0], "y": r.p(0, -2.9, 0)[1], "z": r.base[2] + 1.6 + .26, "rx": -90, "s": .56})]) for i, c in enumerate("ITSYO")]
    add(s(29, 0) - .05, s(29, .48), r.cam(-.3, -1.5, 3.5, 11.4, 5, 4), r.cam(-.3, -1.5, 3.5, 10.4, 2, 4), [r.act("lily", 0, 0, 0, [(0, {"rx": 40, "lx": 40, "hp": -12}), (.3, {"hr": 10})], [(0, "stunned")], 0)], [table, *row], [], 1.)
    add(s(29, .48), s(30, 0) - .24, r.cam(0, 0, 4.6, 5.8, -4, 0), r.cam(0, 0, 4.6, 4.8, -1, 0), [r.act("lily", 0, 0, 10, [(0, {"rx": 30, "lx": 30}), (.05, {"rx": 70, "ro": 55, "lx": 70, "lo": 55, "sq": .06, "hr": -8}), (.3, {"sq": 0})], [(0, "rant")], 0)], [], [(.05, .10)], .4)
    # U
    add(s(30, 0) - .24, s(30, .62), r.cam(0, -.4, 4.5, 7.6, 3, 0), r.cam(0, -1.0, 4.4, 5.4, 0, 0), [r.act("shxeesh", 0, .6, 0, [(0, {"rx": 20}), (.05, {"rx": 92, "rz": 8, "lx": 92, "lz": -8, "d": .2})], [(0, "deadpan")], 0)], [Thing("letU", "shxeesh:Torso", [(0, {"y": 1.1, "z": .2, "rz": 180, "rx": -20, "s": .8}), (.05, {"y": 2.0, "z": 1.15, "rx": -90, "s": .95, "d": .25})])], [(.26, .22)], .6)
    full = [*row, Thing("letU", "", [(0, {"x": r.p(2.5 * .60, -2.9, 0)[0] + 1.8, "y": r.p(0, -2.9, 0)[1], "z": r.base[2] + 2.6, "rx": -90, "s": .56}), (.02, {"x": r.p(2.5 * .60, 0, 0)[0], "z": r.base[2] + 1.86, "d": .22})])]
    add(s(30, .62), s(31, 0) - .10, r.cam(0, -1.5, 3.5, 11.8, -2, 4), r.cam(0, -1.5, 3.5, 10.9, 0, 4), [r.act("lily", 0, 0, 0, [(0, {"rx": 40, "lx": 40, "hp": -14}), (.35, {"ro": 30, "lo": 30, "hp": 0, "d": .25})], [(0, "stunned"), (.3, "shocked"), (.7, "hopeful")], 0)], [table, *full, *sparkles(.5, "lily")], [(.2, .10)], 1.)
    return out


def bridge(lines: list[tuple[float, float]]) -> list[Shot]:
    """Barefoot across town, the confession, and back to the first picture."""
    s, n, b = timer(lines), NIGHT, BRIDGE
    out: list[Shot] = []
    dash: list[Key] = [(0, {"lean": -14, "hp": 6, "rx": 20, "lx": 20})]

    def run(t: float, far: float, d: float) -> list[Key]:
        return [(0, {"lean": -14, "hp": 6, "y": far}), (.001, {"y": far - 11. * d, "d": d * 2, "soft": 1})]
    d1, d2, d3 = s(31, .32) - s(31, 0) + .10, s(31, .60) - s(31, .32), s(32, 0) - .05 - s(31, .60)
    out.append(n.shot(s(31, 0) - .10, s(31, .32), n.cam(0, 9, 4.3, 9.6, 6, 2), n.cam(0, 9 - 5.5 * d1, 4.4, 8.0, 3, 1), [n.act("lily", 0, 9, 0, run(0, 0, d1), [(0, "panic")], 4.4)], [], [(.1 + .11 * i, .03) for i in range(8)], .7, "petals"))
    out.append(n.shot(s(31, .32), s(31, .60), n.cam(0, 0, 4.2, 8.4, 34, 1), n.cam(0, -5.5 * d2, 4.2, 7.4, 30, 1), [n.act("lily", 0, 0, 0, run(0, 0, d2), [(0, "squeeze")], 4.4)], [], [(.1 + .11 * i, .03) for i in range(7)], .8, "petals"))
    shoe = n.p(0, -3.0, 0)
    out.append(n.shot(s(31, .60), s(32, 0) - .05, n.cam(.2, -3.0, 2.1, 9.0, -8, 8), n.cam(.2, -3.0, 2.0, 8.0, -4, 7), [n.act("lily", 1.1, 1.5, 180, [(0, {"lean": -12, "y": 0}), (.001, {"y": 9. * d3, "d": d3 * 2, "soft": 1})], [(0, "panic")], 4.4)], [Thing("shoes", "", [(0, {"x": shoe[0], "y": shoe[1], "z": shoe[2], "s": 1.0})]), *dust(n.p(.9, -.5, 0), .05)], [], .9, "petals"))
    # two hours late
    pant: list[Key] = [(0, {"lean": -10, "hp": -8, "rx": 24, "lx": 24})] + [(.1 + .24 * i, {"sq": -.03 if i % 2 else .03, "d": .2}) for i in range(8)]
    wait = POCKETS | {"lean": 0.}
    out.append(b.shot(s(32, 0) - .05, s(32, .60), b.cam(0, 0, 4.1, 11.4, -8, 3), b.cam(0, 0, 4.3, 9.8, -4, 2), [b.act("leo", 1.35, 0, -36, [(0, dict(wait)), (.3, {"hr": -6})], [(0, "calm")], 0), b.act("lily", -1.35, 0, 36, [(0, {"x": -2.0 * math.cos(math.radians(b.az)), "y": -2.0 * math.sin(math.radians(b.az)), "lean": -10}), (.01, {"x": 0, "y": 0, "d": .4, "soft": 1}), *pant[1:]], [(0, "panic")], 3.)], [], [], .8, "petals"))
    out.append(b.shot(s(32, .60), s(33, 0) - .05, b.cam(0, 0, 4.6, 5.2, 5, 0), b.cam(0, 0, 4.6, 4.7, 3, 0), [b.act("leo", 0, 0, -14, [(0, dict(wait)), (.1, {"hr": 6})], [(0, "deadpan"), (.3, "soft")], 0)], [], [], .4, "petals"))
    out.append(b.shot(s(33, 0) - .05, s(33, .98), b.cam(0, 0, 4.5, 6.6, -6, 1), b.cam(0, 0, 4.6, 5.0, -3, 0), [b.act("lily", 0, 0, 14, [(0, {"rx": 20}), (.05, {"rx": 66, "rz": -18, "sq": .06, "lean": -5}), (.45, {"rx": 48, "sq": 0}), (.6, {"rx": 70, "sq": .04}), (.8, {"sq": 0})], [(0, "rant")], 0)], [pop_mark("vein", "lily", .15, -.48, 1.1)], [(.05, .10), (.6, .08)], .5, "petals"))
    # if I passed, you'd stop coming
    out.append(b.shot(s(33, .98), s(34, .48), b.cam(0, 0, 4.6, 5.6, 6, 0), b.cam(0, 0, 4.6, 5.0, 4, 0), [b.act("leo", 0, 0, -10, [(0, dict(wait) | {"hp": -6.}), (.4, {"hy": 14, "hp": -8})], [(0, "sad")], 0)], [], [], .4, "petals"))
    out.append(b.shot(s(34, .48), s(34, 1) + .12, b.cam(0, 0, 4.65, 4.7, -3, 0), b.cam(0, 0, 4.7, 3.7, 0, 0), [b.act("leo", 0, 0, -6, [(0, {"hp": -8, "hy": 12}), (.12, {"hp": 2, "hy": 0, "d": .5, "soft": 1})], [(0, "sad"), (.25, "hopeful")], 0)], [], [], .3, "petals"))
    out.append(b.shot(s(34, 1) + .12, s(35, .05), b.cam(0, 0, 4.65, 4.5, 4, 0), b.cam(0, 0, 4.65, 3.8, 1, 0), [b.act("lily", 0, 0, 8, [(0, {"hp": 0}), (.2, {"hr": 6})], [(0, "stunned"), (.3, "teary")], 0)], [], [], .3, "petals"))
    out.append(b.shot(s(35, .05), s(36, 0) - .06, b.cam(0, 0, 4.5, 8.6, 7, 1), b.cam(0, 0, 4.6, 7.2, 3, 1), [b.act("lily", -1.0, 0, 46, [(0, {"rx": 10, "lx": 10}), (.15, {"lean": -4, "hp": 4})], [(0, "teary"), (.5, "shy")], 0), b.act("leo", 1.05, 0, -46, [(0, dict(wait)), (.5, {"hp": 4, "sq": .03})], [(0, "stunned")], 0)], [], [], .6, "petals"))
    # the real confession
    out.append(b.shot(s(36, 0) - .06, s(36, .20), b.cam(0, 0, 4.6, 5.4, -5, 0), b.cam(0, 0, 4.6, 5.0, -3, 0), [b.act("leo", 0, 0, -10, [(0, {"rx": 20}), (.05, {"rx": 86, "rz": 20})], [(0, "soft")], 0)], [], [], .4, "petals"))
    out.append(b.shot(s(36, .20), s(36, .44), b.cam(0, 0, 4.6, 5.0, 5, 0), b.cam(0, 0, 4.6, 4.5, 3, 0), [b.act("lily", 0, 0, 12, [(0, {"hr": 0}), (.25, {"hy": -16, "hr": 7})], [(0, "stunned"), (.3, "fume")], 0)], [], [], .35, "petals"))
    out.append(b.shot(s(36, .44), s(36, .74), b.cam(0, 0, 4.5, 8.2, -7, 1), b.cam(0, 0, 4.6, 7.0, -4, 1), [b.act("leo", .95, 0, -44, [(0, {"rx": 50}), (.1, {"rx": 66, "rz": -10, "ro": 12}), (.6, {"rx": 40, "ro": 6, "rz": 0})], [(0, "happy")], 0), b.act("lily", -.95, 0, 44, [(0, {"rx": 20, "lx": 20}), (.6, {"rx": 30, "lx": 30})], [(0, "fume"), (.5, "stunned")], 0)], [], [], .5, "petals"))
    out.append(b.shot(s(36, .74), s(36, 1) + .16, b.cam(0, 0, 4.65, 4.6, 2, 0), b.cam(0, 0, 4.7, 3.5, 0, 0), [b.act("leo", 0, 0, -4, [(0, {"hp": 0}), (.3, {"hr": -5, "hp": 3, "d": .5, "soft": 1})], [(0, "soft"), (.35, "hopeful")], 0)], sparkles(.35, "leo"), [], .3, "petals"))
    out.append(b.shot(s(36, 1) + .16, s(37, 0) - .05, b.cam(0, 0, 4.65, 4.3, -3, 0), b.cam(0, 0, 4.65, 3.7, -1, 0), [b.act("lily", 0, 0, 4, [(0, {"rx": 12, "lx": 12})], [(0, "teary")], 0)], sparkles(.05, "lily"), [], .3, "petals"))
    out.append(b.shot(s(37, 0) - .05, s(38, 0) - .05, b.cam(0, 0, 4.6, 5.8, 5, 0), b.cam(0, 0, 4.6, 5.1, 3, 0), [b.act("lily", 0, 0, 10, [(0, {"rx": -6, "ro": 20, "lx": -6, "lo": 20}), (.3, {"hr": -9, "hp": 5})], [(0, "deadpan"), (.45, "smug")], 0)], [], [], .4, "petals"))
    out.append(b.shot(s(38, 0) - .05, s(39, 0) - .05, b.cam(0, 0, 4.5, 6.6, -4, 0), b.cam(0, 0, 4.6, 4.6, -1, 0), [b.act("leo", 0, 0, -10, [(0, {"rx": 20, "lx": 20}), (.05, {"rx": 60, "ro": 62, "lx": 60, "lo": 62, "sq": .08, "lean": 6}), (.3, {"sq": 0})], [(0, "shocked")], 0)], [Thing("bang", "leo:Head", [(.06, {"x": .62, "y": .4, "z": 1.5, "s": .01, "d": .01}), (.06, {"s": .9})], True)], [(.05, .20)], .5, "petals"))
    out.append(b.shot(s(39, 0) - .05, s(40, 0) - .10, b.cam(0, 0, 4.5, 8.0, 6, 1), b.cam(0, 0, 4.6, 7.0, 3, 1), [b.act("lily", -.85, 0, 40, [(0, {"rx": 20}), (.1, {"rx": 96, "rz": -18}), (.7, {"rx": 30, "hr": 9, "lean": -4})], [(0, "smug"), (.9, "happy")], 0), b.act("leo", .95, 0, -40, [(0, {"rx": 40, "lx": 40}), (.5, {"rx": 0, "lx": 0, "hp": 5})], [(0, "stunned"), (.55, "happy")], 0)], sparkles(.8, "leo"), [], .6, "petals"))
    # every single Friday: back to the street, and into the first picture
    m, mid, end = Spot(STREET, 0., "day", -48.), s(40, .55), lines[40][1] + LINES[40].pause
    out.append(m.shot(s(40, 0) - .10, mid, m.cam(0, 0, 4.6, 9.6, -9, 2), m.cam(0, 0, 4.6, 8.6, -5, 2), [m.act("lily", -1.2, 0, 36, [(0, {"rx": 20, "lx": 20}), (.1, {"lx": 110, "lz": 8}), (.5, {"lx": 86, "lz": 22})], [(0, "smug"), (.5, "happy")], 0), m.act("leo", 1.2, .1, -34, [(0, {"rx": 84, "rz": 32, "lx": 84, "lz": -32, "hp": 4}), (.5, {"hr": 7})], [(0, "happy")], 0)], [], [], .6, "petals"))
    out.append(m.shot(mid, end, Cam(by(STREET, 0, 0, 4.4), 8.0, 5, 3), Cam(by(STREET, 0, 0, 4.4), 7.4, 3, 3), [Act("leo", STREET, 180, [(0, {"rx": -20, "lx": -20, "hr": 6}), (.15, {"rx": 20, "lx": 20, "rz": 15, "lz": -15, "hp": -4, "hr": 0, "d": .3, "soft": 1})], [(0, "soft"), (.3, "shy")])], [Thing("milk", "leo:Torso", [(.15, {"y": .8, "z": -1.2, "rz": 180, "s": .9, "d": .01}), (.15, {"z": -.2, "d": .3, "soft": 1})])], [], .35, "petals"))
    return out


def whips(lines: list[tuple[float, float]]) -> list[tuple[float, str]]:
    """The few cuts that are more than a cut; the rest are clean, as in the reference."""
    sh, s = [q.t0 for q in shots(lines)], timer(lines)
    return [(sh[4], "zoom"), (sh[11], "zoom"), (splash_at(lines) + .32, "splash"), (s(9, 0) - .05, "pass"), (s(13, 0) - .05, "pass"), (s(19, 0) - .10, "flash"), (s(24, 0) - .08, "flash"), (s(25, .45), "zoom"), (s(31, 0) - .10, "whip"), (s(38, 0) - .05, "zoom"), (s(40, 0) - .10, "flash")]


def memories(lines: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """The stairs, and the card game he remembers."""
    sh, s = shots(lines), timer(lines)
    return [(sh[6].t0, sh[7].t1), (round(s(14, .28), 3), round(s(14, .62), 3))]


def impacts(lines: list[tuple[float, float]]) -> list[dict[str, float | str]]:
    """The two anime impact frames: LEO, and the last letter."""
    s = timer(lines)
    return [{"kind": "impact_frame", "t0": round(s(25, .45) + .06, 3), "dur": .15, "cx": .5, "cy": .4, "style": "pink"},
            {"kind": "impact_frame", "t0": round(s(30, 0) + .04, 3), "dur": .17, "cx": .5, "cy": .45, "style": "pink"}]
