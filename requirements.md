# Pallet Builder Pro: Current Features

Pallet Builder Pro is a desktop application for designing and inspecting wooden pallets. Dimensions are entered and displayed in millimetres.

## Pallet design

- Start from the Four-Way, Two-Way, Perimeter, or Reversible 2-Way XML template.
- Generate a custom pallet by specifying its length, width, height, block count, and orientation.
- Add custom layers of boards, blocks, or stringers. Configure object dimensions, count, placement, and orientation.
- Edit a pallet's overall dimensions and edit the number of components in a current layer.
- Clear the pallet and undo the clear operation.

## Component editing

- Select a component to edit its length, width, height, material, or color in the properties panel.
- Select multiple objects across layers with Shift-click. A normal click selects one object; clicking empty space or pressing Escape clears the selection. Ctrl+A selects all visible objects in the active viewer.
- Edit dimensions and appearance for a selection; move, rotate, resize, or align selected objects. Copy, paste, and delete selected objects with the standard keyboard shortcuts.
- Align selected objects with the left, right, front, or back edge of an adjacent layer. The reference can be chosen when layers exist both above and below.
- Board length and width edits attempt to preserve existing border alignment and redistribute boards. Height edits snap to an overlapping board below, or above when no valid board is below. Invalid placements can be rejected when they would cause overlaps or overhangs.
- Undo and redo supported editing operations, including group edits.

Custom Panel and Layer generation fields configure new geometry; changing those fields does not resize the currently selected object.

## Viewing and measurement

- Inspect the pallet in an interactive 3D viewer with orbit, pan, zoom, fit, reset, and front, top, right, and isometric camera views.
- Switch between Realistic, CAD, and Exploded display modes. Adjust the scene surface, glass platform, lighting, shadows, and reflections.
- Open a synchronized 2D top view with dimensions, block outlines, grid, zoom, pan, and textured or wireframe display. Both viewers show the current selection.
- Use the 3D measurement tool to measure between two picked points. The selected component's dimension is also shown in the 3D view.
- View pallet dimensions, component counts, and estimated weight in the generated report. Weight is estimated from component volume using a wood density of 500 kg/m³.

## Nails

- Place nails on wooden components in the 3D viewer, with a placement preview and configurable nail dimensions and head style.
- Show or hide nails in the viewer. Nail placement is checked against component geometry.

## Projects and exports

- Save pallet geometry as an XML project in the local pallet library, organized by date, and reopen saved projects.
- Browse the library with previews and delete saved projects or folders.
- Export a PDF report containing specifications and component dimensions.
- A STEP exporter can produce a compound of rectangular solids using CadQuery, but it is not currently connected to a visible application control.

## Preferences

- Choose English, Italian, or French for the interface.
- Set default counts and dimensions for generated boards, blocks, and stringers.

## Current limitations

- XML project files save component geometry and appearance, but do not currently save nails or all custom layer relationships. Opening a project can therefore lose those details.
- Group resizing across multiple layers is checked layer by layer and may reject a change that would be valid only after all layers have changed together.
- The application has no layer tree. Selection is shared between the 3D and 2D viewers and the properties panel.
- Weight is an estimate, not a structural or load-capacity calculation. The application does not certify a pallet design.
- The 3D viewer requires a graphics environment supported by Qt Quick 3D.

## Running the application

Install the Python dependencies listed in `requirements.txt`, then run `python app.py`. The dependencies include PySide6, QtAwesome, and CadQuery.
