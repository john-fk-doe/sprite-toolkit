import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from sprite import parser, run
from atlas import load


class Acceptance(unittest.TestCase):
    def test_pets(self):
        fixtures = Path(os.environ.get("PET_FIXTURES", ROOT.parent / "codex-pets"))
        for name in ("totoro", "capri"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                d = Path(tmp)
                source = fixtures / name / "spritesheet.png"
                original = load(source)

                def call(cmd, *args):
                    return run(parser().parse_args([cmd, str(source), *map(str, args)]))

                self.assertFalse(call("validate")["errors"])
                call("extract", "--all-cells", "-o", d / "frames")
                call("build-atlas", d / "frames", "-o", d / "rebuilt.png")
                self.assertEqual(original.tobytes(), load(d / "rebuilt.png").tobytes())
                call("build-row", "--row", 1, "--mirror", "-o", d / "row.png")
                call("replace", d / "row.png", "--row", 1, "-o", d / "new.png")
                result = call(
                    "compare", d / "new.png", "--only-row", 1, "-o", d / "diff.png"
                )
                self.assertTrue(result["changes"])
                self.assertFalse(result["errors"])
                frame = original.crop((0, 0, 192, 208))
                self.assertEqual(
                    ImageOps.mirror(frame).tobytes(),
                    load(d / "row.png").crop((0, 0, 192, 208)).tobytes(),
                )
                call(
                    "transform",
                    "--row",
                    1,
                    "--columns",
                    1,
                    1,
                    "--scale",
                    0.5,
                    "-o",
                    d / "scaled.png",
                )
                scaled = load(d / "scaled.png").crop((0, 0, 192, 208))
                self.assertEqual(
                    scaled.crop((48, 52, 144, 156)).tobytes(),
                    frame.resize((96, 104), Image.Resampling.NEAREST).tobytes(),
                )
                call("gif", "--row", 1, "--sequence", "2-1-2", "-o", d / "idle.gif")
                with Image.open(d / "idle.gif") as gif:
                    for i, delay in enumerate((660, 1680, 660)):
                        gif.seek(i)
                        self.assertEqual(gif.info["duration"], delay)
                installed = d / "pet"
                shutil.copytree(source.parent, installed)
                target = installed / "spritesheet.png"

                def install(file, *args):
                    return run(
                        parser().parse_args(
                            [
                                "install",
                                str(file),
                                "--pet-dir",
                                str(installed),
                                *map(str, args),
                            ]
                        )
                    )

                self.assertTrue(install(d / "new.png")["dryRun"])
                self.assertEqual(target.read_bytes(), source.read_bytes())
                backup = install(d / "new.png", "--apply")["backup"]
                self.assertEqual(target.read_bytes(), (d / "new.png").read_bytes())
                install(d / "new.png", "--rollback", backup, "--apply")
                self.assertEqual(target.read_bytes(), source.read_bytes())
                original.paste((0, 0, 0, 0), (0, 0, 192, 208))
                original.save(d / "invalid.png")
                with self.assertRaises(ValueError):
                    install(d / "invalid.png", "--apply")
                self.assertEqual(target.read_bytes(), source.read_bytes())

    def test_viewer_config(self):
        import json

        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            sheet = Image.new("RGBA", (8, 4), "red")
            sheet.paste((0, 255, 0, 255), (4, 0, 8, 4))
            sheet.save(d / "sheet.png")
            cfg = dict(
                version=1,
                imageSize=[8, 4],
                grid=dict(preset="Custom", width=4, height=4, columns=2, rows=1),
                display=dict(speed=2),
                animations=[
                    dict(
                        name="test",
                        delays=[100, 200],
                        sequence=[2, 2, 1],
                        speed=0.5,
                        loop=True,
                    )
                ],
            )
            config = d / "config.json"
            config.write_text(json.dumps(cfg))

            def call(cmd, *args):
                return run(
                    parser().parse_args(
                        [
                            cmd,
                            str(d / "sheet.png"),
                            "--config",
                            str(config),
                            *map(str, args),
                        ]
                    )
                )

            call("gif", "--row", 1, "-o", d / "repeat.gif")
            with Image.open(d / "repeat.gif") as gif:
                time = 0
                for i in range(gif.n_frames):
                    gif.seek(i)
                    self.assertEqual(
                        gif.convert("RGB").getpixel((0, 0)),
                        (0, 255, 0) if time < 400 else (255, 0, 0),
                    )
                    time += gif.info["duration"]
                self.assertEqual(time, 500)
            with self.assertRaises(FileExistsError):
                call("gif", "--row", 1, "-o", d / "sheet.png")
            cfg["animations"][0]["sequence"] = [3]
            config.write_text(json.dumps(cfg))
            with self.assertRaises(ValueError):
                call("validate")
