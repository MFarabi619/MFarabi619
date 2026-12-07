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


import argparse
import json
import socket
import subprocess
import sys
import time
from typing import NamedTuple

from e2e.robot_health import check_result, parse_probe_results, REACHABILITY_SCOPE
from machines import fleet
from machines.layout import ALWAYS_ENABLED_SERVICES, domain_service, ROBOT_ROOT
from machines.terminal_theme import TERMINAL_THEME
from rich.box import ROUNDED
from rich.console import Console
from rich.live import Live
from rich.padding import Padding
from rich.spinner import Spinner
from rich.table import Table
from rich.text import Text
from rich.traceback import install as install_rich_tracebacks
from robot_machines.machine import load_machine, MachineError

# jiro's slowest normal start measured 39 s (ZED) and 22 s (nav2); a first ZED start that
# downloads and optimizes its model took 643 s and is left to a later robot-health run.
HEALTH_TIMEOUT_SECONDS = 120.0
CONNECTION_RETRY_DELAY_SECONDS = 2.0
CONNECTION_SECTION = 'connection'
SERVICES_SECTION = 'services'
CHECK_INDENT = (0, 0, 0, 2)

console = Console(theme=TERMINAL_THEME)


class NotPassedOutcome(NamedTuple):
    outcome: object
    style: str


WAITING = NotPassedOutcome(Spinner('dots', text='waiting'), 'skip')
FAILED = NotPassedOutcome(Text('✗ FAILED'), 'fail')


def expected_running_services(machine):
    return [*ALWAYS_ENABLED_SERVICES, *[domain_service(domain) for domain in machine.domains]]


def service_results(machine, service_states):
    return [
        check_result(service, service_states.get(service) is True,
                     '' if service_states.get(service) is True else 'not running')
        for service in expected_running_services(machine)]


def reachability_results(machine):
    completed = subprocess.run(
        [sys.executable, '-m', 'e2e.robot_health', '--robot', machine.name,
         '--scope', REACHABILITY_SCOPE],
        capture_output=True, text=True, cwd=ROBOT_ROOT)
    return parse_probe_results(
        [*completed.stdout.splitlines(), *completed.stderr.splitlines()],
        f'ROS graph from {socket.gethostname()}')


def robot_health(machine):
    try:
        service_states, ros_probe_results = fleet.get_facts(
            machine.name,
            'systemd.SystemdStatus', f'services={json.dumps(expected_running_services(machine))}',
            'machines.provisioning.RosProbeResults', f'robot_name={machine.name}', '_sudo=false')
    except subprocess.CalledProcessError as error:
        return [(CONNECTION_SECTION, parse_probe_results(
            error.stderr.splitlines(), f'pyinfra to {machine.mdns_hostname}'))]
    return [
        (SERVICES_SECTION, service_results(machine, service_states)),
        (f'ROS on {machine.name}', ros_probe_results),
        ('network', reachability_results(machine)),
    ]


def is_healthy(health_sections):
    return all(result['passed'] for _, results in health_sections for result in results)


def running_services(health_sections):
    service_checks = dict(health_sections).get(SERVICES_SECTION, [])
    return {result['check'] for result in service_checks if result['passed']}


def stopped_services(health_sections, ever_running_services):
    if SERVICES_SECTION not in dict(health_sections):
        return set()
    return ever_running_services - running_services(health_sections)


def health_table(robot_name, health_sections, not_passed_outcome):
    table = Table(
        box=ROUNDED, title=f'health summary · {robot_name}', title_justify='left',
        border_style='border')
    table.add_column('check')
    table.add_column('result')
    table.add_column('detail')
    for section, results in health_sections:
        table.add_section()
        table.add_row(Text(section, style='section'), '', '')
        for result in results:
            outcome, style = ('✓ OK', 'pass') if result['passed'] else not_passed_outcome
            table.add_row(
                Padding(result['check'], CHECK_INDENT), outcome, result['detail'], style=style)
    return table


def first_probe_table(robot_name):
    return health_table(
        robot_name, [('probing', [check_result(robot_name, False)])], WAITING)


def wait_until_healthy(machine):
    deadline = time.monotonic() + HEALTH_TIMEOUT_SECONDS
    ever_running_services = set()
    previously_stopped_services = set()
    with Live(first_probe_table(machine.name), console=console) as live:
        while True:
            health_sections = robot_health(machine)
            now_stopped_services = stopped_services(health_sections, ever_running_services)
            has_service_stayed_stopped = bool(now_stopped_services & previously_stopped_services)
            previously_stopped_services = now_stopped_services
            ever_running_services |= running_services(health_sections)
            if is_healthy(health_sections) or has_service_stayed_stopped \
                    or time.monotonic() >= deadline:
                break
            live.update(health_table(machine.name, health_sections, WAITING))
            if CONNECTION_SECTION in dict(health_sections):
                time.sleep(CONNECTION_RETRY_DELAY_SECONDS)
        live.update(health_table(machine.name, health_sections, FAILED))
    return is_healthy(health_sections)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('robot')
    install_rich_tracebacks(console=console, show_locals=True)
    try:
        machine = load_machine(parser.parse_args().robot)
    except MachineError as error:
        sys.exit(str(error))
    sys.exit(0 if wait_until_healthy(machine) else 1)


if __name__ == '__main__':
    main()
