"""Shared geometry, validation and output primitives."""

import json
import math
from pathlib import Path
from PIL import Image, ImageChops

PRESET = json.loads(
    (Path(__file__).resolve().parents[1] / "presets/codex-pets.json").read_text()
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def positive(value):
    return type(value) is int and value > 0


def speed(value):
    return type(value) in (float, int) and math.isfinite(value) and value > 0


def load(path):
    with Image.open(path) as src:
        return src.convert("RGBA")


def write(image, path, **options):
    with Path(path).open("xb") as stream:
        try:
            image.save(stream, **options)
        except BaseException:
            Path(path).unlink()
            raise


class Atlas:
    def __init__(self, path, config=None):
        with Image.open(path) as src:
            self.alpha = "A" in src.getbands() or "transparency" in src.info
            self.alpha_range = src.convert("RGBA").getchannel("A").getextrema()
            self.metadata = {
                "format": src.format,
                "mode": src.mode,
                "infoKeys": sorted(src.info),
            }
            self.image = src.convert("RGBA")
        cfg = json.loads(Path(config).read_text()) if config else {}
        if config:
            require(
                cfg["version"] == 1 and cfg["imageSize"] == list(self.image.size),
                "Viewer version or imageSize mismatch",
            )
        g = cfg.get("grid", PRESET)
        self.w, self.h, self.cols = (g[k] for k in ("width", "height", "columns"))
        require(
            all(positive(v) for v in (self.w, self.h, self.cols)),
            "Invalid cell dimensions",
        )
        self.n = g.get("rows", self.image.height // self.h)
        require(
            positive(self.n)
            and self.n * self.h <= self.image.height
            and self.cols * self.w <= self.image.width,
            "Grid exceeds image",
        )
        self.pet = g.get("preset", "Codex Pets") in ("Codex Pets", "Codex Pets ---")
        if self.pet:
            require(
                list(self.image.size) in PRESET["versions"].values()
                and (self.w, self.h, self.cols)
                == tuple(PRESET[k] for k in ("width", "height", "columns"))
                and self.n * self.h == self.image.height,
                "Invalid Codex Pets geometry; supply a Viewer Custom config for other layouts",
            )
        self.rows = cfg.get("animations", PRESET["animations"][: self.n])
        require(len(self.rows) == self.n, "Animation row count mismatch")
        self.global_speed = cfg.get("display", {}).get("speed", 1)
        require(speed(self.global_speed), "Invalid global speed")
        for r in self.rows:
            d = r["delays"]
            require(
                isinstance(r["name"], str)
                and r["name"].strip()
                and isinstance(d, list)
                and 0 < len(d) <= self.cols
                and all(map(positive, d)),
                "Invalid animation name or delays",
            )
            seq = r.get("sequence", list(range(1, len(d) + 1)))
            require(
                isinstance(seq, list)
                and seq
                and all(positive(i) and i <= len(d) for i in seq)
                and speed(r.get("speed", 1)),
                "Invalid sequence or row speed",
            )

    def box(self, r, c):
        require(1 <= r <= self.n and 1 <= c <= self.cols, "Cell outside grid")
        return ((c - 1) * self.w, (r - 1) * self.h, c * self.w, r * self.h)

    def cells(self, all_cells=False):
        for r, row in enumerate(self.rows, 1):
            for c in range(1, (self.cols if all_cells else len(row["delays"])) + 1):
                yield r, c

    def frame(self, r, c):
        return self.image.crop(self.box(r, c))

    def report(self):
        errors = [] if self.alpha else ["Missing alpha channel"]
        warnings = []
        cells = []
        for r, row in enumerate(self.rows, 1):
            expected = PRESET["animations"][r - 1] if self.pet else row
            if len(row["delays"]) != len(expected["delays"]):
                errors.append(f"Row {r}: frame count differs from preset")
            if row["name"] != expected["name"]:
                warnings.append(f"Row {r}: renamed {expected['name']}")
            previous = None
            for c in range(1, self.cols + 1):
                box = self.frame(r, c).getchannel("A").getbbox()
                cells.append({"row": r, "column": c, "bbox": box})
                if bool(box) != (c <= len(expected["delays"])):
                    errors.append(f"Unexpected occupancy at {r},{c}")
                if box:
                    if 0 in box[:2] or box[2] == self.w or box[3] == self.h:
                        warnings.append(f"{r},{c}: touches cell edge")
                    if previous and any(
                        abs(a - b) > limit * 0.25
                        for a, b, limit in zip(box, previous, (self.w, self.h) * 2)
                    ):
                        warnings.append(f"{r},{c}: bounding box moved over 25%")
                previous = box
        right = self.cols * self.w
        bottom = self.n * self.h
        for area in [
            (right, 0, self.image.width, self.image.height),
            (0, bottom, right, self.image.height),
        ]:
            if (
                area[0] < area[2]
                and area[1] < area[3]
                and self.image.crop(area).getchannel("A").getbbox()
            ):
                warnings.append("Visible pixels outside the configured grid")
                break
        return dict(
            alphaRange=self.alpha_range,
            size=self.image.size,
            cell=[self.w, self.h],
            columns=self.cols,
            rows=self.n,
            alpha=self.alpha,
            metadata=self.metadata,
            cells=cells,
            errors=errors,
            warnings=warnings,
        )


def diff_mask(a, b):
    channels = ImageChops.difference(a, b).split()
    mask = channels[0]
    for channel in channels[1:]:
        mask = ImageChops.lighter(mask, channel)
    return mask
