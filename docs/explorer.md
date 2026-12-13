# Explore

Browse the catalog, adjust a motif and see it redraw in your browser.
Explorer loads the same Python wheel in Pyodide that you use locally with
`geomotif render`.

<div class="cta-row" markdown>
[Open the explore stage &rarr;](../explore/){ .md-button .md-button--primary }
[Browse the catalog &rarr;](catalog.md){ .md-button }
</div>

<div class="strip" markdown>
![](assets/spiral.golden.svg){ .motif }
![](assets/rose.maurer.svg){ .motif }
![](assets/fractal.hilbert.svg){ .motif }
![](assets/tiling.penrose-p3.svg){ .motif }
![](assets/knot.celtic-grid.svg){ .motif }
![](assets/mandala.svg){ .motif }
</div>

## Design mode

Browse 153 motifs in 20 families or press `/` to focus search. The controls
come from `catalog.json`, the browser's copy of the registry. Sliders handle
numbers, dropdowns handle `Literal` choices, and toggles handle booleans.
A `Point` has two coordinate fields and `Bounds` has four. The drawing
updates as you adjust the combined set of parameters.

Copy a `geomotif render` command for the current design, share its URL, or
export SVG, PNG or a JSON spec for `geomotif render --spec`.

### The drawing stage

The grid shows motif coordinates with positive y up. Tick labels stay at the
stage edges as you zoom and pan. The lower-left corner gives the pointer
position (for example, `x: 123.4  y: -56.7`). The lower-right corner shows
magnification (for example, `1.2x`).

Use `[−] [fit] [+]` to zoom out, fit the drawing or zoom in. The
`[grid] [axes] [labels]` toggles remember your choices in `localStorage`
and move into a gear menu on narrow screens. The theme follows your system
until you choose light or dark in the header.

### The 3D wireframe stage

Open the [torus knot](../explore/#spatial.torus-knot),
[Hopf fibers](../explore/#spatial.hopf),
[Klein bottle](../explore/#spatial.klein-bottle) or
[24-cell](../explore/#spatial.24-cell) to try the 3D stage with the motif's
default parameters.

- Drag in **Orbit** mode or use the arrow keys to rotate the view.
- Hold Shift while dragging to pan, or select **Pan** and drag.
- Scroll the wheel to zoom. Use **Turntable** to spin the view and **Reset**
  to return to its starting position.
- Use **View drawing** to switch to the regular 2D graph and **View in 3D**
  to return to the wireframe. Depth shading applies only to the 3D preview.

The camera is saved in the share URL and exported spec. Use the plain motif
fragment, such as `#spatial.torus-knot`, to open the defaults. For the
Python and CLI controls, see the [spatial guide](guide/spatial.md).

## Animate mode

Select **Animate** to start a timeline with the current values at
`t = 0`. Animate uses the 2D drawing stage for every motif. For a spatial
motif, keyframe yaw, pitch or perspective to animate the camera projection.
The scrubber under the drawing has play and loop controls and shows the
current time (for example, `t = 0.000`).

1. Move the scrubber to the time you want and adjust a parameter slider.
   Click **+** on that parameter's track to add a keyframe at the current
   time.
2. Select a keyframe dot to edit it. On a numeric track, drag horizontally
   to change its time or vertically to change its value. For precise edits,
   use the `t` field or the numeric value field. Click **×** or press Delete
   or Backspace on the focused dot to remove it. Each track keeps at least
   one keyframe.
3. Set `frames`, `fps`, `hold` and easing under **Playback**. Use the easing
   dropdown on a track to override the global curve. Select a keyframe to
   set easing for the interval from that keyframe to the next. Numeric values
   interpolate component by component using curves from
   `geomotif.core.spacing` (`linear`, `quadratic`, `cubic`, `sinusoidal`,
   `exponential`, `circular`). Values of type `bool`, `Literal` and `str`
   change at the next keyframe.
4. Press play to preview. Dragging the scrubber pauses playback so you can
   inspect a frame. Under **Motion overlays**, draw-on reveals the strokes
   and spin rotates the whole drawing.

Explorer prepares frames in `requestAnimationFrame` batches and shows a
progress bar while it renders. Picking another motif in Animate starts a
fresh timeline.

Use the export row to download a GIF or the timeline spec. A shared
animation URL opens directly in Animate with the timeline loaded. Its
`a=` fragment stores the animation recipe compressed with `lz-string`
alongside the still `m=` fragment. If the URL is too long, Share copies
the JSON spec for the CLI's `--animation` flag.

## Round-trip with the CLI

Use the copied command for a still, or download a spec to render a still or
animation locally.

```bash
# A still the share URL points at:
geomotif render rose --n 5 --d 6 --out rose.svg

# An animation the share URL encodes:
geomotif render --out anim.gif --animation spec.json
```

Use `--spec` for a still spec and `--animation` for a timeline spec.
`geomotif render <motif> --out x.gif --animation spec.json` produces the
same GIF as Explorer when both use the same geomotif version.

## Browser limits

- The `voronoi` family needs SciPy. Render those motifs locally in an
  environment with the SciPy extra.
- On touch devices you can scrub and play the timeline. To edit it, open
  Explorer on a desktop and use the track's `+` or the keyframe editor.

<div class="cta-row" markdown>
[Open the explore stage &rarr;](../explore/){ .md-button .md-button--primary }
</div>
