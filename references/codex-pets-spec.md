# Codex Pets layout

The authoritative CLI preset is [codex-pets.json](../presets/codex-pets.json). Version 1 has nine rows. Version 2 appends two banks of eight gaze directions, clockwise from twelve o'clock at 22.5-degree intervals. Used cells start at the left edge. Unused cells should be transparent.

Geometry, occupancy and base delays follow work-pets 0.1.6 create-pet/references/animation-rows.md and scripts/render_animation_previews.py. Idle delays include the installed desktop player's sixfold multiplier. Looping action previews repeat their own row. The desktop player's transient actions run three passes and return to idle. The directional poses follow the pointer. Their 200 ms preview delay matches the viewer.

Viewer version 1 JSON uses imageSize, grid, animations and display. Each animation has delays indexed by source frame and a one-based sequence that may omit or repeat frames. The CLI applies both speed multipliers for GIFs. A Custom grid may leave a remainder outside the grid. Transform and replace preserve that margin; assembly creates a transparent margin. The preset check uses row position for runtime identity because the viewer supports editable names.
