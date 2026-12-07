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
from pathlib import Path
import shlex
import subprocess
import sys
import time

from robot_machines.machine import (
    DOMAINS, KINOVA_LINK6_MODEL, load_machine, MachineError, TSURU_MODEL)

MIRROR_ROOT = '/home/mfarabi/MFarabi619'
SYSTEMD_UNITS = ('robot.service', 'robot-zenoh-router.service', 'robot@.service')
MIRROR_ROBOT_ROOT = f'{MIRROR_ROOT}/apps/robot'
PIXI_PATH = '/home/mfarabi/.pixi/bin/pixi'

ROBOT_LOCAL_ENTRIES = ['.pixi', 'build', 'install', 'log']

# The robot's pixi install needs the vendored wheels; the rest of assets/ stays on the Mac.
ROBOT_ASSET_FILTERS = ['+ /assets/', '+ /assets/*.whl', 'H /assets/*']

DEVELOPMENT_ONLY_ENTRIES = [
    '__pycache__', 'assets', '/simulation/downloads',
    '/simulation/models/area_xo', '/simulation/worlds/area_xo.sdf']

REPO_ROOT = Path(__file__).resolve().parents[3]
ROBOT_ROOT = REPO_ROOT / 'apps/robot'
MACHINES_DIRECTORY = ROBOT_ROOT / 'machines'
UDEV_RULES_DIRECTORY = ROBOT_ROOT / 'drivers' / 'udev'

RSYNC_FLAGS = ['-rlptgoD', '-P']

BUSY_PROCESS_PATTERN = 'pixi (install|run)|[c]olcon build'
BUILD_WORKERS = 2
COMPILE_JOBS_PER_WORKER = 3

PWM_OVERLAY = 'dtoverlay=pwm-2chan,pin=12,func=4,pin2=13,func2=4'
FIRMWARE_CONFIG_PATH = '/boot/firmware/config.txt'

JETSON_BOARDS = ('jetson_orin_nano', 'jetson_orin_nx')
USB_AUTOSUSPEND_OFF = 'usbcore.autosuspend=-1'
EXTLINUX_CONFIG_PATH = '/boot/extlinux/extlinux.conf'
HEADER_OVERLAY_BOOT_ENTRY = 'JetsonIO'

SSH_CONNECTION_FAILED_EXIT_CODE = 255

NETWORK_MANAGER_BOARDS = ('rpi_5', 'jetson_orin_nano', 'jetson_orin_nx')
WIFI_PROFILE_SETTINGS = {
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
    ssh(mdns_hostname, shell_chain(
        ['mkdir', '-p', MIRROR_ROBOT_ROOT, f'{MIRROR_ROOT}/vendor'],
    ))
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


def stop_robot_service(mdns_hostname):
    ssh_with_terminal(
        mdns_hostname, '! systemctl cat robot.service >/dev/null 2>&1'
        ' || sudo systemctl stop robot.service')


def build(mdns_hostname):
    remove_unmirrored_build_entries(mdns_hostname)
    ssh_with_terminal(mdns_hostname, shell_chain(
        ['cd', MIRROR_ROBOT_ROOT],
        ['env', f'MAKEFLAGS=-j{COMPILE_JOBS_PER_WORKER}',
         f'CMAKE_BUILD_PARALLEL_LEVEL={COMPILE_JOBS_PER_WORKER}',
         PIXI_PATH, 'run', '--frozen', 'build', '--parallel-workers', str(BUILD_WORKERS)],
    ))


def local_pixi_version():
    completed = subprocess.run(
        ['pixi', '--version'], capture_output=True, text=True, check=True)
    return completed.stdout.split()[-1]


def install_pixi(mdns_hostname):
    version = local_pixi_version()
    ssh(mdns_hostname, f'test -x {PIXI_PATH}'
        ' || curl -fsSL https://pixi.sh/install.sh | bash')
    ssh(mdns_hostname, f'test "$({PIXI_PATH} --version | cut -d " " -f 2)" = "{version}"'
        f' || {PIXI_PATH} self-update --version {version}')


def verify_robot_is_idle(mdns_hostname):
    completed = subprocess.run(
        ['ssh', '-q', mdns_hostname, f'pgrep -a -u "$USER" -f "{BUSY_PROCESS_PATTERN}"'],
        capture_output=True, text=True)
    busy_processes = completed.stdout.strip()
    if busy_processes:
        sys.exit(f'{mdns_hostname} is busy with pixi/colcon; wait for it or stop it:\n'
                 f'{busy_processes}')


def install_environment(mdns_hostname):
    ssh_with_terminal(mdns_hostname, shell_chain(
        ['cd', MIRROR_ROBOT_ROOT],
        [PIXI_PATH, 'install', '--frozen'],
    ))


def report_failure(error):
    command = error.cmd if isinstance(error.cmd, str) else shlex.join(error.cmd)
    print(f'failed (exit {error.returncode}): {command}', file=sys.stderr)
    for output in (error.stdout, error.stderr):
        if output:
            print(output.rstrip(), file=sys.stderr)


def provision(mdns_hostname, machine):
    install_pixi(mdns_hostname)
    udev_rules_directory = f'{MIRROR_ROBOT_ROOT}/drivers/udev'
    systemd_directory = f'{MIRROR_ROBOT_ROOT}/boot/systemd'
    ssh_with_terminal(mdns_hostname, shell_chain(
        ['sudo', 'install', '-m', '644', '-o', 'root', '-g', 'root',
         *[f'{udev_rules_directory}/{rules_file.name}'
           for rules_file in sorted(UDEV_RULES_DIRECTORY.glob('*.rules'))],
         '/etc/udev/rules.d/'],
        ['sudo', 'udevadm', 'control', '--reload-rules'],
        ['sudo', 'udevadm', 'trigger'],
        ['sudo', 'install', '-m', '644', '-o', 'root', '-g', 'root', '-D',
         f'{systemd_directory}/journald-persistent.conf',
         '/etc/systemd/journald.conf.d/50-persistent.conf'],
        ['sudo', 'systemctl', 'restart', 'systemd-journald'],
        ['sudo', 'systemctl', 'set-default', 'multi-user.target'],
    ))
    if machine.board == 'rpi_5':
        ssh(mdns_hostname, f'grep -q "^{PWM_OVERLAY}" {FIRMWARE_CONFIG_PATH}'
            f' || echo "{PWM_OVERLAY}" | sudo tee -a {FIRMWARE_CONFIG_PATH} >/dev/null')
        ssh(mdns_hostname, 'command -v uhubctl >/dev/null'
            ' || sudo apt-get install -y uhubctl')
    if machine.board in JETSON_BOARDS:
        disable_usb_autosuspend(mdns_hostname)
        overlay_source = header_overlay_source(machine)
        if overlay_source:
            install_header_overlay(mdns_hostname, machine, overlay_source)


def disable_usb_autosuspend(mdns_hostname):
    quoted_extlinux_config_path = shlex.quote(EXTLINUX_CONFIG_PATH)
    append_autosuspend_command = shlex.join([
        'sudo', 'sed', '-i',
        f'/^[[:space:]]*APPEND /{{/{USB_AUTOSUSPEND_OFF}/!s/$/ {USB_AUTOSUSPEND_OFF}/;}}',
        EXTLINUX_CONFIG_PATH])
    # Rewriting extlinux.conf on every deploy would make the reboot check always fire.
    ssh(mdns_hostname,
        f'if grep "^[[:space:]]*APPEND " {quoted_extlinux_config_path}'
        f' | grep -qv -- {USB_AUTOSUSPEND_OFF}; then {append_autosuspend_command}; fi')


def header_overlay_source(machine):
    sources = sorted((MACHINES_DIRECTORY / machine.name).glob('*.dtso'))
    if len(sources) > 1:
        sys.exit(f'{machine.name} has more than one header overlay: '
                 + ', '.join(source.name for source in sources))
    return next(iter(sources), None)


def installed_header_overlay_path(overlay_source):
    return f'/boot/{overlay_source.stem}.dtbo'


def install_header_overlay(mdns_hostname, machine, overlay_source):
    mirrored_overlay_source = f'{MIRROR_ROBOT_ROOT}/machines/{machine.name}/{overlay_source.name}'
    compiled_overlay_path = f'/tmp/{overlay_source.stem}.dtbo'
    installed_overlay_path = installed_header_overlay_path(overlay_source)
    quoted_extlinux_config_path = shlex.quote(EXTLINUX_CONFIG_PATH)
    ssh(mdns_hostname, '\n'.join([
        'set -e',
        shlex.join(['dtc', '-@', '-q', '-I', 'dts', '-O', 'dtb', '-o', compiled_overlay_path,
                    mirrored_overlay_source]),
        shlex.join(['sudo', 'install', '-C', '-m', '644',
                    compiled_overlay_path, installed_overlay_path]),
        f'grep -qx "LABEL {HEADER_OVERLAY_BOOT_ENTRY}" {quoted_extlinux_config_path} || exit 0',
        f'grep -qx "DEFAULT {HEADER_OVERLAY_BOOT_ENTRY}" {quoted_extlinux_config_path}'
        f' || sudo sed -i "s/^DEFAULT .*/DEFAULT {HEADER_OVERLAY_BOOT_ENTRY}/"'
        f' {quoted_extlinux_config_path}',
        f'grep -qx "[[:space:]]*OVERLAYS {installed_overlay_path}" {quoted_extlinux_config_path}'
        f' || sudo sed -i "s|^\\([[:space:]]*\\)OVERLAYS .*|\\1OVERLAYS {installed_overlay_path}|"'
        f' {quoted_extlinux_config_path}',
    ]))


def header_overlay_findings(mdns_hostname, overlay_source):
    installed_overlay_path = installed_header_overlay_path(overlay_source)
    quoted_extlinux_config_path = shlex.quote(EXTLINUX_CONFIG_PATH)
    completed = subprocess.run(['ssh', '-q', mdns_hostname, '\n'.join([
        f'grep -qx "LABEL {HEADER_OVERLAY_BOOT_ENTRY}" {quoted_extlinux_config_path}'
        f' || echo "boot: no {HEADER_OVERLAY_BOOT_ENTRY} entry in extlinux.conf"',
        f'grep -qx "DEFAULT {HEADER_OVERLAY_BOOT_ENTRY}" {quoted_extlinux_config_path}'
        f' || echo "boot: {HEADER_OVERLAY_BOOT_ENTRY} is not the default entry"',
        f'grep -qx "[[:space:]]*OVERLAYS {installed_overlay_path}" {quoted_extlinux_config_path}'
        f' || echo "boot: {HEADER_OVERLAY_BOOT_ENTRY} does not load {installed_overlay_path}"',
        f'[ "$(stat -c %Y {shlex.quote(installed_overlay_path)} {quoted_extlinux_config_path}'
        ' | sort -n | tail -n 1)" -lt "$(awk \'/^btime/ {print $2}\' /proc/stat)" ]'
        f' || echo "boot: reboot to load {installed_overlay_path}"',
    ])], capture_output=True, text=True)
    return completed.stdout.splitlines()


def verify_header_overlay(mdns_hostname, machine):
    if machine.board not in JETSON_BOARDS:
        return
    overlay_source = header_overlay_source(machine)
    if not overlay_source:
        return
    findings = header_overlay_findings(mdns_hostname, overlay_source)
    if findings:
        sys.exit(f'{machine.name} header overlay check failed:\n' + '\n'.join(findings))


def install_units(mdns_hostname, machine):
    systemd_directory = f'{MIRROR_ROBOT_ROOT}/boot/systemd'
    has_hostapd_config = (MACHINES_DIRECTORY / machine.name / 'hostapd.conf').is_file()
    commands = [
        ['sudo', 'install', '-m', '644', '-o', 'root', '-g', 'root',
         *[f'{systemd_directory}/{unit}' for unit in SYSTEMD_UNITS], '/etc/systemd/system/'],
        ['sudo', 'install', '-m', '755', '-o', 'root', '-g', 'root',
         f'{systemd_directory}/robot-yaml-watch', '/usr/local/bin/'],
        ['sync', *[f'/etc/systemd/system/{unit}' for unit in SYSTEMD_UNITS]],
    ]
    if has_hostapd_config:
        hostapd_config_path = f'{MIRROR_ROBOT_ROOT}/machines/{machine.name}/hostapd.conf'
        commands += [
            ['sudo', 'install', '-m', '600', '-o', 'root', '-g', 'root',
             hostapd_config_path, '/etc/hostapd/hostapd.conf'],
            ['sudo', 'systemctl', 'enable', 'hostapd'],
        ]
    commands.append(['sudo', 'systemctl', 'daemon-reload'])
    for domain in DOMAINS:
        verb = 'enable' if domain in machine.domains else 'disable'
        commands.append(['sudo', 'systemctl', verb, f'robot@{domain}.service'])
    commands.append(
        ['sudo', 'systemctl', 'enable', 'robot.service', 'robot-zenoh-router.service'])
    commands.append(['sudo', 'systemctl', 'restart', 'robot.service'])
    ssh_with_terminal(mdns_hostname, shell_chain(*commands))


HEALTH_DEADLINE_SECONDS = 150.0
HEALTH_RETRY_DELAY_SECONDS = 10.0


def verify_health(robot_name):
    deadline = time.monotonic() + HEALTH_DEADLINE_SECONDS
    while True:
        completed = subprocess.run(
            [sys.executable, 'e2e/robot_health.py', '--robot', robot_name],
            cwd=ROBOT_ROOT)
        if completed.returncode == 0:
            return
        if time.monotonic() >= deadline:
            sys.exit(f'{robot_name} deployed but failed its health check')
        time.sleep(HEALTH_RETRY_DELAY_SECONDS)


def wifi_profile_findings(mdns_hostname, profile, expected_settings):
    completed = subprocess.run(
        ['ssh', '-q', mdns_hostname, shlex.join(
            ['nmcli', '-t', '-f', ','.join(expected_settings), 'connection', 'show', profile])],
        capture_output=True, text=True)
    if completed.returncode == SSH_CONNECTION_FAILED_EXIT_CODE:
        return [f'ssh: {mdns_hostname} unreachable']
    if completed.returncode != 0:
        return [f'networkmanager: {profile} profile missing']
    actual_settings = dict(
        line.split(':', 1) for line in completed.stdout.splitlines())
    return [
        f'networkmanager: {profile} {setting} is {actual_settings.get(setting)}, not {expected}'
        for setting, expected in expected_settings.items()
        if actual_settings.get(setting) != expected]


def network_manager_findings(mdns_hostname, machine):
    if machine.board not in NETWORK_MANAGER_BOARDS:
        return []
    return [
        finding
        for profile, expected_settings in WIFI_PROFILE_SETTINGS.items()
        for finding in wifi_profile_findings(mdns_hostname, profile, expected_settings)]


def check_script_findings(robot_name):
    check_script = MACHINES_DIRECTORY / robot_name / 'check.sh'
    if not check_script.is_file():
        return []
    completed = subprocess.run(
        ['sh', str(check_script)], capture_output=True, text=True)
    return (completed.stdout + completed.stderr).strip().splitlines()


def verify_machine(mdns_hostname, machine):
    findings = (
        network_manager_findings(mdns_hostname, machine) + check_script_findings(machine.name))
    if findings:
        sys.exit(f'{machine.name} machine check failed:\n' + '\n'.join(findings))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('robot', nargs='?', default='taro')
    robot = parser.parse_args().robot

    try:
        machine = load_machine(robot)
    except MachineError as error:
        sys.exit(str(error))
    mdns_hostname = f'{machine.hostname}.local'

    try:
        print('verifying machine')
        verify_machine(mdns_hostname, machine)
        print('stopping robot service')
        stop_robot_service(mdns_hostname)
        print(f'mirroring {mdns_hostname}')
        mirror(mdns_hostname, machine)
        print('provisioning')
        provision(mdns_hostname, machine)
        print('verifying header overlay')
        verify_header_overlay(mdns_hostname, machine)
        print('checking robot is idle')
        verify_robot_is_idle(mdns_hostname)
        print('installing environment')
        install_environment(mdns_hostname)
        print('building')
        build(mdns_hostname)
        print('installing units')
        install_units(mdns_hostname, machine)
        print('verifying health')
        verify_health(robot)
        print('deployed healthy')
    except subprocess.CalledProcessError as error:
        report_failure(error)
        sys.exit(error.returncode)


if __name__ == '__main__':
    main()
