---
name: sprite-toolkit
description: Inspect, extract, transform, assemble, validate and compare local sprite atlases, render timed GIF previews, or safely update a file-backed Codex Pet.
---

# Sprite Toolkit

Run commands from this skill directory using Python 3 and Pillow (9.1 or later). Use a new output path for each artifact. Keep the input PNG and its manifest together as references. All coordinates in command arguments are one-based row and column numbers.

1. Run `python3 scripts/sprite.py inspect sheet.png`. For arbitrary grids, pass a version 1 Viewer export with `--config settings.json`. Read [layout and timings](references/codex-pets-spec.md) when distinguishing pet runtime behavior from preview timing.
2. Choose the narrowest operation. Use **extract** and **build-row** for a strip, **build-atlas** for a full sheet, **replace** for prepared pixels, or **transform** for geometry changes. Use **gif** for timed previews. See [command examples](references/workflows.md) or run a subcommand with `--help`.
3. Validate edited sheets. Compare them against the original and inspect the visual diff. Report critical errors separately from possible visual issues. The offline viewer in assets/viewer.html provides interactive review.
4. For an explicit update request, use **discover**, identify the manifest and confirm that it belongs to the intended installed pet. Run **install** in dry-run mode first. Apply only for a user-authorized installation, then retain the returned backup path for rollback. Cloud-managed pets require their owning app's installation workflow.
