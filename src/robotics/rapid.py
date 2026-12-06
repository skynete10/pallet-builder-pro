"""Offline RobotStudio RAPID export; simulated operations emit no hardware I/O."""
from math import floor
import numpy as np
from scipy.spatial.transform import Rotation

from .kinematics import Pose

ABB_AXES = Rotation.from_euler('x', 90, degrees=True)


def abb_frame(target):
    return Pose(ABB_AXES.apply(target.position), ABB_AXES * target.rotation * ABB_AXES.inv())


def pose_literal(target):
    xyz = ','.join(f'{value:.5f}' for value in target.position)
    x, y, z, w = target.rotation.as_quat()
    return f'[{xyz}],[{w:.8f},{x:.8f},{y:.8f},{z:.8f}]'


def generate_rapid(plan, base, tools):
    if plan.error or not plan.operations:
        raise ValueError('Complete a collision-checked simulation plan before exporting.')
    module = ['MODULE PalletRehearsal', '    ! RobotStudio rehearsal; verify robot model and tool frames in the VC.',
              '    PERS bool permitVirtualRehearsal := FALSE;']
    body = ['    PROC main()', '        IF NOT permitVirtualRehearsal THEN', '            RETURN;', '        ENDIF']
    names = {'gripper': 'simGripper', 'nail gun': 'simNailer'}
    for category, tcp in tools.items():
        module.append(f'    PERS tooldata {names[category]} := [TRUE,[{pose_literal(abb_frame(tcp))}],'
                      '[1,[0,0,1],[1,0,0,0],0,0,0]];')
    for index, operation in enumerate(plan.operations, 1):
        step = operation.step
        relative = Pose(base.rotation.inv().apply(step.target.position - base.position),
                        base.rotation.inv() * step.target.rotation)
        angles = np.rad2deg(operation.samples[-1])
        turn = ','.join(str(floor(angles[axis] / 90)) for axis in (0, 3, 5))
        external = '[9E9,9E9,9E9,9E9,9E9,9E9]'
        module.append(f'    CONST robtarget p{index} := [{pose_literal(abb_frame(relative))},[{turn},0],{external}];')
        if step.linear:
            body.append(f'        MoveL p{index},v250,fine,{names[step.tool]};')
        else:
            angles_literal = ','.join(f'{value:.5f}' for value in angles)
            module.append(f'    CONST jointtarget j{index} := [[{angles_literal}],{external}];')
            body.append(f'        MoveAbsJ j{index},v400,fine,{names[step.tool]};')
        if step.action in ('pick', 'place', 'tool', 'fire'):
            body.append(f'        ! Simulated {step.action}: configure a RobotStudio station event if needed.')
    return '\n'.join([*module, *body, '    ENDPROC', 'ENDMODULE', ''])
