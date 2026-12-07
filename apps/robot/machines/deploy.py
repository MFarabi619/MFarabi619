#!/usr/bin/env python3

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
from dataclasses import dataclass
from functools import partial
import shlex
import subprocess
import sys
import time

from machines import fleet, health
from machines.layout import (
    MIRROR_ROBOT_ROOT, MIRROR_ROOT, PIXI_PATH, REPO_ROOT, ROBOT_SERVICE, ROBOT_USER)
from machines.terminal_theme import TERMINAL_THEME
from rich.box import ROUNDED
from rich.console import Console, Group
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text
from rich.traceback import install as install_rich_tracebacks
from rich.tree import Tree
from robot_machines.machine import KINOVA_LINK6_MODEL, load_machine, MachineError, TSURU_MODEL

ROBOT_LOCAL_ENTRIES = ['.pixi', 'build', 'install', 'log']

# The robot's pixi install needs the vendored wheels; the rest of assets/ stays on the Mac.
ROBOT_ASSET_FILTERS = ['+ /assets/', '+ /assets/*.whl', 'H /assets/*']

DEVELOPMENT_ONLY_ENTRIES = [
    '__pycache__', 'assets', '/simulation/downloads',
    '/simulation/models/area_xo', '/simulation/worlds/area_xo.sdf']

ROBOT_SYSTEM_DEPLOY = 'machines.provisioning.robot_system'
ROBOT_HARDWARE_DEPLOY = 'machines.provisioning.robot_hardware'

RSYNC_FLAGS = ['-a', '--partial', '--mkpath', '--info=progress2', '--itemize-changes']

BUILD_WORKERS = 2
COMPILE_JOBS_PER_WORKER = 3
BUILD_EVENT_HANDLERS = ['console_direct-']
SENSOR_KINDS = ('camera', 'imu', 'gps')

console = Console(theme=TERMINAL_THEME)

FLEET_VENDOR_TREES = ['better_launch', 'audio_common', 'nmea_navsat_driver']
ARM_VENDOR_TREES = {
    KINOVA_LINK6_MODEL: [
        'ros2_link6', 'cartesian_controllers', 'mujoco_ros2_control',
        'play_motion2', 'ros2_robotiq_gripper', 'picknik_controllers', 'serial',
        'ros2_controllers'],
    TSURU_MODEL: [],
}
STEREOLABS_ZED_VENDOR_TREES = ['zed-ros2-wrapper', 'zed-ros2-interfaces']


def run(*command, working_directory=None):
    subprocess.run(command, check=True, cwd=working_directory)


def ssh(mdns_hostname, remote_command):
    run('ssh', '-q', mdns_hostname, remote_command)


def ssh_with_terminal(mdns_hostname, remote_command):
    run('ssh', '-q', '-t', mdns_hostname, remote_command)


def shell_chain(*commands):
    return ' && '.join(shlex.join(command) for command in commands)


def vendor_trees(machine):
    trees = list(FLEET_VENDOR_TREES)
    for arm in machine.enabled_arms:
        trees += [tree for tree in ARM_VENDOR_TREES[arm.model] if tree not in trees]
    if machine.has_stereolabs_zed:
        trees += STEREOLABS_ZED_VENDOR_TREES
    return trees


def mirrored_package_names(mdns_hostname):
    completed = subprocess.run(
        ['ssh', '-q', mdns_hostname, shell_chain(
            ['cd', MIRROR_ROBOT_ROOT],
            [PIXI_PATH, 'run', '--frozen', 'colcon', 'list', '--names-only'])],
        capture_output=True, text=True, check=True)
    return completed.stdout.split()


def remove_unmirrored_build_entries(mdns_hostname):
    keep_package_expression = [
        argument for package in mirrored_package_names(mdns_hostname)
        for argument in ('!', '-name', package)]
    ssh(mdns_hostname, shell_chain(
        ['cd', MIRROR_ROBOT_ROOT],
        ['mkdir', '-p', 'build', 'install'],
        ['find', 'build', 'install', '-mindepth', '1', '-maxdepth', '1',
         *keep_package_expression, '-exec', 'rm', '-rf', '{}', '+'],
    ))


def mirror(mdns_hostname, machine):
    run('rsync', *RSYNC_FLAGS, '--delete', '--delete-excluded',
        '--exclude', '.git',
        *[f'--include=/{vendor_tree}/' for vendor_tree in vendor_trees(machine)],
        '--exclude=/*',
        '-e', 'ssh -q', 'vendor/', f'{mdns_hostname}:{MIRROR_ROOT}/vendor/',
        working_directory=REPO_ROOT)
    run('rsync', *RSYNC_FLAGS, '--delete',
        *[f'--exclude={entry}' for entry in ROBOT_LOCAL_ENTRIES],
        *[f'--filter={rule}' for rule in ROBOT_ASSET_FILTERS],
        *[f'--filter=H {entry}' for entry in DEVELOPMENT_ONLY_ENTRIES],
        '-e', 'ssh -q', 'apps/robot/',
        f'{mdns_hostname}:{MIRROR_ROBOT_ROOT}/', working_directory=REPO_ROOT)


def build(mdns_hostname):
    remove_unmirrored_build_entries(mdns_hostname)
    ssh_with_terminal(mdns_hostname, shell_chain(
        ['cd', MIRROR_ROBOT_ROOT],
        ['env', f'MAKEFLAGS=-j{COMPILE_JOBS_PER_WORKER}',
         f'CMAKE_BUILD_PARALLEL_LEVEL={COMPILE_JOBS_PER_WORKER}',
         PIXI_PATH, 'run', '--frozen', 'build', '--parallel-workers', str(BUILD_WORKERS),
         '--event-handlers', *BUILD_EVENT_HANDLERS],
    ))


class DeployStepError(Exception):
    pass


@dataclass(frozen=True)
class StepOutcome:
    title: str
    seconds: float
    error: Exception | None = None


def stop_robot_service(robot_name):
    fleet.run_operations(
        robot_name, 'systemd.service', f'service={ROBOT_SERVICE}', 'running=false')


def start_robot_service(robot_name):
    fleet.run_operations(
        robot_name, 'systemd.service', f'service={ROBOT_SERVICE}', 'running=true')


def verify_no_pending_reboot(robot_name):
    with console.status(f'reading {robot_name} reboot flag'):
        [reboot_required] = fleet.get_facts(robot_name, 'server.RebootRequired')
    if reboot_required:
        raise DeployStepError(f'reboot {robot_name} to apply its boot changes, then deploy again')


def verify_robot_is_idle(robot_name):
    with console.status(f'reading {robot_name} build processes'):
        [busy_command_lines] = fleet.get_facts(
            robot_name, 'machines.provisioning.BusyBuildProcesses', f'user={ROBOT_USER}')
    if busy_command_lines:
        raise DeployStepError(
            f'{robot_name} may be running pixi install or colcon build; wait for it or stop it:\n'
            + '\n'.join(busy_command_lines))


def install_environment(mdns_hostname):
    ssh_with_terminal(mdns_hostname, shell_chain(
        ['cd', MIRROR_ROBOT_ROOT],
        [PIXI_PATH, 'install', '--frozen'],
    ))


def verify_health(machine):
    if not health.wait_until_healthy(machine):
        raise DeployStepError(f'{machine.name} deployed but failed its health check')


def deploy_steps(machine):
    return [
        ('verify hardware', partial(fleet.run_operations, machine.name, ROBOT_HARDWARE_DEPLOY)),
        ('verify robot is idle', partial(verify_robot_is_idle, machine.name)),
        ('stop robot service', partial(stop_robot_service, machine.name)),
        (f'mirror to {machine.mdns_hostname}', partial(mirror, machine.mdns_hostname, machine)),
        ('provision', partial(fleet.run_operations, machine.name, ROBOT_SYSTEM_DEPLOY)),
        ('verify no reboot pending', partial(verify_no_pending_reboot, machine.name)),
        ('install environment', partial(install_environment, machine.mdns_hostname)),
        ('build', partial(build, machine.mdns_hostname)),
        ('start robot service', partial(start_robot_service, machine.name)),
        ('verify health', partial(verify_health, machine)),
    ]


def timed_outcome(title, step):
    step_start = time.monotonic()
    try:
        step()
    except (subprocess.CalledProcessError, DeployStepError) as error:
        return StepOutcome(title, time.monotonic() - step_start, error)
    return StepOutcome(title, time.monotonic() - step_start)


def run_steps(robot_name, steps):
    outcomes = []
    for step_number, (title, step) in enumerate(steps, start=1):
        console.rule(Text.assemble(
            (f'{step_number}/{len(steps)}', 'dim'), ' ', (title, 'bold'), ' · ',
            (robot_name, 'dim')),
            align='left')
        outcomes.append(timed_outcome(title, step))
        if outcomes[-1].error:
            break
    return outcomes


def failure_details(error):
    if isinstance(error, DeployStepError):
        return Text(str(error))
    command = error.cmd if isinstance(error.cmd, str) else shlex.join(error.cmd)
    captured_output = [
        Text(output.rstrip()) for output in (error.stdout, error.stderr) if output]
    return Group(
        Text(f'exit {error.returncode}', style='fail'),
        Syntax(command, 'bash', word_wrap=True, background_color='default'),
        *captured_output)


def machine_summary(machine):
    return {
        'system': {
            'hostname': machine.hostname, 'ip': machine.host.ip, 'board': machine.board},
        'platform': {
            'drivetrain': machine.platform.drivetrain.model if machine.platform else ''},
        'sensors': {
            kind: ', '.join(sensor.model for sensor in getattr(machine.sensors, kind))
            for kind in SENSOR_KINDS},
        'manipulators': {'arms': ', '.join(arm.model for arm in machine.enabled_arms)},
        'behaviors': {
            behavior: 'true'
            for behavior, enabled in machine.behaviors.model_dump().items() if enabled is True},
    }


def machine_card(machine):
    tree = Tree(Text(machine.name, style='table.title'), guide_style='border')
    for section, entries in machine_summary(machine).items():
        branch = tree.add(Text(section, style='section'))
        present_entries = {key: value for key, value in entries.items() if value}
        if not present_entries:
            branch.add(Text('none', style='dim'))
        for key, value in present_entries.items():
            branch.add(Text.assemble((key, 'table.header'), f'  {value}'))
    return Panel.fit(tree, border_style='border')


def report_deploy(robot_name, steps, outcomes):
    table = Table(
        box=ROUNDED, title=f'deploy summary · {robot_name}', title_justify='left',
        border_style='border')
    table.add_column('step')
    table.add_column('result')
    table.add_column('time', justify='right')
    for outcome in outcomes:
        result, style = ('✗ FAILED', 'fail') if outcome.error else ('✓ OK', 'pass')
        table.add_row(outcome.title, result, f'{outcome.seconds:.1f} s', style=style)
    for title, _ in steps[len(outcomes):]:
        table.add_row(title, '• NOT RUN', '', style='dim')
    failure = first_failure(outcomes)
    table.add_section()
    total, style = ('✗ FAILED', 'fail') if failure else ('✓ HEALTHY', 'pass')
    table.add_row(
        'total', total, f'{sum(outcome.seconds for outcome in outcomes):.1f} s', style=style)
    console.print(table)
    if failure:
        console.print(Panel(
            failure_details(failure.error), title=failure.title, border_style='fail'))


def first_failure(outcomes):
    return next((outcome for outcome in outcomes if outcome.error), None)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('robot', nargs='?', default='taro')
    robot_name = parser.parse_args().robot
    install_rich_tracebacks(console=console, show_locals=True)

    try:
        machine = load_machine(robot_name)
    except MachineError as error:
        sys.exit(str(error))

    console.print(machine_card(machine))
    steps = deploy_steps(machine)
    outcomes = run_steps(robot_name, steps)
    report_deploy(robot_name, steps, outcomes)
    failure = first_failure(outcomes)
    if failure:
        sys.exit(getattr(failure.error, 'returncode', 1))


if __name__ == '__main__':
    main()
