# Pallet Builder Pro

Install the dependencies and start the application:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

The central workspace embeds a Qt Quick 3D viewer. Drag to orbit, use the middle mouse button or Pan tool to pan, and scroll to zoom. Select a component to edit its dimensions, duplicate it, or delete it. The viewer requires a graphics driver supported by Qt Quick 3D.

The current scene is an early 3D implementation: its boards use generated beveled geometry and a base-color texture, but it does not yet include complete PBR maps, complete dimension annotations or fasteners.

The action card can refresh the live model and export a PDF report. STEP export uses CadQuery from `requirements.txt`; it exports the pallet components as a compound of rectangular solids in millimetres.

The Four-Way and Two-Way template buttons load their component geometry from `default/four_way.xml` and `default/two_way.xml`. Selecting either template replaces the current model; Undo restores it. Perimeter and Reversible Two-Way currently only apply their existing footprint presets because no XML layouts are available for them.
