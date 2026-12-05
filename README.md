# Sprite Atlas Viewer

Open [the viewer](assets/viewer.html) in a browser. Drop a PNG onto the page or choose **upload a file**. Click the loaded filename to open another PNG. The viewer runs offline.

- **Animation** plays each row independently. Use the arrows to pause and step through its sequence. **Scale** resizes frames and rearranges the cards to fit the window.
- Above the animation cards, **Animation settings** lists the frame count, sequence and delays for each row. Edit the fields and choose **Apply** to commit the table together.
- In each animation card, enter a sequence such as `1-2-3-3-2-1`. Use the pencil beside the row name to rename it. Frame numbers in the sequence start at 1. Enter comma-separated delays in milliseconds, one per source frame. Repeated frames reuse their delay. Use the shared Speed control to adjust playback across all rows.
- **Atlas** shows the source sheet at the selected scale. Use the numbered row and column axes, **Frame numbers**, and **Frame borders** to inspect the layout.
- In **Atlas → Atlas grid**, select **Custom** to edit cell width, cell height, columns, and rows. The grid starts at the top left. Editing either dimension updates its paired count and previews the grid immediately. Whole-pixel cells leave any remainder along the right or bottom edge. **Apply** commits the layout and keeps existing frames that fit. New custom rows start at 100 ms per frame.
- Choose **Export JSON** to save the current settings separately. To restore them, open a PNG with matching dimensions and choose **Import JSON**. Version 1 stores the grid, animations in row order, display settings, and image dimensions. Export uses the last valid field values. Playback position is temporary.

The Codex Pets preset uses 192 × 208 px cells. Version 1 has nine animation rows. Version 2 adds two directional gaze rows. The layout and base timings follow animation-rows.md and render_animation_previews.py from work-pets 0.1.6. Idle uses the app player's sixfold duration multiplier. Gaze rows start paused and use a preview delay of 200 ms per pose.

## Sprite Toolkit skill

See [SKILL.md](SKILL.md) for agent instructions and [workflows](references/workflows.md) for CLI examples. Python 3 and Pillow ≥ 9.1 are required for the CLI. The viewer remains standalone. Run the acceptance suite with `python3 -m unittest discover -s tests`; set `PET_FIXTURES` to a directory containing totoro/ and capri/ if the sibling codex-pets checkout is elsewhere.
