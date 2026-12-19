from __future__ import annotations

import dataclasses
import functools
import pathlib
import struct
import subprocess
import tempfile
import threading
import zlib
from typing import TYPE_CHECKING

from firebreak.plugin import Feature
from firebreak.reach.host import adb_shell, run
from firebreak.ui import PROGRESS, SESSION

if TYPE_CHECKING:
    from firebreak.plugin import Device

BUTTONS = "/dev/input/event4"
CAPPED = 90
COUNTDOWN_POSITIONS = 200
COVERED = "screen-covered"
DELTA = struct.Struct("<HI")
DEVICES = pathlib.Path(__file__).parents[1] / "devices"
EVENT = struct.Struct("<qqHHi")
FLOOD = 512
KEYFRAMES = 50
POSITIONS = 500
REMOTE = "/tmp/firebreak-screen"  # ruff: ignore[hardcoded-temp-file]
FRAMES = f"{REMOTE}/frames"
HALT = (
    f"[ -e {REMOTE}/target ] && echo stop > {REMOTE}/target; n=0;"
    f" while [ -e {REMOTE}/target ] && [ ! -e {REMOTE}/done ] && [ $n -lt 30 ]; do"
    f" sleep 0.1; n=$((n + 1)); done;"
    f" [ -e {REMOTE}/done ] || kill $(cat {REMOTE}/pid 2>/dev/null) 2>/dev/null;"
    f" rm -f {REMOTE}/done {REMOTE}/pid"
)
LIVE = (
    f'[ "$(cat {REMOTE}/frame 2>/dev/null)" = running ]'
    f" && kill -0 $(cat {REMOTE}/pid 2>/dev/null) 2>/dev/null"
    f' && [ "$(cat {REMOTE}/target)" != stop ] && echo {COVERED}'
)
ROW = 480 * 4
LOOP = f"""cur=0
last=
was=0
start=0
echo $$ > {REMOTE}/pid
echo $frame > {REMOTE}/frame
now() {{
    read up rest < /proc/uptime
    echo $((${{up%.*}} * 100 + 1${{up#*.}} - 100))
}}
while [ -e {REMOTE}/target ]; do
    t=$(cat {REMOTE}/target 2>/dev/null)
    [ "$t" = stop ] && break
    if [ "$t" != "$last" ]; then
        last=$t
        start=$(now)
    fi
    set -- $t
    a=${{1:-0}}
    b=${{2:-0}}
    n=${{3:-0}}
    c=${{4:-{CAPPED}}}
    if [ $a -lt $was ]; then
        dd if={FRAMES}/$frame/base of=/dev/graphics/fb0 bs={ROW} 2>/dev/null
        cur=0
    fi
    was=$a
    goal=$a
    if [ "$n" -gt 0 ] && [ "$b" -gt "$a" ]; then
        el=$(($(now) - start))
        [ $el -gt $n ] && el=$n
        goal=$((a + (b - a) * el / n * c / 100))
    fi
    if [ $((goal - cur)) -gt {KEYFRAMES} ]; then
        cur=$((goal / {KEYFRAMES} * {KEYFRAMES}))
        k={FRAMES}/$frame/k/$(printf %04d $cur)
        dd if=$k of=/dev/graphics/fb0 bs={ROW} 2>/dev/null
    fi
    if [ $cur -lt $goal ]; then
        step=$(((goal - cur + 9) / 10))
        while [ $step -gt 0 ]; do
            cur=$((cur + 1))
            for f in {FRAMES}/$frame/d/$(printf %04d $cur).*; do
                [ -e "$f" ] || continue
                dd if=$f of=/dev/graphics/fb0 bs={ROW} seek=${{f##*.}} 2>/dev/null
            done
            step=$((step - 1))
        done
    else
        sleep 0.05
    fi
done
touch {REMOTE}/done 2>/dev/null
"""
SIZE = 480
STARTED = "screen-started"
BLANKED = (
    "kill -STOP $(pidof recovery)"
    f" && dd if={REMOTE}/base of=/dev/graphics/fb0 bs={ROW} 2>/dev/null"
    " && echo 0,0 > /sys/class/graphics/fb0/pan"
    f" && echo {STARTED}"
)
START = (
    "kill -STOP $(pidof recovery)"
    f" && dd if={FRAMES}/{{name}}/base of=/dev/graphics/fb0 bs={ROW} 2>/dev/null"
    " && echo 0,0 > /sys/class/graphics/fb0/pan"
    f" && echo '{{target}}' > {REMOTE}/target"
    f" && (frame={{name}} nohup sh {FRAMES}/loop.sh </dev/null >/dev/null 2>&1 &)"
    f" && echo {STARTED}"
)
TIMEOUT = 20
TOUCHED = "screen-touched"
TOUCHSCREEN = "/dev/input/event5"
RELEASE = (
    f"[ -d {REMOTE} ] || exit 0; {HALT};"
    f" dd if={REMOTE}/flood-touch of={TOUCHSCREEN} bs=4080 2>/dev/null;"
    f" dd if={REMOTE}/flood-buttons of={BUTTONS} bs=4080 2>/dev/null;"
    " kill -CONT $(pidof recovery);"
    f" twrp print ' ' >/dev/null; rm -rf {REMOTE}"
)
WATCH = (
    "for e in {buttons} {touchscreen}; do"
    " (exec </dev/null >/dev/null 2>&1; getevent -c 1 $e && touch {remote}/touched) &"
    " done; n=0; while [ ! -e {remote}/touched ] && [ $n -lt {ticks} ]; do"
    " sleep 0.1; n=$((n + 1)); done; [ -e {remote}/touched ] && echo {touched}"
)


@dataclasses.dataclass
class Ring:
    covered: bool = False
    done: int = 0
    first: int = 0
    reached: int = 0
    seconds: int = 0
    steps: int = 0


RING = Ring()


def advance(*, estimate: int) -> None:
    scale = RING.seconds or 1
    step = PROGRESS.step
    weighed = RING.first <= step < RING.first + RING.steps
    before = (
        (RING.first - 1) * scale + RING.steps * RING.done
        if weighed
        else (step - 1) * scale
    )
    if weighed:
        RING.done = min(RING.seconds, RING.done + estimate)
    after = (
        (RING.first - 1) * scale + RING.steps * RING.done if weighed else step * scale
    )
    start, end = (position(units=units) for units in (before, after))
    RING.reached = start
    told(command=f"echo {start} {end} {estimate * 100} {CAPPED} > {REMOTE}/target")


def countdown(*, seconds: int) -> threading.Event:
    touched = threading.Event()
    if SESSION.screen is None or seconds <= 0:
        return touched
    told(command=f"{HALT}; rm -f {REMOTE}/touched")
    if not drawn(
        name="starting", target=f"0 {COUNTDOWN_POSITIONS} {seconds * 100} 100"
    ):
        return touched

    def watched() -> None:
        if told(
            command=WATCH.format(
                buttons=BUTTONS,
                remote=REMOTE,
                ticks=seconds * 10,
                touched=TOUCHED,
                touchscreen=TOUCHSCREEN,
            ),
            timeout=seconds + TIMEOUT,
        ).endswith(TOUCHED):
            touched.set()

    threading.Thread(daemon=True, target=watched).start()
    return touched


def cover(*, device: Device) -> None:
    if Feature.SCREEN not in device.features:
        return
    if told(command=LIVE).endswith(COVERED):
        RING.covered = True
        SESSION.screen = advance
        return
    with tempfile.TemporaryDirectory() as folder:
        local = pathlib.Path(folder)
        blank = local / "blank"
        blank.mkdir()
        (blank / "base").write_bytes(frames(name="running")[0])
        (blank / "flood-buttons").write_bytes(
            flooded(events=((1, 114, 1), (0, 0, 0), (1, 114, 0), (0, 0, 0)))
        )
        (blank / "flood-touch").write_bytes(
            flooded(events=((3, 0x35, 1), (0, 0, 0), (3, 0x35, 2), (0, 0, 0)))
        )
        told(command=f"{HALT}; rm -rf {REMOTE}")
        if not pushed(local=blank, remote=REMOTE):
            return
        RING.covered = True
        SESSION.screen = advance
        if not told(command=BLANKED).endswith(STARTED):
            release()
            return
        rest = local / "frames"
        for name in ("running", "starting"):
            base, deltas = frames(name=name)
            (rest / name / "d").mkdir(parents=True)
            (rest / name / "k").mkdir()
            (rest / name / "base").write_bytes(base)
            whole = bytearray(base)
            for step, (row, data) in enumerate(deltas, start=1):
                (rest / name / "d" / f"{step:04d}.{row}").write_bytes(data)
                whole[row * ROW : row * ROW + len(data)] = data
                if step % KEYFRAMES == 0:
                    (rest / name / "k" / f"{step:04d}").write_bytes(whole)
        (rest / "loop.sh").write_text(LOOP)
        if not pushed(local=rest, remote=FRAMES):
            release()
            return
    if not drawn(name="running", target=f"{RING.reached} {RING.reached} 0"):
        release()


def drawn(*, name: str, target: str) -> bool:
    return told(command=START.format(name=name, target=target)).endswith(STARTED)


def flooded(*, events: tuple[tuple[int, int, int], ...]) -> bytes:
    return b"".join(
        EVENT.pack(0, 0, kind, code, value)
        for index in range(FLOOD)
        for kind, code, value in events[index % 2 * 2 : index % 2 * 2 + 2]
    )


def forget(*, left: bool) -> None:
    SESSION.screen = None
    if left:
        RING.covered = False


@functools.cache
def frames(*, name: str) -> tuple[bytes, tuple[tuple[int, bytes], ...]]:
    data = zlib.decompress((DEVICES / f"rook-screen-{name}.z").read_bytes())
    at = SIZE * ROW
    deltas = []
    while at < len(data):
        row, length = DELTA.unpack_from(data, at)
        at += DELTA.size
        deltas.append((row, data[at : at + length]))
        at += length
    return data[: SIZE * ROW], tuple(deltas)


def position(*, units: int) -> int:
    if not PROGRESS.steps:
        return RING.reached
    return min(POSITIONS, POSITIONS * units // (PROGRESS.steps * (RING.seconds or 1)))


def pushed(*, local: pathlib.Path, remote: str) -> bool:
    try:
        return (
            run(arguments=["adb", "push", local, remote], timeout=120).returncode == 0
        )
    except subprocess.TimeoutExpired:
        return False


def release() -> None:
    if not RING.covered:
        return
    RING.covered = False
    SESSION.screen = None
    told(command=RELEASE)


def resume() -> None:
    if SESSION.screen is None:
        return
    told(command=HALT)
    if not drawn(name="running", target=f"{RING.reached} {RING.reached} 0"):
        release()


def tapped() -> bool:
    if SESSION.screen is None:
        return False
    return told(command=f"[ -e {REMOTE}/touched ] && echo {TOUCHED}").endswith(TOUCHED)


def told(*, command: str, timeout: float = TIMEOUT) -> str:
    try:
        return adb_shell(command=command, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return ""


def weigh(*, seconds: int, steps: int) -> None:
    RING.done, RING.first, RING.seconds, RING.steps = (
        0,
        PROGRESS.step + 1,
        seconds,
        steps,
    )
