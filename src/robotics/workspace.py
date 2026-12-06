"""Qt workspace for offline planning, playback and optional read-only ABB telemetry."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from threading import Event
from time import monotonic

import numpy as np
from PySide6.QtCore import QObject, Property, QTimer, QUrl, Signal, Qt
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog,
                               QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QProgressBar,
                               QPushButton, QVBoxLayout, QWidget)

from src.config.paths import QML_DIR
from src.geometry.cutting import world_bounds
from .assembly import DEFAULT_STATIONS, part_frame, ordered_parts
from .kinematics import Kinematics, pose
from .model import DEFAULT, load_model
from .motion import equipment, payload_pose, plan_cycle
from .rapid import generate_rapid
from .rws import read_virtual_controller


class SceneState(QObject):
    changed = Signal()
    cellChanged = Signal()
    assemblyChanged = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.values = {}
        self.cell_values = {}
        self.assembly_values = {}

    @Property('QVariantMap', notify=changed)
    def frame(self):
        return self.values

    @Property('QVariantMap', notify=cellChanged)
    def cell(self):
        return self.cell_values

    @Property('QVariantMap', notify=assemblyChanged)
    def assembly(self):
        return self.assembly_values

    def update(self, cell, assembly, **data):
        if self.cell_values != cell:
            self.cell_values = cell
            self.cellChanged.emit()
        if self.assembly_values != assembly:
            self.assembly_values = assembly
            self.assemblyChanged.emit()
        self.values = data
        self.changed.emit()


def xyz(value):
    return [float(v) for v in value]


def row(transform, size, **data):
    quaternion = transform.rotation.as_quat()
    return dict(p=xyz(transform.position), q=xyz(quaternion), size=xyz(size), **data)


class SimulationWorkspace(QWidget):
    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.model = DEFAULT
        self.stations = DEFAULT_STATIONS
        self.tools = {'gripper': pose((180, 0, 0)), 'nail gun': pose((160, -110, 0), (0, 0, -90))}
        self.plan = None
        self.future = self.rws_future = None
        self.cancelled = Event()
        self.executor = ThreadPoolExecutor(max_workers=2)
        executor = self.executor
        self.destroyed.connect(lambda: executor.shutdown(wait=False, cancel_futures=True))
        self.elapsed = 0
        self.running = False
        self.start_when_ready = False
        self.advance_when_ready = False
        self.speed_factor = 1.0
        self.last_tick = monotonic()
        self.parts, self.nails = (), ()
        self.transforms = {}
        self.mesh_rows = []
        layout = QVBoxLayout(self)
        heading = QHBoxLayout()
        heading.addWidget(QLabel('ABB Robotics Simulation'))
        heading.addStretch()
        self.model_label = QLabel(self.model.name)
        heading.addWidget(self.model_label)
        layout.addLayout(heading)
        options = QHBoxLayout()
        self.button(options, 'Import Robot…', self.import_robot)
        self.button(options, 'Configure Cell…', self.configure)
        self.button(options, 'Virtual Controller…', self.connect_controller)
        self.export_button = self.button(options, 'Export RAPID…', self.export)
        options.addStretch()
        layout.addLayout(options)
        self.state = SceneState(self)
        self.view = QQuickWidget(self)
        self.view.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.view.rootContext().setContextProperty('simulationState', self.state)
        self.view.setSource(QUrl.fromLocalFile(str(QML_DIR / 'viewers' / 'RobotSimulation.qml')))
        layout.addWidget(self.view, 1)
        toolbar = QHBoxLayout()
        self.button(toolbar, 'Start Simulation', self.start)
        self.button(toolbar, 'Pause', self.pause)
        self.button(toolbar, 'Stop', self.stop)
        self.button(toolbar, 'Reset', self.reset)
        self.button(toolbar, 'Step Backward', lambda: self.step(-1))
        self.button(toolbar, 'Step Forward', lambda: self.step(1))
        toolbar.addStretch()
        toolbar.addWidget(QLabel('Speed'))
        speed = QDoubleSpinBox()
        speed.setRange(.1, 8)
        speed.setSingleStep(.25)
        speed.setValue(1)
        speed.setSuffix('×')
        speed.valueChanged.connect(lambda value: setattr(self, 'speed_factor', value))
        toolbar.addWidget(speed)
        layout.addLayout(toolbar)
        self.progress = QProgressBar()
        self.progress.setRange(0, 1000)
        layout.addWidget(self.progress)
        self.operation = QLabel()
        self.warning = QLabel()
        self.telemetry = QLabel()
        for label in (self.operation, self.warning, self.telemetry):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            layout.addWidget(label)
        self.warning.setStyleSheet('color: #ffb477')
        self.timer = QTimer(self, interval=40)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.controller.partsChanged.connect(self.invalidate)
        self.reset()

    @staticmethod
    def button(layout, name, action):
        button = QPushButton(name)
        button.clicked.connect(action)
        layout.addWidget(button)
        return button

    def invalidate(self):
        self.cancelled.set()
        self.future = None
        self.plan = None
        self.reset()

    def snapshot(self):
        self.parts = self.controller.snapshot_parts()
        self.nails = tuple(dict(nail) for nail in self.controller.nails)
        self.bounds = {part.id: world_bounds(part) for part in self.parts}
        self.parts = ordered_parts(self.parts, self.bounds)
        self.mesh_rows = [part.as_dict() for part in self.parts]
        self.datum = min((box[1][0] for box in self.bounds.values()), default=0)
        self.transforms = {part.id: part_frame(part, self.stations[2], self.datum) for part in self.parts}

    def start(self):
        if self.plan and self.elapsed < self.plan.seconds:
            self.running = True
            return
        if self.plan and not self.plan.error:
            self.elapsed = 0
            self.running = True
            return
        self.prepare(True)

    def prepare(self, start):
        if self.future:
            self.start_when_ready |= start
            self.advance_when_ready = not self.start_when_ready
            return
        self.snapshot()
        self.cancelled = Event()
        self.planning_progress = [0, 0]
        self.start_when_ready = start
        self.advance_when_ready = not start
        self.future = self.executor.submit(plan_cycle, self.model, self.stations, dict(self.tools),
                                           self.parts, self.nails, self.cancelled.is_set, self.planning_progress)
        self.operation.setText('Planning assembly and checking clearance…')

    def pause(self):
        self.running = False
        self.start_when_ready = False
        self.advance_when_ready = False

    def stop(self):
        self.pause()
        if self.future:
            self.cancelled.set()
            self.future = None
        self.elapsed = 0
        self.refresh()

    def reset(self):
        self.stop()
        self.snapshot()
        self.refresh()

    def boundaries(self):
        return np.r_[0, np.cumsum([operation.duration for operation in self.plan.operations])]

    def step(self, direction):
        self.pause()
        if not self.plan:
            if direction > 0:
                self.prepare(False)
            return
        ends = self.boundaries()
        if direction > 0:
            upcoming = ends[ends > self.elapsed + 1e-7]
            if upcoming.size:
                self.elapsed = upcoming[0]
        else:
            earlier = ends[ends < self.elapsed - 1e-7]
            self.elapsed = earlier[-1] if earlier.size else 0
        self.refresh()

    def tick(self):
        now = monotonic()
        dt, self.last_tick = now - self.last_tick, now
        if self.rws_future and self.rws_future.done():
            try:
                response = self.rws_future.result()
                joints = ', '.join(f'{value:.2f}°' for value in response['joints'])
                status = ', '.join(response['controller'].values())
                rapid = ', '.join(response['rapid'].values())
                self.telemetry.setText(f'Virtual Controller · {joints}\n{status} · RAPID {rapid}')
            except Exception as error:
                self.telemetry.setText(f'Virtual Controller · {error}')
            self.rws_future = None
        if self.future and not self.future.done():
            done, total = self.planning_progress
            if total:
                self.operation.setText(f'Planning assembly and checking clearance? {done}/{total} waypoints')
        if self.future and self.future.done():
            try:
                self.plan = self.future.result()
            except Exception as error:
                QMessageBox.warning(self, 'Simulation planning', str(error))
            self.future = None
            self.running = bool(self.plan and self.start_when_ready)
            if self.plan and self.advance_when_ready and self.plan.operations:
                self.elapsed = self.plan.operations[0].duration
            self.refresh()
        if self.running and self.plan:
            self.elapsed = min(self.plan.seconds, self.elapsed + dt * self.speed_factor)
            self.running = self.elapsed < self.plan.seconds
            self.refresh()

    def refresh(self):
        joints = np.deg2rad(self.model.home)
        completed = []
        carrying = None
        fired = []
        tool_name = 'gripper'
        label = 'Ready to plan the current project'
        error = ''
        if self.plan:
            targets = self.plan.targets
            ends = self.boundaries()
            index = min(len(self.plan.operations), max(0, int(np.searchsorted(ends, self.elapsed + 1e-8, side='right') - 1)))
            for operation in self.plan.operations[:index]:
                step = operation.step
                if step.action == 'pick':
                    carrying = (step.part, step.grip)
                elif step.action == 'place':
                    completed.append(step.part.id)
                    carrying = None
                elif step.action == 'fire':
                    fired.append(step.nail)
                joints, tool_name = operation.samples[-1], step.tool
            if index < len(self.plan.operations):
                operation = self.plan.operations[index]
                ratio = max(0.0, min(1.0, (self.elapsed - ends[index]) / operation.duration))
                progress = min(len(operation.samples) - 1e-8, ratio * len(operation.samples))
                sample = int(progress)
                start = operation.samples[sample - 1] if sample else joints
                joints = start + (progress - sample) * (operation.samples[sample] - start)
                tool_name = operation.step.tool
                label = operation.step.label
                error = operation.warning
            else:
                label = 'Simulation stopped at a blocked move' if self.plan.error else 'Assembly complete'
            error = self.plan.error or error
            self.progress.setValue(round(1000 * index / max(targets, 1)))
            label = f'{label}   ·   {len(completed)}/{len(self.parts)} parts   ·   {len(fired)}/{len(self.nails)} nails   ·   {self.plan.seconds:.1f} s planned'
        else:
            self.progress.setValue(0)
        self.operation.setText(label)
        self.warning.setText(error)
        self.export_button.setEnabled(bool(self.plan and self.plan.operations and not self.plan.error))
        frames, tcp = Kinematics(self.model, self.stations[0].frame, self.tools[tool_name]).forward(joints)
        links = []
        positions = [frame.position for frame in frames]
        for index, (start, end) in enumerate(zip(positions, positions[1:])):
            radius = self.model.radii[index]
            mesh = self.model.meshes[index]
            links.append(dict(a=xyz(start), b=xyz(end), r=float(radius), mesh=QUrl.fromLocalFile(str(mesh)).toString() if mesh else '',
                              q=xyz(frames[index + 1].rotation.as_quat())))
        wood = [row(self.transforms[part.id], (part.length, part.thickness, part.width), **metadata)
                for part, metadata in zip(self.parts, self.mesh_rows) if part.id in completed]
        payload = {}
        if carrying:
            part, grip = carrying
            transform = payload_pose(tcp, grip)
            metadata = self.mesh_rows[self.parts.index(part)]
            payload = row(transform, (part.length, part.thickness, part.width), **metadata)
        else:
            next_stock = next(((p, meta) for p, meta in zip(self.parts, self.mesh_rows) if p.id not in completed), None)
            if next_stock:
                part, metadata = next_stock
                from .kinematics import compose

                stock = compose(self.stations[1].frame, pose((0, part.y - self.bounds[part.id][1][0], 0)))
                payload = row(stock, (part.length, part.thickness, part.width), **metadata)
        fixture = self.stations[2].frame
        fasteners = []
        for nail in fired:
            center = fixture.position + fixture.rotation.apply((nail['x'], nail['y'] - self.datum, nail['z']))
            normal = fixture.rotation.apply((nail['nx'], nail['ny'], nail['nz']))
            fasteners.append(dict(nail, x=float(center[0]), y=float(center[1]), z=float(center[2]),
                                  nx=float(normal[0]), ny=float(normal[1]), nz=float(normal[2]), visible=True))
        cell = dict(benches=[row(o.pose, o.half_size * 2, name=o.name) for o in equipment(self.stations)],
                    base=xyz(frames[0].position), stationLabels=[dict(name=s.name, p=xyz(s.xyz)) for s in self.stations])
        self.state.update(cell, dict(wood=wood, fasteners=fasteners), links=links, payload=payload,
                          flange=xyz(frames[-1].position), tip=xyz(tcp.position), tool=tool_name)

    def import_robot(self):
        name, _ = QFileDialog.getOpenFileName(self, 'Import Licensed Robot Description', '', 'Robot description (*.json)')
        if name:
            try:
                self.model = load_model(name)
                self.model_label.setText(self.model.name)
                self.invalidate()
            except (ValueError, OSError, KeyError, TypeError) as error:
                QMessageBox.warning(self, 'Robot model', str(error))

    def configure(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Configure Robot Cell')
        layout = QVBoxLayout(dialog)
        form = QFormLayout()
        layout.addLayout(form)

        def numbers(label, values, angular=False):
            line = QHBoxLayout()
            controls = []
            for value in values:
                field = QDoubleSpinBox()
                field.setRange(-360 if angular else -15000, 360 if angular else 15000)
                field.setValue(value)
                line.addWidget(field)
                controls.append(field)
            form.addRow(label, line)
            return controls

        station_fields = [(numbers(f'{s.name} ? X / Y / Z', s.xyz),
                           numbers('Rotation ? X / Y / Z', (s.pitch, s.yaw, s.roll), True))
                          for s in self.stations]
        tcp_fields = {name: (numbers(f'{name} TCP · X / Y / Z', tcp.position),
                             numbers('TCP rotation · X / Y / Z', tcp.rotation.as_euler('xyz', degrees=True), True))
                      for name, tcp in self.tools.items()}
        joints = [numbers(f'Joint {i} · min / max / home (°)', (*limit, home), True)
                  for i, (limit, home) in enumerate(zip(self.model.limits, self.model.home), 1)]
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec():
            values = lambda fields: tuple(field.value() for field in fields)
            joint_settings = [values(group) for group in joints]
            if any(low >= high or not low <= home <= high for low, high, home in joint_settings):
                QMessageBox.warning(self, 'Joint limits', 'Set a valid minimum, maximum and home position for every joint.')
                return
            self.model = replace(self.model, limits=tuple((low, high) for low, high, _ in joint_settings),
                                 home=tuple(home for _, _, home in joint_settings))
            self.stations = tuple(replace(s, xyz=values(position), pitch=angles[0].value(),
                                          yaw=angles[1].value(), roll=angles[2].value())
                                  for s, (position, angles) in zip(self.stations, station_fields))
            self.tools = {name: pose(values(fields[0]), values(fields[1])) for name, fields in tcp_fields.items()}
            self.invalidate()

    def connect_controller(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Read ABB Virtual Controller')
        form = QFormLayout(dialog)
        version = QComboBox()
        version.addItem('IRC5 / RobotWare 6', '1')
        version.addItem('OmniCore / RobotWare 7', '2')
        address, user, password, unit, ca = (QLineEdit() for _ in range(5))
        address.setPlaceholderText('https://localhost:443')
        unit.setText('ROB_1')
        password.setEchoMode(QLineEdit.EchoMode.Password)
        ca.setPlaceholderText('Optional trusted CA PEM path')
        form.addRow('Controller family', version)
        for label, field in zip(('Address', 'Username', 'Password', 'Mechanical unit', 'CA certificate'),
                                (address, user, password, unit, ca)):
            form.addRow(label, field)
        acknowledgement = QCheckBox('This address is a RobotStudio Virtual Controller')
        form.addRow(acknowledgement)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        accept = buttons.button(QDialogButtonBox.StandardButton.Ok)
        accept.setEnabled(False)
        acknowledgement.toggled.connect(accept.setEnabled)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() and not self.rws_future:
            self.telemetry.setText('Reading Virtual Controller status…')
            self.rws_future = self.executor.submit(read_virtual_controller, address.text().strip(), user.text(),
                                                   password.text(), version.currentData(), unit.text(), ca.text() or None)

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Export RobotStudio RAPID', 'PalletRehearsal.mod', 'RAPID (*.mod)')
        if path:
            try:
                Path(path).write_text(generate_rapid(self.plan, self.stations[0].frame, self.tools), encoding='ascii')
            except (ValueError, OSError) as error:
                QMessageBox.warning(self, 'RAPID export', str(error))
