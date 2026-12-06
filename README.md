# Pallet Builder Pro

Pallet Builder Pro is a Python and Qt desktop application for designing wooden pallets. It provides interactive 3D and 2D views, pallet templates, component editing, nail placement, XML project storage, and PDF reporting. See [requirements.md](requirements.md) for the current feature list and limitations.

## Installation and startup

Use Python with Qt Quick 3D support and a working desktop graphics environment.

```sh
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on Linux or `.venv\Scripts\activate` on Windows, then run:

```sh
python -m pip install -r requirements.txt
python app.py
```

`app.py` remains the application entry point. CadQuery is included in the dependencies for STEP export support; the exporter is not currently exposed by a visible control.

## Project layout

```text
app.py                    Application entry point
src/
  commands/               Undoable scene operations
  config/                 Resource paths, localization, theme and theme tokens
  controllers/            Qt scene controller and editing operations
  core/                   Layer operations, nails and XML project serialization
  geometry/
    alignment/            Board, support and layer alignment
    positioning/          Layer placement
    planar.py             Rotated footprints and overlap calculations
  models/                 Pallet components and generation
  rendering/              2D/3D viewers and Qt Quick 3D geometry
  selection/              Ordered component selection state
  ui/                     Widgets, dialogs, panels and toolbar styles
ui/qml/
  components/             Reusable viewer controls and overlays
  viewers/                3D scene
assets/                   Icons, images, cursors, flags and wood materials
templates/pallets/        Built-in pallet XML templates
pallets_lib/              Existing user-saved pallet projects
default_layer_blocks.json Existing user-editable layer defaults
tests/                    Model, UI and rendering-related tests
docs/                     Reference notes
```

`src/config/paths.py` resolves bundled resources and the existing project library relative to the project root. The library and layer-defaults file remain in their original locations so existing projects and settings continue to work. Qt application preferences continue to use their existing QSettings identifiers. XML project compatibility is unchanged.

The repository does not currently contain an AI or PyTorch pallet generator. No AI dependencies or placeholder modules are included.

## Tests

On a desktop, run the test suite with a `QApplication` created before discovery; some model tests use Qt and some tests create widgets:

```sh
python -c "import unittest; from PySide6.QtWidgets import QApplication; app = QApplication([]); result = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.discover('tests')); raise SystemExit(not result.wasSuccessful())"
```

For a headless Linux environment, prefix the command with `QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software`. This exercises model and widget tests but does not validate actual Qt Quick 3D rendering. A graphics-backed desktop is needed to inspect the 3D scene visually.
<<<<<<< HEAD
=======
## ABB Robotics Simulation

Open **Simulation** in the main navigation to plan and play back the open pallet project. **Configure Cell** sets station positions and rotations, joint limits, home angles and both tool center points. The default cell uses a generic six-axis model. The motion planner samples joint and Cartesian paths, checks geometry and stops at the first blocked move. An underside nail requires open access below the fixture. The estimated time includes the simulated tool operations.

**Import Robot** takes a local JSON description with six revolute joints. Supply `name`, a `license` reference, six 3D `offsets` in millimeters, six local unit `axes`, six `[min, max]` joint `limits` in degrees, six collision `radii` in millimeters, and six `home` joint angles in degrees. The optional `meshes` array contains six relative Qt Quick 3D `.mesh` paths or nulls. The model uses right-handed coordinates with Y up. Each offset precedes its joint rotation. Meshes use the resulting joint frame. Import any ABB assets under the terms of their license.

**Virtual Controller** reads joint angles, controller state and RAPID execution state on request. Select IRC5 with RobotWare 6 or OmniCore with RobotWare 7. The OmniCore connection requires trusted HTTPS. **Export RAPID** writes an offline RobotStudio rehearsal module after the internal plan succeeds. The module starts with its rehearsal flag off and contains no hardware I/O commands. Use a matching Virtual Controller, tool frames and station coordinates when testing it. Physical deployment requires separate commissioning, calibration, safety validation and operator authorization.
>>>>>>> 033156a (Update nail placement settings and improve UI design)
