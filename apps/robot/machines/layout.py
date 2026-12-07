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

ROBOT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROBOT_ROOT.parents[1]
MACHINES_DIRECTORY = ROBOT_ROOT / 'machines'
UDEV_RULES_DIRECTORY = ROBOT_ROOT / 'drivers' / 'udev'
SYSTEMD_DIRECTORY = ROBOT_ROOT / 'boot' / 'systemd'
INVENTORY_PATH = 'machines/inventory.py'

ROBOT_USER = 'mfarabi'
PIXI_PATH = f'/home/{ROBOT_USER}/.pixi/bin/pixi'
MIRROR_ROOT = f'/home/{ROBOT_USER}/MFarabi619'
MIRROR_ROBOT_ROOT = f'{MIRROR_ROOT}/apps/robot'

ROBOT_SERVICE = 'robot.service'
ZENOH_ROUTER_SERVICE = 'robot-zenoh-router.service'
ALWAYS_ENABLED_SERVICES = (ZENOH_ROUTER_SERVICE, ROBOT_SERVICE)
DOMAIN_SERVICE_TEMPLATE = 'robot@.service'


def domain_service(domain):
    return f'robot@{domain}.service'
