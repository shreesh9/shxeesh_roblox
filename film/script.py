"""The words of an episode: who says what and how, and the shots that go with it."""
from dataclasses import dataclass, field

Vec = tuple[float, float, float]
Key = tuple[float, dict[str, float]]


@dataclass(frozen=True)
class Line:
    who: str
    say: str                       # what the voice reads
    show: str                      # what the captions write, same number of words unless joined with _
    speed: float
    pitch: float                   # semitones
    gain: float
    pause: float                   # seconds of room after it
    tint: str                      # caption colour; narration is white, people speaking have their own


@dataclass(frozen=True)
class Cam:
    target: Vec
    dist: float
    az: float
    el: float
    lens: float = 50.
    roll: float = 0.


@dataclass(frozen=True)
class Act:
    who: str
    at: Vec
    yaw: float
    keys: list[Key]
    looks: list[tuple[float, str]]
    count: list[tuple[float, str]] = field(default_factory=list)      # "" hides it
    walk: float = 0.
    wears: tuple[str, ...] = ()
    lift: float = 0.               # extra height for the counter


@dataclass(frozen=True)
class Thing:
    """A prop; with a parent like "mia:Right Arm" its keys are measured from that joint."""
    name: str
    parent: str
    keys: list[Key]                # x y z rx ry rz s
    face_cam: bool = False


@dataclass(frozen=True)
class Shot:
    t0: float
    t1: float
    sky: str
    sun: float
    a: Cam
    b: Cam
    acts: list[Act]
    things: list[Thing] = field(default_factory=list)
    air: str = "petals"            # petals, rain, ""
    shakes: list[tuple[float, float]] = field(default_factory=list)
    stop: float = .35
    snap: bool = False             # camera move with a pop instead of a glide
