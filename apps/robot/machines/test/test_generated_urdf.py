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


import os
import re
import xml.etree.ElementTree as ElementTree

import pytest

from robot_machines.machine import load_machine, machine_names

ROBOT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
URDF_DECIMALS = 4
PLACEMENT_TOLERANCE_METERS = 10.0 ** -URDF_DECIMALS
SENSOR_LINK_PATTERN = re.compile(r'(camera_\d+|imu_\d+|gps)_link')


def generated_machine_names():
    return [name for name in machine_names() if not load_machine(name).is_arm_only]


def configured_cameras(machine_name):
    return [camera for camera in load_machine(machine_name).sensors.camera
            if camera.launch_enabled and camera.urdf_enabled]


def joint_origins(urdf_path):
    origins = {}
    for joint in ElementTree.parse(urdf_path).getroot().iter('joint'):
        child = joint.find('child')
        origin = joint.find('origin')
        if child is None or origin is None:
            continue
        origins[child.get('link')] = [
            float(value) for value in origin.get('xyz', '0 0 0').split()]
    return origins


@pytest.mark.parametrize('machine_name', generated_machine_names())
def test_every_machine_has_a_generated_urdf(machine_name):
    for urdf_filename in ('robot.urdf', 'robot.sim.urdf'):
        path = os.path.join(ROBOT_ROOT, 'mech', 'urdf', machine_name, urdf_filename)
        assert os.path.isfile(path), (
            f'{machine_name}/{urdf_filename} missing — rerun the assembly generator')


@pytest.mark.parametrize('machine_name', generated_machine_names())
def test_camera_joint_matches_the_configured_placement(machine_name):
    """robot.yaml owns sensor placement, so a stale URDF must not pass silently."""
    cameras = configured_cameras(machine_name)
    if not cameras:
        return
    for urdf_filename in ('robot.urdf', 'robot.sim.urdf'):
        origins = joint_origins(
            os.path.join(ROBOT_ROOT, 'mech', 'urdf', machine_name, urdf_filename))
        for index, camera in enumerate(cameras):
            link = f'camera_{index}_link'
            assert link in origins, f'{machine_name}/{urdf_filename} has no {link}'
            for axis, configured in enumerate(camera.xyz):
                assert origins[link][axis] == pytest.approx(
                    configured, abs=PLACEMENT_TOLERANCE_METERS), (
                        f'{machine_name}/{urdf_filename} {link} disagrees with robot.yaml'
                        ' — rerun the assembly generator')


def configured_gps_and_imu_by_link(machine_name):
    sensors = load_machine(machine_name).sensors
    return ({f'imu_{index}_link': imu for index, imu in enumerate(sensors.imu)}
            | {'gps_link': gps for gps in sensors.gps})


def sensor_links(urdf_path):
    link_names = (link.get('name', '') for link in ElementTree.parse(urdf_path).getroot().iter('link'))
    return {name for name in link_names if SENSOR_LINK_PATTERN.fullmatch(name)}


@pytest.mark.parametrize('machine_name', generated_machine_names())
def test_sensor_links_match_the_configured_sensors(machine_name):
    listed_cameras = load_machine(machine_name).sensors.camera
    required_sensor_links = set(configured_gps_and_imu_by_link(machine_name)) | {
        f'camera_{index}_link' for index, camera in enumerate(listed_cameras)
        if camera.launch_enabled and camera.urdf_enabled}
    allowed_sensor_links = set(configured_gps_and_imu_by_link(machine_name)) | {
        f'camera_{index}_link' for index, _ in enumerate(listed_cameras)}
    for urdf_filename in ('robot.urdf', 'robot.sim.urdf'):
        generated_sensor_links = sensor_links(
            os.path.join(ROBOT_ROOT, 'mech', 'urdf', machine_name, urdf_filename))
        assert required_sensor_links <= generated_sensor_links, (
            f'{machine_name}/{urdf_filename} is missing sensor links from robot.yaml'
            ' — rerun the assembly generator')
        assert generated_sensor_links <= allowed_sensor_links, (
            f'{machine_name}/{urdf_filename} has sensor links robot.yaml no longer lists'
            ' — rerun the assembly generator')


@pytest.mark.parametrize('machine_name', generated_machine_names())
def test_gps_and_imu_joints_match_the_configured_placement(machine_name):
    for urdf_filename in ('robot.urdf', 'robot.sim.urdf'):
        origins = joint_origins(
            os.path.join(ROBOT_ROOT, 'mech', 'urdf', machine_name, urdf_filename))
        for link, sensor in configured_gps_and_imu_by_link(machine_name).items():
            assert origins.get(link) == pytest.approx(
                sensor.xyz, abs=PLACEMENT_TOLERANCE_METERS), (
                    f'{machine_name}/{urdf_filename} {link} disagrees with robot.yaml'
                    ' — rerun the assembly generator')
