# Local workflows

Use a fresh output directory or filename. Each example assumes the current directory is the skill root.

~~~sh
python3 scripts/sprite.py inspect sheet.png
python3 scripts/sprite.py extract sheet.png -o frames --all-cells
python3 scripts/sprite.py build-atlas sheet.png frames -o rebuilt.png
python3 scripts/sprite.py extract sheet.png --row 2 --columns 2 4 -o selected
python3 scripts/sprite.py build-row sheet.png --row 2 --sequence 1-2-3-3-2-1 --mirror -o strip.png
python3 scripts/sprite.py replace sheet.png new-frame.png --row 2 --column 3 -o edited.png
python3 scripts/sprite.py transform sheet.png --row 2 --columns 1 4 --scale .8 1 --align bottom --offset 0 -2 -o scaled.png
python3 scripts/sprite.py validate edited.png
python3 scripts/sprite.py compare sheet.png edited.png --only-row 2 -o comparison.png
python3 scripts/sprite.py gif sheet.png --row 2 --config settings.json -o run.gif
python3 scripts/sprite.py gif sheet.png --row 2 --strip strip.png --delays 100 100 100 100 100 200 -o strip.gif
python3 scripts/sprite.py gif sheet.png -o previews
~~~

Extraction defaults to used cells. Use --all-cells for an exact RGBA round trip including invisible RGB bytes. Assembly reads r01-c01.png etc. or horizontal strips named row-01.png etc. A single cell takes precedence over a strip. Whole-row replacement expects the used width. Build-row mirrors each frame independently. Transform scales around the cell center by default. Edge alignment and --anchor use visible content bounds. Crop coordinates are zero-based, with exclusive right and bottom edges.

Diff panels show before, after and maximum absolute channel difference. Changed bounding boxes in the JSON are relative to their cell. GIF transparency is binary (alpha threshold 128); set --background for smooth edges against a known color. GIF delays round to 10 ms ticks with a minimum of one tick. Identical consecutive poses can merge into one timed hold.

~~~sh
python3 scripts/sprite.py discover
python3 scripts/sprite.py install edited.png --pet-dir /path/to/installed/pet
python3 scripts/sprite.py install edited.png --pet-dir /path/to/installed/pet --apply
python3 scripts/sprite.py install edited.png --pet-dir /path/to/installed/pet --rollback /path/to/returned.backup.png --apply
~~~

Discovery checks manifest-bearing child directories under CODEX_HOME/pets (default ~/.codex/pets). Use --root for another known library. Installation reads spritesheetPath from the target manifest, checks the staged PNG against spriteVersionNumber, backs up the current PNG, then atomically replaces it. Rollback validates its backup in the same way. An empty discovery result means no file-backed installation was found at that root.

## Acceptance checks

The suite passed on local copies of Totoro and CAPRI on macOS Intel. It compared RGBA bytes after extract/rebuild, checked mirrored row replacement and unchanged surrounding rows, inspected in-cell scaling, and read GIF delays back from disk. A synthetic Viewer configuration exercises repeated frames, speed multipliers, invalid indices and output collision handling. Install, dry-run, rollback and rejected invalid updates were exercised against disposable pet directories. Apple Silicon execution has not been independently tested.
