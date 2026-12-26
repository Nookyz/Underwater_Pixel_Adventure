"""Builds every pufferfish asset.   python tools/pufferfish/build.py   (needs pillow, numpy)

Add --concept to redraw the concept sheet as well. Name animations to draw only those;
the Godot resource is left alone then."""

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from rig import PALETTE, RGB, SIZE, render

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/characters/pufferfish"
RES = "res://assets/characters/pufferfish"
TAU = math.tau
GAME_SCALE = 0.75  # size in art pixels relative to the concept art
BLOCK = 3  # screen pixels per art pixel, the same as in the locations
CONCEPT_SIZE = 128  # the approved concept sheet is drawn at this frame size


DEPTH_FRAMES = 48
DEPTH_COLUMNS = 8
FAR_SIZE = 1 / 3  # size in the last depth frame
DEPTH_ANIMS = {  # name: yaw while far away; negative turns the back to the viewer
    "swim_away": -50,
    "swim_closer": 52,
}


def depth_frame(yaw, i):
    """Frame i of a way into the distance: each one a bit smaller, drawn anew."""
    turned = min(i / 11, 1)
    turned = turned * turned * (3 - 2 * turned)
    a = math.tau * i / 16
    size = 1 - (1 - FAR_SIZE) * i / (DEPTH_FRAMES - 1)
    pose = dict(yaw=30 + (yaw - 30) * turned, tail=11 * math.sin(a), tail_curl=8 * math.cos(a),
                flap=math.sin(a + 1.6), fan=math.sin(a), squash=0.5 * math.cos(a), gaze=(0.6, 0))
    return game_frame(pose, GAME_SCALE * size)


def game_frame(pose, scale=GAME_SCALE):
    """Drawn small, then enlarged so that every art pixel is a clean block."""
    n = SIZE // BLOCK
    m = (SIZE - n) // 2
    small = render(scale=scale, **pose).crop((m, m, m + n, m + n))
    return small.resize((SIZE, SIZE), Image.Resampling.NEAREST)


def concept_frame(pose):
    m = (SIZE - CONCEPT_SIZE) // 2
    return render(**pose).crop((m, m, m + CONCEPT_SIZE, m + CONCEPT_SIZE))
sin, cos = math.sin, math.cos


def idle():
    lids = [0, 0, 0, 0.45, 1, 0.3]
    for i in range(6):
        a = TAU * i / 6
        yield dict(
            dy=-round(2 * sin(a + TAU / 12)),
            squash=0.9 * sin(a),
            tail=5 * sin(a),
            tail_curl=3 * cos(a),
            flap=0.65 * sin(a + 0.8),
            fan=0.7 * sin(a),
            lid=lids[i],
        )


def swim():
    for i in range(8):
        a = TAU * i / 8
        yield dict(
            yaw=30 + 5 * sin(a - 0.9),
            pitch=3 * sin(a + 0.5),
            dy=-round(1.6 * sin(a)),
            tail=11 * sin(a),
            tail_curl=8 * cos(a),
            flap=sin(a + 1.6),
            fan=sin(a),
            squash=0.5 * cos(a),
            gaze=(0.6, 0),
        )


def turn():
    for yaw, tail, lid, dy, flap in (
        (51, 6, 0, 0, 0.3),
        (77, 8, 0, -1, 0.7),
        (103, -8, 0, -1, 0.7),
        (129, -5, 0, 0, 0.3),
    ):
        yield dict(yaw=yaw, tail=tail, lid=lid, dy=dy, flap=flap)


def inflate():
    yield dict(
        squash=-1.6, dy=1, pitch=3, mouth="gulp", pupil=0.9, flap=-0.5, gaze=(0, 0.3)
    )
    yield dict(inflate=0.36, mouth="puff", pupil=0.8, flap=0.2, tail=3)
    yield dict(inflate=0.74, mouth="puff", pupil=0.66, flap=0.7, tail=-3)
    yield dict(inflate=1.0, mouth="puff", pupil=0.55, flap=1)
    yield dict(inflate=0.45, mouth="gulp", pupil=0.8, flap=0.4, tail=4)
    yield dict(mouth="relief", lid=1, flap=-0.3, tail=-2, squash=-0.5)


def interact():
    """Leans back, darts at the object, then settles with a happy squint."""
    yield dict(dx=-2, pitch=5, tail=-5, flap=-0.5, gaze=(0.6, -0.2))
    yield dict(dx=3, pitch=-5, tail=9, tail_curl=-5, flap=0.6, mouth="gulp", gaze=(0.8, -0.5))
    yield dict(dx=7, dy=2, pitch=-9, tail=-9, tail_curl=6, flap=1, mouth="gulp", gaze=(0.8, -0.6))
    yield dict(dx=5, dy=1, pitch=-4, tail=5, flap=0.3, lid=0.4)
    yield dict(dx=2, dy=-2, pitch=5, tail=-6, flap=0.8, lid=1, squash=0.8)
    yield dict(dy=-1, pitch=2, tail=3, flap=0.2, lid=0.3)


def doze():
    """The lids drop, he catches himself once, then sinks into sleep."""
    for lid, pitch, dy, flap in ((0.35, 0, 0, 0.1), (0.7, -2, 1, -0.1), (0.3, 1, 0, 0.1), (0.75, -2, 1, -0.2), (1, -4, 2, -0.4)):
        yield dict(lid=lid, pitch=pitch, dy=dy, flap=flap, gaze=(0.3, -0.5), tail=-dy)


def sleep():
    """One slow breath, nose down, fins hanging."""
    for i in range(8):
        a = TAU * i / 8
        yield dict(lid=1, pitch=-4, dy=2 - round(1.4 * sin(a)), squash=1.3 * sin(a), flap=-0.4 + 0.15 * sin(a - 0.6),
                   tail=2 * sin(a), tail_curl=2 * cos(a), fan=0.4 * sin(a))


def wake():
    """A start, wide eyes, a blink, and he is himself again."""
    yield dict(dy=-2, pitch=3, inflate=0.22, mouth="gulp", pupil=0.7, flap=0.8, tail=4)
    yield dict(dy=-1, pitch=1, inflate=0.12, mouth="gulp", pupil=0.85, flap=0.4, tail=-3)
    yield dict(lid=1, squash=-0.4, flap=0.1)
    yield dict(lid=0.3, flap=0.2)


def refuse():
    """Draws back from the touch and shakes the head: this does not fit."""
    yield dict(dx=4, dy=1, yaw=42, lid=0.5, mouth="relief", flap=0.2, tail=4)
    for dx, yaw, tail, flap in ((1, 68, -6, 0.5), (0, 38, 0, 0.1), (0, 4, 6, -0.3), (0, 36, 0, 0.1), (0, 64, -6, 0.5), (0, 36, 0, 0.1), (0, 10, 4, -0.2)):
        yield dict(dx=dx, yaw=yaw, lid=1, mouth="relief", tail=tail, flap=flap)
    yield dict(yaw=30, lid=0.4, mouth="relief", flap=0.1)


ANIMS = {  # name: (poses, frame durations in ms, loop, note)
    "idle": (
        idle,
        [170, 170, 170, 110, 110, 140],
        True,
        "Gentle bob with one blink per loop.",
    ),
    "swim": (swim, [90] * 8, True, "One full tail beat per loop."),
    "turn": (
        turn,
        [80] * 4,
        False,
        "Right to left. For left to right, play the same animation with flip_h = true. "
        "Toggle flip_h when it finishes.",
    ),
    "inflate": (
        inflate,
        [160, 100, 100, 450, 110, 180],
        False,
        "Starts and ends at the normal body size. Pause on frame 3 to stay inflated.",
    ),
    "interact": (
        interact,
        [110, 70, 120, 90, 170, 110],
        False,
        "Dart toward an object. The touch happens on frame 2.",
    ),
    "refuse": (refuse, [90, 110, 60, 110, 60, 110, 60, 110, 260], False, "Shakes the head at an item that does not fit. Follows the touch of interact."),
    "doze": (doze, [500, 550, 260, 450, 500], False, "Falls asleep. Continue with sleep."),
    "sleep": (sleep, [360] * 8, True, "One slow breath per loop."),
    "wake": (wake, [220, 160, 120, 130], False, "From sleep back to idle."),
}
WATER = ["#0d3b5c", "#11507a", "#17688f", "#2186a6"]


def save_strip(frames, path):
    s = Image.new("RGBA", (SIZE * len(frames), SIZE))
    for i, f in enumerate(frames):
        s.paste(f, (i * SIZE, 0))
    s.save(path, optimize=True)


def save_gif(frames, ms, loop, path, k=1):
    out = []
    pal = [tuple(c) for c in RGB.tolist()] + [tuple(bytes.fromhex(WATER[2][1:]))]
    table = Image.new("P", (1, 1))
    table.putpalette(sum(map(list, pal), []) + [0] * (768 - 3 * len(pal)))
    for f in frames:
        bg = Image.new("RGBA", f.size, WATER[2])
        bg.alpha_composite(f)
        out.append(
            bg.convert("RGB")
            .quantize(palette=table, dither=Image.Dither.NONE)
            .resize((SIZE * k,) * 2, Image.Resampling.NEAREST)
        )
    ms = list(ms)
    if not loop:
        ms[-1] += 500  # preview only: breathe before repeating
    out[0].save(
        path, save_all=True, append_images=out[1:], duration=ms, loop=0, disposal=1
    )


def save_depth_sheets(pool):
    for name, yaw in DEPTH_ANIMS.items():
        sheet = Image.new("RGBA", (SIZE * DEPTH_COLUMNS, SIZE * (DEPTH_FRAMES // DEPTH_COLUMNS)))
        for i, frame in enumerate(pool.map(depth_frame, [yaw] * DEPTH_FRAMES, range(DEPTH_FRAMES))):
            sheet.paste(frame, (i % DEPTH_COLUMNS * SIZE, i // DEPTH_COLUMNS * SIZE))
        sheet.save(OUT / f"spritesheets/{name}.png", optimize=True)


def godot_resource():
    ext, sub, anims = [], [], []
    for name in DEPTH_ANIMS:  # the player picks the frame by its distance
        ext.append(f'[ext_resource type="Texture2D" path="{RES}/spritesheets/{name}.png" id="d_{name}"]')
        fr = []
        for i in range(DEPTH_FRAMES):
            sid = f"AtlasTexture_{name}_{i}"
            x, y = i % DEPTH_COLUMNS * SIZE, i // DEPTH_COLUMNS * SIZE
            sub.append(
                f'[sub_resource type="AtlasTexture" id="{sid}"]\natlas = ExtResource("d_{name}")\n'
                f"region = Rect2({x}, {y}, {SIZE}, {SIZE})\n"
            )
            fr.append(f'{{\n"duration": 1.0,\n"texture": SubResource("{sid}")\n}}')
        anims.append(
            '{\n"frames": [' + ", ".join(fr) + f'],\n"loop": false,\n"name": &"{name}",\n"speed": 24.0\n}}'
        )
    for n, (name, (_, ms, loop, _)) in enumerate(ANIMS.items(), 1):
        ext.append(
            f'[ext_resource type="Texture2D" path="{RES}/spritesheets/{name}.png" id="{n}_{name}"]'
        )
        fr = []
        for i, d in enumerate(ms):
            sid = f"AtlasTexture_{name}_{i}"
            sub.append(
                f'[sub_resource type="AtlasTexture" id="{sid}"]\natlas = ExtResource("{n}_{name}")\n'
                f"region = Rect2({i * SIZE}, 0, {SIZE}, {SIZE})\n"
            )
            fr.append(
                f'{{\n"duration": {d / 100},\n"texture": SubResource("{sid}")\n}}'
            )
        anims.append(
            '{\n"frames": ['
            + ", ".join(fr)
            + f'],\n"loop": {str(loop).lower()},\n"name": &"{name}",\n"speed": 10.0\n}}'
        )
    steps = len(ext) + len(sub) + 1
    (OUT / "pufferfish_frames.tres").write_text(
        f'[gd_resource type="SpriteFrames" load_steps={steps} format=3]\n\n'
        + "\n".join(ext)
        + "\n\n"
        + "\n".join(sub)
        + "\n[resource]\nanimations = ["
        + ", ".join(anims)
        + "]\n",
        encoding="utf8",
        newline="\n",
    )


def concept(frames):
    """Concept sheet, assembled only from real rig output at whole-number scales."""
    W, H = 1280, 960
    im = Image.new("RGBA", (W, H), WATER[1])
    d = ImageDraw.Draw(im)
    for y in range(0, 640, 4):  # stepped light shafts, 4 px grid
        for x0, w in ((120, 100), (330, 50), (520, 120)):
            x = (x0 - y // 3) // 4 * 4
            d.rectangle((x, y, x + w + y // 10 * 4 // 4, y + 3), fill=WATER[2])
    d.rectangle((0, 640, W, H), fill=WATER[0])
    font = ImageFont.load_default_imagefont()

    def text(x, y, s, k=2, fill="#fdeac2"):
        l, t, r, b = font.getbbox(s)
        m = Image.new("1", (r, b + 2))
        ImageDraw.Draw(m).text((0, 0), s, font=font, fill=1)
        m = m.resize((m.width * k, m.height * k), Image.Resampling.NEAREST)
        im.paste(Image.new("RGBA", m.size, fill), (x, y), m)

    def put(f, x, y, k, box=None):
        f = f.crop(box) if box else f
        im.alpha_composite(
            f.resize((f.width * k, f.height * k), Image.Resampling.NEAREST), (x, y)
        )

    text(40, 28, "PIP THE PUFFERFISH", 4)
    text(40, 78, "CONCEPT SHEET - 128 x 128 NATIVE PIXELS", 2, "#4fd6c4")
    put(concept_frame(dict(flap=0.4, tail=4)), 20, 80, 5)
    text(700, 40, "TURNAROUND")
    for i, yaw in enumerate((0, 32, 90, 148)):
        put(concept_frame(dict(yaw=yaw)), 690 + i * 145, 60, 1)
    text(700, 210, "EXPRESSIONS")
    ex = [
        ("HAPPY", dict()),
        ("BLINK", dict(lid=1)),
        ("GULP", dict(mouth="gulp", pupil=0.8, gaze=(0, 0.4))),
        ("PHEW", dict(mouth="relief", lid=1)),
    ]
    for i, (n, p) in enumerate(ex):
        d.rectangle((700 + i * 142, 235, 831 + i * 142, 378), fill=WATER[2])
        put(concept_frame(dict(**p)), 700 + i * 142, 235, 2, (50, 24, 116, 96))
        text(700 + i * 142, 385, n, 1, "#4fd6c4")
    text(700, 425, "FULLY INFLATED - SAME SCALE")
    put(frames["idle"][0], 690, 450, 2)
    put(frames["inflate"][3], 960, 450, 2)
    text(40, 660, "PALETTE")
    for i, (n, h) in enumerate(PALETTE.items()):
        x, y = 40 + i % 15 * 40, 690 + i // 15 * 48
        d.rectangle((x, y, x + 35, y + 39), fill=h)
    text(40, 815, "SILHOUETTE")
    for i, f in enumerate(
        (frames["idle"][0], frames["swim"][2], frames["turn"][1], frames["inflate"][3])
    ):
        a = np.array(f)
        a[a[..., 3] > 0] = (253, 234, 194, 255)
        put(Image.fromarray(a), 190 + i * 128, 825, 1)
    im.convert("RGB").save(OUT / "concept/concept_sheet.png", optimize=True)
    concept_frame(dict(flap=0.4, tail=4)).save(OUT / "concept/hero_pose.png", optimize=True)


def validate(frames):
    allowed = {tuple(c) for c in RGB.tolist()}
    problems, report = [], {}
    for name, fs in frames.items():
        m = SIZE
        for i, f in enumerate(fs):
            a = np.array(f)
            if not set(np.unique(a[..., 3])) <= {0, 255}:
                problems.append(f"{name} {i}: partial alpha")
            if {tuple(c) for c in a[a[..., 3] == 255][:, :3].tolist()} - allowed:
                problems.append(f"{name} {i}: colour outside palette")
            l, t, r, b = f.getbbox()
            m = min(m, l, t, SIZE - r, SIZE - b)
        if m < 1:
            problems.append(f"{name}: touches canvas edge")
        if len({f.tobytes() for f in fs}) != len(fs):
            problems.append(f"{name}: duplicate frames")
        sheet = Image.open(OUT / f"spritesheets/{name}.png")
        for i, f in enumerate(fs):
            if sheet.crop((i * SIZE, 0, (i + 1) * SIZE, SIZE)).tobytes() != f.tobytes():
                problems.append(f"{name} {i}: sheet differs from frame")
        report[name] = dict(frames=len(fs), min_margin_px=m)
    if (
        render(yaw=148).tobytes()
        != render(yaw=32).transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes()
    ):
        problems.append("left pose is not a mirror of right pose")
    print(json.dumps(report, indent=1))
    print("PROBLEMS:", problems) if problems else print("All checks passed.")
    return not problems


def main():
    for d in ("concept", "spritesheets", "metadata", "previews"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    if unknown := set(only) - set(ANIMS):
        raise SystemExit(f"Unknown animations: {', '.join(unknown)}")
    frames, cfg = {}, {}
    pool = ProcessPoolExecutor(14)
    for name, (poses, ms, loop, note) in ANIMS.items():
        if only and name not in only:
            continue
        fs = frames[name] = list(pool.map(game_frame, poses()))
        assert len(fs) == len(ms)
        (OUT / "frames" / name).mkdir(parents=True, exist_ok=True)
        for i, f in enumerate(fs):
            f.save(OUT / "frames" / name / f"{name}_{i:02d}.png", optimize=True)
        save_strip(fs, OUT / f"spritesheets/{name}.png")
        save_gif(fs, ms, loop, OUT / f"previews/{name}.gif")
        cfg[name] = dict(
            sheet=f"spritesheets/{name}.png",
            frames_dir=f"frames/{name}",
            frame_count=len(fs),
            columns=len(fs),
            rows=1,
            loop=loop,
            frame_durations_ms=ms,
            total_duration_ms=sum(ms),
            notes=note,
        )
    if only:
        path = OUT / "metadata/animation_config.json"
        meta = json.loads(path.read_text(encoding="utf8"))
        meta["animations"].update(cfg)
        path.write_text(json.dumps(meta, indent=2), encoding="utf8")
        return
    if "--no-depth" not in sys.argv:
        save_depth_sheets(pool)
    for name in DEPTH_ANIMS:
        cfg[name] = dict(
            sheet=f"spritesheets/{name}.png", frame_count=DEPTH_FRAMES, columns=DEPTH_COLUMNS,
            rows=DEPTH_FRAMES // DEPTH_COLUMNS, loop=False, first_size=1, last_size=round(FAR_SIZE, 3),
            notes="Frame follows the distance, not time. First frame is near and full size.",
        )  # fmt: skip
    cfg["inflate"]["hold_frame"] = 3
    cfg["interact"]["contact_frame"] = 2
    meta = dict(
        character="pufferfish",
        engine="Godot 4.x",
        frame_size=[SIZE, SIZE],
        pivot=[SIZE // 2, SIZE // 2],
        default_facing="right",
        flip_h_safe=True,
        texture_filter="nearest",
        animations=cfg,
    )
    (OUT / "metadata/animation_config.json").write_text(
        json.dumps(meta, indent=2), encoding="utf8"
    )
    used = {
        tuple(c)
        for fs in frames.values()
        for f in fs
        for c in np.unique(np.array(f)[np.array(f)[..., 3] > 0][:, :3], axis=0).tolist()
    }
    pal = [
        dict(name=n, hex=h, rgb=RGB[i].tolist())
        for i, (n, h) in enumerate(PALETTE.items())
    ]
    (OUT / "metadata/palette.json").write_text(
        json.dumps(dict(count=len(pal), colors=pal), indent=2), encoding="utf8"
    )
    print(
        "palette:",
        len(pal),
        "used:",
        len(used),
        "unused:",
        [p["name"] for p in pal if tuple(p["rgb"]) not in used],
    )
    godot_resource()
    if "--concept" in sys.argv:
        concept({n: [concept_frame(p) for p in a[0]()] for n, a in ANIMS.items()})
    sys.exit(0 if validate(frames) else 1)


if __name__ == "__main__":
    main()
