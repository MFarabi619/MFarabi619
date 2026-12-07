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


from pathlib import Path

from machines import inventory, provisioning
from pyinfra.api import Config, Inventory, State
from pyinfra.api.connect import connect_all
from pyinfra.api.deploy import add_deploy
from pyinfra.api.exceptions import OperationError
from pyinfra.api.operations import run_ops
from pyinfra_cli.inventory import make_inventory_from_files
import pytest
from robot_machines.machine import load_machine, machine_names

MACHINES_DIRECTORY = Path(__file__).resolve().parents[1]
FAKE_HOST = '@fake/robot'

WIFI_PROFILE_RESPONSES = {
    'connection show openws-hotspot': [
        'connection.autoconnect-priority:100',
        'connection.autoconnect-retries:0',
        '802-11-wireless.powersave:disable',
    ],
    'connection show openws ': [
        'connection.autoconnect-priority:50',
        'connection.autoconnect-retries:0',
        '802-11-wireless.powersave:disable',
    ],
    'connection show dlink-8499': [
        'connection.autoconnect-retries:0',
        '802-11-wireless.powersave:disable',
    ],
    'connection show starlink': [
        'connection.autoconnect-retries:0',
        '802-11-wireless.powersave:disable',
    ],
    'command -v nmcli': ['/usr/bin/nmcli'],
}

STOCK_SERVICE_STATES = {
    'UnitFileState': [
        'Id=docker.service', 'UnitFileState=enabled', '',
        'Id=gpsd.service', 'UnitFileState=enabled', '',
        'Id=tailscaled.service', 'UnitFileState=disabled', '',
    ],
}

POCKETBEAGLE_HARDWARE_RESPONSES = {
    'echo present': ['present'],
    'robot-dir-pins': ['fdtoverlays /overlays/k3-am62-pocketbeagle2-robot-dir-pins.dtbo'],
    '/proc/swaps': ['Filename Type Size Used Priority', '/swapfile file 1048572 0 -2'],
}

BEAGLEYAI_HARDWARE_RESPONSES = {
    'echo present': ['present'],
    '/proc/device-tree/model': ['BeagleY-AI'],
    '/boot/firmware/extlinux/extlinux.conf': ['fdtoverlays /overlays/k3-am67a-beagley-ai.dtbo'],
    'idVendor': ['2bc5:0804 5000', '03e7:2485 480'],
    'fcntl': ['yes'],
}

STOCK_EXTLINUX_RESPONSES = {
    'LABEL JetsonIO': ['LABEL JetsonIO'],
    'DEFAULT': ['DEFAULT primary'],
    'OVERLAYS': ['\tOVERLAYS /boot/jetson-io-hdr40-user-custom.dtbo'],
    'APPEND': ['\tAPPEND ${cbootargs} root=PARTUUID=0 rw rootwait'],
}

JETSON_RESPONSES = {**WIFI_PROFILE_RESPONSES, **STOCK_EXTLINUX_RESPONSES}


FLEET_INVENTORY = make_inventory_from_files(str(MACHINES_DIRECTORY / 'inventory.py'))


def group_robot_names(group):
    return [host.name for host in FLEET_INVENTORY.get_group(group)]


def provisioned_commands(robot_name, fake_responses):
    robot_groups = {
        group: ([FAKE_HOST], FLEET_INVENTORY.get_group_data(group))
        for group in FLEET_INVENTORY.get_host(robot_name).groups}
    inventory = Inventory(([(FAKE_HOST, {
        **FLEET_INVENTORY.get_host_data(robot_name),
        'fake_delay': 0, 'fake_delay_jitter': 0, 'fake_responses': fake_responses,
    })], {}), **robot_groups)
    state = State(inventory=inventory, config=Config())
    connect_all(state)
    add_deploy(state, provisioning.robot_system)
    run_ops(state)
    return inventory.get_host(FAKE_HOST).connector.executed_commands


def test_every_hosted_robot_is_in_exactly_one_board_family():
    board_families = ('jetsons', 'raspberry_pis', 'beagles')
    for robot_name in machine_names():
        if not load_machine(robot_name).system.hosts:
            continue
        families = [family for family in board_families
                    if robot_name in group_robot_names(family)]
        assert len(families) == 1, f'{robot_name} is in {families}'


def test_robot_host_data_names_real_robots():
    assert set(inventory._ROBOT_HOST_DATA) <= set(machine_names())


def test_network_manager_covers_jetsons_and_raspberry_pis():
    assert sorted(group_robot_names('network_manager')) == sorted(
        group_robot_names('jetsons') + group_robot_names('raspberry_pis'))


@pytest.mark.parametrize(('robot_name', 'installed_overlay_name'), [
    ('jiro', 'tegra234-p3767-0000+p3509-a02-hdr40-pwm.dtbo'),
    ('saburo', 'tegra234-p3767-0000+p3509-a02-gpio-outputs.dtbo'),
])
def test_jetson_boots_its_own_header_overlay(robot_name, installed_overlay_name):
    commands = provisioned_commands(robot_name, JETSON_RESPONSES)
    assert any(f'/boot/{installed_overlay_name}' in command for command in commands)
    assert any('DEFAULT JetsonIO' in command for command in commands)
    assert any(
        command.startswith('sed') and 'OVERLAYS' in command and installed_overlay_name in command
        for command in commands)
    assert any('usbcore.autosuspend=-1' in command for command in commands)
    assert 'touch /var/run/reboot-required' in commands


def test_jetson_overlays_never_cross_robots():
    assert not any(
        'gpio-outputs' in command for command in provisioned_commands('jiro', JETSON_RESPONSES))


def test_raspberry_pi_gets_pwm_overlay_without_jetson_boot():
    commands = provisioned_commands('taro', WIFI_PROFILE_RESPONSES)
    raspberry_pi_group_data = FLEET_INVENTORY.get_group_data('raspberry_pis')
    assert any(raspberry_pi_group_data['pwm_overlay'] in command for command in commands)
    assert not any('extlinux' in command for command in commands)


def test_beagle_skips_wifi_and_jetson_boot():
    commands = provisioned_commands('pocketbeagle-2', POCKETBEAGLE_HARDWARE_RESPONSES)
    assert not any(
        'nmcli' in command or provisioning.JETSON_EXTLINUX_CONFIG_PATH in command
        for command in commands)


def test_beagle_gets_its_services_and_groups():
    commands = provisioned_commands(
        'pocketbeagle-2', {**POCKETBEAGLE_HARDWARE_RESPONSES, **STOCK_SERVICE_STATES})
    assert any('disable docker.service' in command for command in commands)
    assert any('enable tailscaled.service' in command for command in commands)
    assert any('gpio' in command and 'mfarabi' in command for command in commands)


def test_beagle_with_missing_hardware_stops_provisioning():
    with pytest.raises(OperationError, match='hardware check failed') as raised:
        provisioned_commands('beagleyai', {})
    assert 'usb: Gemini 335L absent' in str(raised.value)
    assert 'extlinux: pwm-epwm0-gpio12 overlay missing' in str(raised.value)


def test_camera_on_a_usb2_link_stops_provisioning():
    responses = {**BEAGLEYAI_HARDWARE_RESPONSES, 'idVendor': ['2bc5:0804 480', '03e7:2485 480']}
    with pytest.raises(OperationError, match='Gemini 335L linked at 480M'):
        provisioned_commands('beagleyai', responses)


def test_beagleyai_with_its_hardware_provisions():
    commands = provisioned_commands(
        'beagleyai', {**BEAGLEYAI_HARDWARE_RESPONSES, **STOCK_SERVICE_STATES})
    assert any('disable gpsd.service' in command for command in commands)


def test_jetson_without_header_overlay_entry_stops_provisioning():
    with pytest.raises(OperationError, match='no JetsonIO entry'):
        provisioned_commands('jiro', {**JETSON_RESPONSES, 'LABEL JetsonIO': []})


def test_jetson_without_kernel_command_line_stops_provisioning():
    with pytest.raises(OperationError, match='no APPEND line'):
        provisioned_commands('jiro', {**JETSON_RESPONSES, 'APPEND': []})


@pytest.mark.parametrize('robot_name', ['jiro', 'saburo'])
def test_header_overlay_compiles(robot_name):
    overlay_source = provisioning.header_overlay_source(load_machine(robot_name))
    assert provisioning.compiled_overlay(overlay_source).getbuffer().nbytes > 0
