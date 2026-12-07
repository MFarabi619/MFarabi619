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


import json
import subprocess

from machines.layout import INVENTORY_PATH, ROBOT_ROOT


def run_operations(robot_name, *operations):
    subprocess.run(
        ['pyinfra', '--yes', '--diff', '--limit', robot_name, INVENTORY_PATH, *operations],
        check=True, cwd=ROBOT_ROOT)


def get_facts(robot_name, *facts):
    completed = subprocess.run(
        ['pyinfra', '--limit', robot_name, INVENTORY_PATH, 'fact', *facts, '--json'],
        capture_output=True, text=True, check=True, cwd=ROBOT_ROOT)
    return [hosts[robot_name] for hosts in json.loads(completed.stdout).values()]
