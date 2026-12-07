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


from robot_machines.machine import load_machine, machines_directory

_JETSON_BOARDS = ('jetson_orin_nano', 'jetson_orin_nx')
_RASPBERRY_PI_BOARDS = ('rpi_5',)
_BEAGLE_BOARDS = ('beagley_ai', 'pocketbeagle_2')

_WIFI_PROFILES = {
    'openws-hotspot': {
        'connection.autoconnect-priority': '100',
        'connection.autoconnect-retries': '0',
        '802-11-wireless.powersave': 'disable',
    },
    'openws': {
        'connection.autoconnect-priority': '50',
        'connection.autoconnect-retries': '0',
        '802-11-wireless.powersave': 'disable',
    },
}
_PWM_OVERLAY = 'dtoverlay=pwm-2chan,pin=12,func=4,pin2=13,func2=4'

_GPSD_UNITS = ['gpsd.service', 'gpsd.socket']

_ROBOT_HOST_DATA = {
    'taro': {
        'wifi_profiles': {
            **_WIFI_PROFILES,
            'dlink-8499': {
                'connection.autoconnect-retries': '0',
                '802-11-wireless.powersave': 'disable',
            },
            'starlink': {
                'connection.autoconnect-retries': '0',
                '802-11-wireless.powersave': 'disable',
            },
        },
    },
    'beagleyai': {
        'device_tree_model': 'BeagleY',
        'boot_overlays': {
            'pwm-epwm0-gpio12': 'right drive PWM dead after reflash',
            'pwm-epwm1-gpio20': 'left drive PWM dead after reflash',
            'uart-ttyama0': 'GPS HAT serial dead',
            'csi1-imx219': 'CSI camera dead',
        },
        'required_paths': {'/dev/ttyAMA0': 'uart overlay not applied'},
        'usb_devices': {
            'Gemini 335L': {'id': '2bc5:0804', 'minimum_speed_megabits_per_second': 5000},
            'OAK-D SR': {'id': '03e7:2485'},
        },
        'ssd1306_displays': {'OLED': {'bus': 1, 'address': 0x3c}},
        'user_groups': ['dialout', 'gpio'],
        'packages': ['hostapd'],
        'disabled_units': _GPSD_UNITS,
        'enabled_units': ['tailscaled.service'],
    },
    'pocketbeagle-2': {
        'boot_overlays': {'robot-dir-pins': 'DIR pins dead after reflash, motors one-direction'},
        'required_paths': {
            '/boot/firmware/overlays/k3-am62-pocketbeagle2-robot-dir-pins.dtbo':
                'robot-dir-pins overlay not installed',
        },
        'requires_swap': True,
        'user_groups': ['gpio'],
        'disabled_units': ['docker.service', 'containerd.service'],
        'enabled_units': ['tailscaled.service'],
    },
}

_hosted_machines = [
    machine for machine in (
        load_machine(robot_yaml.parent.name)
        for robot_yaml in sorted(machines_directory().glob('*/robot.yaml')))
    if machine.system.hosts]


def _robots_on(boards):
    return [
        (machine.name, {
            'ssh_hostname': machine.mdns_hostname, 'robot': machine.name, '_sudo': True,
            **_ROBOT_HOST_DATA.get(machine.name, {})})
        for machine in _hosted_machines if machine.board in boards]


jetsons = _robots_on(_JETSON_BOARDS)
raspberry_pis = (_robots_on(_RASPBERRY_PI_BOARDS), {'pwm_overlay': _PWM_OVERLAY})
beagles = _robots_on(_BEAGLE_BOARDS)
network_manager = (
    [robot_name for robot_name, _ in jetsons + raspberry_pis[0]],
    {'wifi_profiles': _WIFI_PROFILES})
