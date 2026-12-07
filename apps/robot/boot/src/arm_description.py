# Copyright 2026 Mumtahin Farabi
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.


import xml.etree.ElementTree as ElementTree

from robot_boot.launch_policy import write_tempfile
from robot_machines.machine import KINOVA_LINK6_MODEL, TSURU_MODEL
import xacro

ARM_CONTROLLERS = {
    KINOVA_LINK6_MODEL: ['joint_trajectory_controller'],
    TSURU_MODEL: ['tsuru_gripper_controller'],
}
GRIPPER_CONTROLLERS = {'robotiq_2f_85': ['robotiq_gripper_controller']}
SIM_GAZEBO_BY_TARGET = {'gazebo': 'true', 'hardware': 'false'}


def origin_element(arm):
    xyz = ' '.join(str(value) for value in arm.xyz)
    rpy = ' '.join(str(value) for value in arm.rpy)
    return f'<origin xyz="{xyz}" rpy="{rpy}"/>'


def kinova_link6_xacro_fragment(arm, sim_gazebo, _namespace):
    return f"""
  <xacro:include filename="$(find link6_description)/urdf/link6_macro.xacro"/>
  <xacro:link6 parent="{arm.parent}" prefix="{arm.name}_" robot_ip="" gripper="{arm.gripper_model}"
               sim_gazebo="{sim_gazebo}">
    {origin_element(arm)}
  </xacro:link6>
  <xacro:include filename="$(find link6_description)/urdf/link6_end_effector.xacro"/>
  <xacro:link6_end_effector prefix="{arm.name}_" gripper="{arm.gripper_model}"
                            sim_gazebo="{sim_gazebo}"/>"""


def tsuru_xacro_fragment(arm, sim_gazebo, namespace):
    return f"""
  <xacro:include filename="$(find robot_description)/urdf/tsuru/tsuru.urdf.xacro"/>
  <xacro:tsuru name="{arm.name}" parent="{arm.parent}" sim_gazebo="{sim_gazebo}"
               namespace="{namespace}">
    {origin_element(arm)}
  </xacro:tsuru>"""


ARM_XACRO_FRAGMENTS = {
    KINOVA_LINK6_MODEL: kinova_link6_xacro_fragment,
    TSURU_MODEL: tsuru_xacro_fragment,
}


def write_urdf_file_with_arms(urdf_path, arms, target, namespace=''):
    if not arms:
        return urdf_path
    arm_xacro_fragments = ''.join(
        ARM_XACRO_FRAGMENTS[arm.model](arm, SIM_GAZEBO_BY_TARGET[target], namespace)
        for arm in arms)
    robot_name = ElementTree.parse(urdf_path).getroot().get('name')
    wrapper_xacro = (
        f'<robot name="{robot_name}" xmlns:xacro="http://www.ros.org/wiki/xacro">\n'
        f'  <xacro:include filename="{urdf_path}"/>{arm_xacro_fragments}\n'
        '</robot>\n')
    document = xacro.parse(wrapper_xacro)
    xacro.init_stacks(None)
    xacro.process_doc(document)
    return write_tempfile(document.toprettyxml(indent='  '), '.urdf')


def arm_controllers(arm):
    gripper_controllers = GRIPPER_CONTROLLERS[arm.gripper.model] if arm.gripper else []
    return ARM_CONTROLLERS[arm.model] + gripper_controllers


def arm_controller_parameters_files(bl, arm):
    models = [arm.model] + ([arm.gripper.model] if arm.gripper else [])
    return [bl.find('robot_control', f'{model}.yaml') for model in models]
