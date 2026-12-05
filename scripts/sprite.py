"""Local sprite atlas CLI. All row and column numbers start at one."""

import argparse
import fcntl
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageColor, ImageOps
from atlas import Atlas, PRESET, diff_mask, load, positive, require, speed, write


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    discover = commands.add_parser(
        "discover", help="List local file-backed pets by manifest"
    )
    discover.add_argument(
        "--root",
        type=Path,
        default=Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "pets",
    )
    for cmd in (
        "inspect",
        "validate",
        "extract",
        "build-row",
        "build-atlas",
        "replace",
        "transform",
        "gif",
        "compare",
        "install",
    ):
        p = commands.add_parser(cmd)
        p.add_argument("atlas", type=Path, help="Source PNG or layout template")
        if cmd != "install":
            p.add_argument("--config", type=Path, help="Viewer JSON")
        if cmd not in ("inspect", "validate", "install"):
            p.add_argument(
                "-o", "--output", required=True, type=Path, help="New file or directory"
            )
        if cmd in ("extract", "replace", "transform", "gif", "build-row"):
            p.add_argument("--row", type=int, required=cmd in ("replace", "build-row"))
        if cmd in ("transform", "extract"):
            p.add_argument("--columns", nargs=2, type=int, metavar=("FIRST", "LAST"))
        if cmd in ("build-row", "gif"):
            p.add_argument("--sequence", help="Source indices, e.g. 2-3-3-2")
            p.add_argument(
                "--strip", type=Path, help="Horizontal PNG strip of source frames"
            )
            p.add_argument(
                "--frames", type=Path, nargs="+", help="Ordered individual frame PNGs"
            )
        if cmd == "extract":
            p.add_argument("--all-cells", action="store_true")
        if cmd == "build-atlas":
            p.add_argument(
                "directory", type=Path, help="rNN-cNN.png files or row-NN.png strips"
            )
        if cmd == "replace":
            p.add_argument("replacement", type=Path)
            p.add_argument(
                "--column", type=int, help="Omit to replace the entire used row"
            )
        if cmd in ("transform", "build-row"):
            p.add_argument("--mirror", action="store_true")
        if cmd == "transform":
            p.add_argument("--flip", action="store_true")
            p.add_argument(
                "--scale", type=float, nargs="+", default=[1], help="One factor or X Y"
            )
            p.add_argument("--offset", type=int, nargs=2, default=(0, 0))
            p.add_argument(
                "--crop", type=int, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM")
            )
            p.add_argument(
                "--align",
                choices=["canvas", "center", "left", "right", "top", "bottom"],
                default="canvas",
            )
            p.add_argument(
                "--anchor", nargs=2, type=int, help="Place content center at X Y"
            )
        if cmd == "gif":
            p.add_argument(
                "--delays",
                type=int,
                nargs="+",
                help="Milliseconds for each source frame",
            )
            p.add_argument("--speed", type=float, default=1)
            p.add_argument("--scale", type=float, default=1)
            p.add_argument(
                "--background", help="CSS color; default binary transparency"
            )
        if cmd == "compare":
            p.add_argument("after", type=Path)
            p.add_argument("--only-row", type=int)
        if cmd == "install":
            p.add_argument(
                "--pet-dir",
                type=Path,
                required=True,
                help="Existing installed directory containing pet.json",
            )
            p.add_argument(
                "--apply", action="store_true", help="Commit update (default dry-run)"
            )
            p.add_argument(
                "--rollback", type=Path, help="Restore a previous backup PNG"
            )
    return cli


def install(args):
    folder = args.pet_dir.resolve(strict=True)
    manifest = json.loads((folder / "pet.json").read_text())
    resource = Path(manifest["spritesheetPath"])
    require(
        len(resource.parts) == 1
        and resource.name not in ("", "..")
        and not resource.is_absolute(),
        "Unsafe resource path",
    )
    target = folder / resource
    require(
        target.parent.resolve() == folder
        and not target.is_symlink()
        and target.is_file()
        and target.suffix.lower() == ".png",
        "Expected an existing local PNG",
    )
    source = args.rollback or args.atlas
    with tempfile.TemporaryDirectory(dir=folder if args.apply else None) as temp:
        staged = Path(temp) / "candidate.png"
        shutil.copyfile(source, staged)
        atlas = Atlas(staged)
        require(
            atlas.metadata["format"] == "PNG"
            and list(atlas.image.size)
            == PRESET["versions"][str(manifest.get("spriteVersionNumber", 1))],
            "Manifest version or format mismatch",
        )
        errors = atlas.report()["errors"]
        require(not errors, errors)
        result = {
            "target": str(target),
            "source": str(source),
            "dryRun": not args.apply,
        }
        if args.apply:
            with (folder / "pet.json").open("rb") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                return commit_install(target, staged, result)
        return result


def commit_install(target, staged, result):
    with tempfile.NamedTemporaryFile(
        dir=target.parent, prefix=target.stem + ".backup-", suffix=".png", delete=False
    ) as backup:
        with target.open("rb") as current:
            shutil.copyfileobj(current, backup)
        result["backup"] = backup.name
    os.replace(staged, target)
    return result


def transform(im, a):
    w, h = im.size
    if a.crop:
        l, t, r, b = a.crop
        require(0 <= l < r <= w and 0 <= t < b <= h, "Invalid crop")
        im = im.crop(a.crop)
    if a.mirror:
        im = ImageOps.mirror(im)
    if a.flip:
        im = ImageOps.flip(im)
    if a.align != "canvas" or a.anchor:
        box = im.getchannel("A").getbbox()
        if box:
            im = im.crop(box)
    require(len(a.scale) in (1, 2) and all(map(speed, a.scale)), "Invalid scale")
    im = im.resize(
        (max(1, round(im.width * a.scale[0])), max(1, round(im.height * a.scale[-1]))),
        Image.Resampling.NEAREST,
    )
    x, y = (w - im.width) // 2, (h - im.height) // 2
    if a.anchor:
        x, y = a.anchor[0] - im.width // 2, a.anchor[1] - im.height // 2
    elif a.align == "left":
        x = 0
    elif a.align == "right":
        x = w - im.width
    elif a.align == "top":
        y = 0
    elif a.align == "bottom":
        y = h - im.height
    out = Image.new("RGBA", (w, h))
    out.paste(im, (x + a.offset[0], y + a.offset[1]))
    return out


def gif_frame(im, background):
    if background:
        bg = Image.new("RGBA", im.size, ImageColor.getrgb(background))
        return Image.alpha_composite(bg, im).convert("RGB").quantize(colors=256)
    frame = im.convert("RGB").quantize(colors=255)
    frame.putpalette((frame.getpalette() + [0] * 768)[:768])
    frame.paste(255, mask=im.getchannel("A").point(lambda a: 255 if a < 128 else 0))
    frame.info["transparency"] = 255
    return frame


def animate(a, atlas, r, path):
    row = atlas.rows[r - 1]
    frames = (
        [load(p) for p in a.frames]
        if a.frames
        else [atlas.frame(r, c + 1) for c in range(len(row["delays"]))]
    )
    if a.strip:
        require(not a.frames, "Choose either --strip or --frames")
        strip = load(a.strip)
        require(
            strip.height == atlas.h and strip.width % atlas.w == 0,
            "Strip dimensions mismatch",
        )
        frames = [
            strip.crop((x, 0, x + atlas.w, atlas.h))
            for x in range(0, strip.width, atlas.w)
        ]
    require(
        all(f.size == (atlas.w, atlas.h) for f in frames), "Frame dimensions mismatch"
    )
    seq = (
        [int(x) for x in a.sequence.split("-")]
        if a.sequence
        else row.get("sequence", list(range(1, len(frames) + 1)))
    )
    require(seq and all(1 <= c <= len(frames) for c in seq), "Invalid sequence")
    if a.command == "build-row":
        strip = Image.new("RGBA", (atlas.w * len(seq), atlas.h))
        for i, c in enumerate(seq):
            strip.paste(
                ImageOps.mirror(frames[c - 1]) if a.mirror else frames[c - 1],
                (atlas.w * i, 0),
            )
        write(strip, path, format="PNG")
        return
    delays = a.delays or row["delays"]
    require(
        len(delays) == len(frames)
        and all(map(positive, delays))
        and speed(a.speed)
        and speed(a.scale),
        "Invalid GIF timings or scale",
    )
    size = tuple(max(1, round(v * a.scale)) for v in frames[0].size)
    images = [
        gif_frame(frames[c - 1].resize(size, Image.Resampling.NEAREST), a.background)
        for c in seq
    ]
    rate = a.speed * atlas.global_speed * row.get("speed", 1)
    durations = [max(10, 10 * round(delays[c - 1] / rate / 10)) for c in seq]
    options = {"loop": 0} if row.get("loop", True) else {}
    if not a.background:
        options.update(transparency=255, background=255)
    write(
        images[0],
        path,
        format="GIF",
        save_all=True,
        append_images=images[1:],
        disposal=2,
        optimize=False,
        duration=durations,
        **options,
    )


def run(a):
    cmd = a.command
    if cmd == "discover":
        return {
            "root": str(a.root),
            "pets": [
                str(p.parent.resolve()) for p in sorted(a.root.glob("*/pet.json"))
            ],
        }
    if cmd == "install":
        return install(a)
    atlas = Atlas(a.atlas, a.config)
    if cmd in ("inspect", "validate"):
        return atlas.report()
    row = getattr(a, "row", None)
    if row is not None:
        require(1 <= row <= atlas.n, "Row outside atlas")
    if cmd in ("gif", "build-row"):
        if row:
            animate(a, atlas, row, a.output)
        else:
            require(
                not a.frames and not a.strip,
                "Use --row with individual frames or a strip",
            )
            a.output.mkdir()
            for r in range(1, atlas.n + 1):
                animate(a, atlas, r, a.output / f"row-{r:02}.gif")
        return
    if cmd == "compare":
        other = load(a.after)
        require(other.size == atlas.image.size, "Image sizes differ")
        mask = diff_mask(atlas.image, other)
        changes = []
        for r, c in atlas.cells(True):
            box = mask.crop(atlas.box(r, c)).getbbox()
            if box:
                changes.append(dict(row=r, column=c, bbox=box))
        panel = Image.new("RGB", (other.width * 3, other.height))
        for i, im in enumerate((atlas.image, other, mask)):
            panel.paste(im, (i * other.width, 0))
        write(panel, a.output, format="PNG")
        outside = mask.copy()
        if a.only_row:
            outside.paste(
                0,
                (
                    0,
                    atlas.box(a.only_row, 1)[1],
                    atlas.cols * atlas.w,
                    atlas.box(a.only_row, 1)[3],
                ),
            )
        return dict(
            changes=changes,
            bbox=mask.getbbox(),
            errors=["Changes outside selected row"]
            if a.only_row and outside.getbbox()
            else [],
        )
    out = atlas.image.copy()
    if cmd == "replace":
        sprite = load(a.replacement)
        c = a.column if a.column is not None else 1
        count = 1 if a.column is not None else len(atlas.rows[row - 1]["delays"])
        require(
            sprite.size == (atlas.w * count, atlas.h), "Replacement dimensions mismatch"
        )
        out.paste(sprite, atlas.box(row, c)[:2])
    else:
        cols = getattr(a, "columns", None)
        if cols:
            require(1 <= cols[0] <= cols[1] <= atlas.cols, "Invalid column range")
        if cmd == "extract":
            a.output.mkdir()
        if cmd == "build-atlas":
            out = Image.new("RGBA", atlas.image.size)
        for r, c in atlas.cells(cmd == "build-atlas" or getattr(a, "all_cells", False)):
            if row and row != r or cols and not cols[0] <= c <= cols[1]:
                continue
            name = f"r{r:02}-c{c:02}.png"
            im = atlas.frame(r, c)
            if cmd == "extract":
                write(im, a.output / name, format="PNG")
                continue
            if cmd == "transform":
                im = transform(im, a)
            if cmd == "build-atlas":
                source = a.directory / name
                if source.exists():
                    im = load(source)
                elif c <= len(atlas.rows[r - 1]["delays"]):
                    strip = load(a.directory / f"row-{r:02}.png")
                    require(
                        strip.size
                        == (len(atlas.rows[r - 1]["delays"]) * atlas.w, atlas.h),
                        "Strip dimensions mismatch",
                    )
                    im = strip.crop(((c - 1) * atlas.w, 0, c * atlas.w, atlas.h))
                else:
                    continue
                require(
                    im.size == (atlas.w, atlas.h), "Source cell dimensions mismatch"
                )
            out.paste(im, atlas.box(r, c)[:2])
    if cmd != "extract":
        write(out, a.output, format="PNG")


if __name__ == "__main__":
    args = parser().parse_args()
    try:
        result = run(args) or {"ok": True}
    except (ValueError, OSError, KeyError, TypeError, IndexError, OverflowError) as err:
        result = {"errors": [str(err)]}
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(1 if result.get("errors") else 0)
