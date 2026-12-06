from dataclasses import replace
import unittest

import numpy as np
from PySide6.QtWidgets import QApplication

from src.core.nails import NailSettings, NailingAssembly, attached_nail
from src.main import MainWindow
from src.models.pallet import Component
from src.robotics.assembly import DEFAULT_STATIONS, make_sequence
from src.robotics.kinematics import Kinematics, pose
from src.robotics.model import DEFAULT
from src.robotics.motion import plan_cycle
from src.robotics.rapid import generate_rapid


def workpiece():
    return [
        Component('deck', 'Deck', 'board', 320, 240, 20, 0, 30, 0, layer='top', angle=15),
        Component('base', 'Base', 'board', 300, 240, 20, 0, 10, 0, layer='bottom'),
    ]


def fastener(parts, from_top=True):
    assembly = NailingAssembly(parts)
    direction, layers, y, normal = (('top', ('top', 'bottom'), 40, 1) if from_top
                                     else ('bottom', ('bottom', 'top'), 0, -1))
    settings = NailSettings(direction, layers)
    parent = parts[0] if from_top else parts[1]
    placement = assembly.resolve(parent.id, 75 if from_top else -100, y, 0, normal, settings)
    return attached_nail(parent, placement, settings).as_dict(parent)


class RobotSimulationTests(unittest.TestCase):
    tools = {'gripper': pose((180, 0, 0)), 'nail gun': pose((160, -110, 0), (0, 0, -90))}

    def test_forward_inverse_and_reachability(self):
        engine = Kinematics(DEFAULT, DEFAULT_STATIONS[0].frame, self.tools['gripper'])
        joints = np.deg2rad(DEFAULT.home)
        _, target = engine.forward(joints)
        solution, _ = engine.inverse(target, joints + .04)
        _, actual = engine.forward(solution)
        np.testing.assert_allclose(actual.position, target.position, atol=1.7)
        self.assertLess((actual.rotation.inv() * target.rotation).magnitude(), .012)
        with self.assertRaisesRegex(ValueError, 'outside robot reach'):
            engine.inverse(pose((12000, 50, 0)), joints)

    def test_assembly_uses_layer_order_and_bottom_axis(self):
        parts = workpiece()
        nail = fastener(parts, False)
        steps, _ = make_sequence(parts, [nail], DEFAULT_STATIONS)
        self.assertEqual([s.part.id for s in steps if s.action == 'place'], ['base', 'deck'])
        fire = next(s for s in steps if s.action == 'fire')
        self.assertEqual(fire.nail['parent_id'], 'base')
        np.testing.assert_allclose(fire.target.rotation.apply([1, 0, 0]), [0, 1, 0], atol=1e-7)

    def test_top_nailing_cycle_and_offline_export(self):
        parts = workpiece()
        plan = plan_cycle(DEFAULT, DEFAULT_STATIONS, self.tools, parts, [fastener(parts)])
        self.assertFalse(plan.error)
        self.assertEqual(len(plan.operations), plan.targets)
        self.assertEqual(sum(op.step.action == 'fire' for op in plan.operations), 1)
        output = generate_rapid(plan, DEFAULT_STATIONS[0].frame, self.tools)
        self.assertIn('permitVirtualRehearsal := FALSE', output)
        self.assertIn('CONST robtarget', output)
        self.assertIn('MoveL', output)
        self.assertNotIn('SetDO', output)
        blocked = (*DEFAULT_STATIONS[:1], replace(DEFAULT_STATIONS[1], xyz=(16000, 420, -940)),
                   *DEFAULT_STATIONS[2:])
        unreachable = plan_cycle(DEFAULT, blocked, self.tools, parts, [])
        self.assertIn('outside robot reach', unreachable.error)
        with self.assertRaises(ValueError):
            generate_rapid(unreachable, DEFAULT_STATIONS[0].frame, self.tools)

    def test_bottom_nailing_cycle_clears_underside_fixture(self):
        parts = workpiece()
        plan = plan_cycle(DEFAULT, DEFAULT_STATIONS, self.tools, parts, [fastener(parts, False)])
        self.assertFalse(plan.error)
        self.assertEqual(len(plan.operations), plan.targets)
        self.assertEqual(sum(op.step.action == 'fire' for op in plan.operations), 1)

    def test_simulation_navigation_reuses_designer_project(self):
        app = QApplication.instance() or QApplication([])
        window = MainWindow()
        self.addCleanup(window.close)
        designer = window.viewer
        window.title_bar.navigation.button(3).click()
        simulation = window.robot_simulation
        self.assertIs(simulation.controller, designer.controller)
        self.assertIs(window.pages.currentWidget(), simulation)
        self.assertEqual(simulation.view.errors(), [])
        self.assertEqual(len(simulation.parts), len(designer.controller.parts))
        window.title_bar.navigation.button(0).click()
        self.assertEqual(window.pages.currentIndex(), 0)
        self.assertIs(window.viewer, designer)
        app.processEvents()
