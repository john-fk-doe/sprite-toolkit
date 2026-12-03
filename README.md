# Sprite Atlas Viewer

Open [the viewer](assets/viewer.html) in a browser. Drop a PNG onto the page or choose **Open PNG**. The viewer runs offline.

- **Animation View** plays each row independently. Use the arrows to pause and step through its sequence. **Scale** resizes frames and rearranges the cards to fit the window.
- Under **Playback settings**, enter a sequence such as `1-2-3-3-2-1`. Frame numbers start at 1. Enter comma-separated delays in milliseconds, one per source frame. Repeated frames reuse their delay. Global speed and row speed multiply.
- **Atlas View** shows the source sheet at the selected scale. Use **Highlight row**, **Frame numbers**, and **Frame borders** to inspect the layout.
- Under **Atlas grid**, select **Custom** to edit cell width, cell height, columns, and rows. The grid starts at the top left. **Apply grid** rebuilds all rows. Applying a custom grid gives every cell a 100 ms delay.
- Choose **Export JSON** to save the current settings separately. To restore them, open a PNG with matching dimensions and choose **Import JSON**. Version 1 stores the grid, animations in row order, display settings, and image dimensions. Export uses the last valid field values. Playback position is temporary.

The Codex Pets preset uses 192 × 208 px cells. Version 1 has nine animation rows. Version 2 adds two directional gaze rows. The layout and base timings follow animation-rows.md and render_animation_previews.py from work-pets 0.1.6. Idle uses the app player's sixfold duration multiplier. Gaze rows start paused and use a preview delay of 200 ms per pose.
