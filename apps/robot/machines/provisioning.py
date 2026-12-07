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


from io import BytesIO
from itertools import chain
import shlex
import subprocess

from e2e.robot_health import parse_probe_results
from machines.layout import (
    ALWAYS_ENABLED_SERVICES, domain_service, DOMAIN_SERVICE_TEMPLATE, MACHINES_DIRECTORY,
    MIRROR_ROBOT_ROOT, PIXI_PATH, ROBOT_SERVICE, ROBOT_USER, SYSTEMD_DIRECTORY,
    UDEV_RULES_DIRECTORY, ZENOH_ROUTER_SERVICE)
from pyinfra import host
from pyinfra.api import deploy, FactBase, operation, QuoteString, StringCommand
from pyinfra.api.exceptions import DeployError, OperationError
from pyinfra.facts.files import FileContents, FindInFile
from pyinfra.facts.server import Command, Which
from pyinfra.operations import apt, files, server, systemd
from pyinfra.operations.util import any_changed
from robot_machines.machine import DOMAINS, load_machine

PIXI_INSTALLER_URL = 'https://pixi.sh/install.sh'
ROS_PROBE_CHECK = 'ROS probe'

INSTALLED_UNIT_FILES = (ROBOT_SERVICE, ZENOH_ROUTER_SERVICE, DOMAIN_SERVICE_TEMPLATE)
INSTALLED_UNIT_DIRECTORY = '/etc/systemd/system'
MULTI_USER_TARGET = '/usr/lib/systemd/system/multi-user.target'

FIRMWARE_CONFIG_PATH = '/boot/firmware/config.txt'
BEAGLE_EXTLINUX_CONFIG_PATH = '/boot/firmware/extlinux/extlinux.conf'
USB_AUTOSUSPEND_OFF = 'usbcore.autosuspend=-1'
HEADER_OVERLAY_BOOT_ENTRY = 'JetsonIO'
REBOOT_REQUIRED_PATH = '/var/run/reboot-required'
JETSON_EXTLINUX_CONFIG_PATH = '/boot/extlinux/extlinux.conf'
APPEND_LINE_PATTERN = '^[[:space:]]*APPEND '
BASIC_REGEX_SPECIAL_CHARACTERS = '.[]*^$\\/'
# The brackets stop pgrep matching the remote shell whose command line carries this pattern.
BUSY_BUILD_PATTERN = 'pixi [i]nstall|[c]olcon build'
END_OF_BUILD_PROCESSES = 'end-of-build-processes'
I2C_SLAVE_IOCTL = 0x0703
SSD1306_COMMAND_NOP = (0x00, 0xE3)


class RosProbeResults(FactBase):

    @staticmethod
    def default():
        return parse_probe_results([], ROS_PROBE_CHECK)

    def requires_command(self, robot_name):
        return PIXI_PATH

    def command(self, robot_name):
        return StringCommand(
            'env', QuoteString(f'PYTHONPATH={MIRROR_ROBOT_ROOT}'), QuoteString(PIXI_PATH),
            'run', '--manifest-path', QuoteString(MIRROR_ROBOT_ROOT), '--frozen',
            'python', '-m', 'e2e.robot_health', '--robot', QuoteString(robot_name),
            '2>&1', '||', 'true')

    def process(self, output):
        return parse_probe_results(output, ROS_PROBE_CHECK)


class NetworkManagerConnection(FactBase):

    def requires_command(self, profile, settings):
        return 'nmcli'

    def command(self, profile, settings):
        return StringCommand(
            'nmcli', '-t', '-f', QuoteString(','.join(settings)), 'connection', 'show',
            QuoteString(profile), '||', 'true')

    def process(self, output):
        return dict(line.split(':', 1) for line in output)


class BusyBuildProcesses(FactBase):

    @staticmethod
    def default():
        return ['pgrep unavailable, so a running build cannot be ruled out']

    def requires_command(self, user):
        return 'pgrep'

    def command(self, user):
        return StringCommand(
            'pgrep', '-a', '-u', QuoteString(user), '-f', QuoteString(BUSY_BUILD_PATTERN),
            ';', '[', '$?', '-le', '1', ']', '&&', 'echo', END_OF_BUILD_PROCESSES)

    def process(self, output):
        return [line for line in output if line != END_OF_BUILD_PROCESSES]


class UsbDeviceSpeeds(FactBase):

    def command(self):
        return (
            'for device in /sys/bus/usb/devices/*/; do'
            ' [ -f "$device/idVendor" ] &&'
            ' echo "$(cat "$device/idVendor"):$(cat "$device/idProduct") $(cat "$device/speed")";'
            ' done; true')

    def process(self, output):
        return {line.split()[0]: int(float(line.split()[1])) for line in output}


class PathExists(FactBase):

    def command(self, path):
        return StringCommand(
            'test', '-e', QuoteString(path), '&&', 'echo', 'present', '||', 'echo', 'absent')

    def process(self, output):
        return output[0] == 'present'


class Ssd1306Responds(FactBase):

    def requires_command(self, bus, address):
        return 'python3'

    def command(self, bus, address):
        write_probe = (
            'import fcntl, os; '
            f'device = os.open("/dev/i2c-{bus}", os.O_RDWR); '
            f'fcntl.ioctl(device, {I2C_SLAVE_IOCTL}, {address}); '
            f'os.write(device, bytes({list(SSD1306_COMMAND_NOP)}))')
        return StringCommand(
            'python3', '-c', QuoteString(write_probe), '2>/dev/null',
            '&&', 'echo', 'yes', '||', 'echo', 'no')

    def process(self, output):
        return output[0] == 'yes'


def basic_regex_literal(text):
    return ''.join(f'\\{character}' if character in BASIC_REGEX_SPECIAL_CHARACTERS else character
                   for character in text)


@operation()
def network_manager_connection(profile: str, settings: dict[str, str]):
    if not host.get_fact(Which, command='nmcli'):
        raise OperationError('networkmanager: nmcli not installed')
    current_settings = host.get_fact(
        NetworkManagerConnection, profile=profile, settings=tuple(settings))
    if current_settings is None:
        raise OperationError(f'networkmanager: {profile} profile missing')
    differing_settings = {
        setting: value for setting, value in settings.items()
        if current_settings.get(setting) != value}
    if not differing_settings:
        host.noop(f'{profile} settings already set')
        return
    yield StringCommand(
        'nmcli', 'connection', 'modify', QuoteString(profile),
        *[QuoteString(word) for word in chain.from_iterable(differing_settings.items())])


@operation()
def kernel_argument(argument: str):
    append_lines = host.get_fact(
        FindInFile, path=JETSON_EXTLINUX_CONFIG_PATH, pattern=APPEND_LINE_PATTERN)
    if all(argument in append_line.split() for append_line in append_lines):
        host.noop(f'{argument} already on every APPEND line')
        return
    whole_argument_pattern = (
        f'[[:space:]]{basic_regex_literal(argument)}\\([[:space:]]\\|$\\)')
    yield StringCommand(
        'sed', '-i',
        QuoteString(f'/{APPEND_LINE_PATTERN}/{{/{whole_argument_pattern}/!s/$/ {argument}/;}}'),
        QuoteString(JETSON_EXTLINUX_CONFIG_PATH))


@operation()
def extlinux_line_present(pattern: str, finding: str):
    if not host.get_fact(FindInFile, path=JETSON_EXTLINUX_CONFIG_PATH, pattern=pattern):
        raise OperationError(f'boot: {finding}')
    host.noop(f'extlinux.conf has {pattern}')
    yield from ()


@operation()
def hardware_present():
    findings = [
        *device_tree_model_findings(), *boot_overlay_findings(), *required_path_findings(),
        *usb_device_findings(), *ssd1306_display_findings(), *swap_findings()]
    if findings:
        raise OperationError('hardware check failed:\n' + '\n'.join(findings))
    host.noop('expected hardware present')
    yield from ()


def boot_overlay_findings():
    return [
        f'extlinux: {overlay} overlay missing ({consequence})'
        for overlay, consequence in host.data.get('boot_overlays', {}).items()
        if not host.get_fact(FindInFile, path=BEAGLE_EXTLINUX_CONFIG_PATH, pattern=overlay)]


def required_path_findings():
    return [
        f'path: {path} missing ({consequence})'
        for path, consequence in host.data.get('required_paths', {}).items()
        if not host.get_fact(PathExists, path=path)]


def usb_device_findings():
    if not host.data.get('usb_devices'):
        return []
    usb_speeds = host.get_fact(UsbDeviceSpeeds) or {}
    findings = []
    for name, device in host.data.usb_devices.items():
        speed = usb_speeds.get(device['id'])
        if speed is None:
            findings.append(f'usb: {name} absent')
        elif speed < device.get('minimum_speed_megabits_per_second', 0):
            findings.append(
                f'usb: {name} linked at {speed}M,'
                f' not {device["minimum_speed_megabits_per_second"]}M'
                ' (check the SuperSpeed cable)')
    return findings


def ssd1306_display_findings():
    return [
        f'i2c: {name} not responding at {hex(display["address"])}'
        for name, display in host.data.get('ssd1306_displays', {}).items()
        if not host.get_fact(Ssd1306Responds, bus=display['bus'], address=display['address'])]


def device_tree_model_findings():
    expected_model = host.data.get('device_tree_model')
    if not expected_model:
        return []
    model = ''.join(host.get_fact(FileContents, path='/proc/device-tree/model') or [])
    return [] if expected_model in model else [f'model: not a {expected_model}']


def swap_findings():
    if not host.data.get('requires_swap'):
        return []
    swaps = host.get_fact(FileContents, path='/proc/swaps') or []
    return [] if len(swaps) > 1 else ['swap: no swap active (colcon builds need it)']


@deploy('Robot hardware')
def robot_hardware():
    hardware_present(name='Check expected hardware')


def install_file(source, destination, mode='644'):
    return files.put(
        name=f'Install {destination}', src=str(source), dest=destination,
        user='root', group='root', mode=mode)


def local_pixi_version():
    completed = subprocess.run(
        ['pixi', '--version'], capture_output=True, text=True, check=True)
    return completed.stdout.strip()


@deploy('Pixi')
def pixi():
    local_version = local_pixi_version()
    installed_version = host.get_fact(
        Command, command=f'{PIXI_PATH} --version 2>/dev/null || true', _sudo=False)
    if installed_version == local_version:
        host.noop(f'{local_version} installed')
        return
    server.shell(
        name=f'Install {local_version}',
        commands=[
            f'test -x {PIXI_PATH} || curl -fsSL {PIXI_INSTALLER_URL} | bash',
            shlex.join([PIXI_PATH, 'self-update', '--version', local_version.split()[-1]])],
        _sudo=False)


@deploy('Udev rules')
def udev_rules():
    installed_rules = [
        install_file(rules, f'/etc/udev/rules.d/{rules.name}')
        for rules in sorted(UDEV_RULES_DIRECTORY.glob('*.rules'))]
    server.shell(
        name='Reload udev rules',
        commands=['udevadm control --reload-rules', 'udevadm trigger'],
        _if=any_changed(*installed_rules))


@deploy('Persistent journal')
def persistent_journal():
    installed_journald_config = install_file(
        SYSTEMD_DIRECTORY / 'journald-persistent.conf',
        '/etc/systemd/journald.conf.d/50-persistent.conf')
    systemd.service(
        name='Restart journald', service='systemd-journald', running=None, restarted=True,
        _if=installed_journald_config.did_change)


@deploy('Wi-Fi profiles')
def wifi_profiles():
    for profile, settings in host.data.wifi_profiles.items():
        network_manager_connection(
            name=f'Set {profile} Wi-Fi profile', profile=profile, settings=settings)


@deploy('Raspberry Pi boot')
def raspberry_pi_boot():
    files.line(
        name='Enable drivetrain PWM overlay', path=FIRMWARE_CONFIG_PATH,
        line=f'^{host.data.pwm_overlay}$', replace=host.data.pwm_overlay)
    apt.packages(name='Install uhubctl', packages=['uhubctl'])


def header_overlay_source(machine):
    sources = sorted((MACHINES_DIRECTORY / machine.name).glob('*.dtso'))
    if len(sources) > 1:
        raise DeployError(
            f'{machine.name} has more than one header overlay: '
            + ', '.join(source.name for source in sources))
    return next(iter(sources), None)


def compiled_overlay(overlay_source):
    completed = subprocess.run(
        ['dtc', '-@', '-q', '-I', 'dts', '-O', 'dtb', '-o', '-', str(overlay_source)],
        capture_output=True, check=True)
    return BytesIO(completed.stdout)


def header_overlay(overlay_source):
    extlinux_line_present(
        name=f'Check {HEADER_OVERLAY_BOOT_ENTRY} entry',
        pattern=f'^LABEL {HEADER_OVERLAY_BOOT_ENTRY}$',
        finding=f'no {HEADER_OVERLAY_BOOT_ENTRY} entry in extlinux.conf')
    extlinux_line_present(
        name='Check DEFAULT line', pattern='^DEFAULT ',
        finding='no DEFAULT line in extlinux.conf')
    extlinux_line_present(
        name='Check OVERLAYS line', pattern='^[[:space:]]*OVERLAYS ',
        finding=f'{HEADER_OVERLAY_BOOT_ENTRY} has no OVERLAYS line')
    installed_overlay_path = f'/boot/{overlay_source.stem}.dtbo'
    installed_overlay = files.put(
        name=f'Install {installed_overlay_path}', src=compiled_overlay(overlay_source),
        dest=installed_overlay_path, user='root', group='root', mode='644')
    default_entry = files.line(
        name=f'Boot {HEADER_OVERLAY_BOOT_ENTRY} by default', path=JETSON_EXTLINUX_CONFIG_PATH,
        line='^DEFAULT .*', replace=f'DEFAULT {HEADER_OVERLAY_BOOT_ENTRY}')
    loaded_overlay = files.line(
        name=f'Load {installed_overlay_path}', path=JETSON_EXTLINUX_CONFIG_PATH,
        line='^[[:space:]]*OVERLAYS .*', replace=f'\tOVERLAYS {installed_overlay_path}')
    return [installed_overlay, default_entry, loaded_overlay]


@deploy('Jetson boot')
def jetson_boot(machine):
    extlinux_line_present(
        name='Check APPEND line', pattern=APPEND_LINE_PATTERN,
        finding='no APPEND line in extlinux.conf')
    boot_changes = [kernel_argument(name='Disable USB autosuspend', argument=USB_AUTOSUSPEND_OFF)]
    overlay_source = header_overlay_source(machine)
    if overlay_source:
        boot_changes += header_overlay(overlay_source)
    files.file(
        name='Flag reboot for boot changes', path=REBOOT_REQUIRED_PATH, touch=True,
        _if=any_changed(*boot_changes))


@deploy('System services')
def system_services():
    if host.data.get('user_groups'):
        server.user(
            name=f'Add {ROBOT_USER} to {", ".join(host.data.user_groups)}', user=ROBOT_USER,
            groups=host.data.user_groups, append=True, ensure_home=False)
    if host.data.get('packages'):
        apt.packages(name=f'Install {", ".join(host.data.packages)}',
                     packages=host.data.packages)
    for unit in host.data.get('disabled_units', []):
        systemd.service(name=f'Disable {unit}', service=unit, running=False, enabled=False)
    for unit in host.data.get('enabled_units', []):
        systemd.service(name=f'Enable {unit}', service=unit, running=True, enabled=True)


@deploy('Robot units')
def robot_units(machine):
    installed_units = [
        install_file(SYSTEMD_DIRECTORY / unit, f'{INSTALLED_UNIT_DIRECTORY}/{unit}')
        for unit in INSTALLED_UNIT_FILES]
    install_file(
        SYSTEMD_DIRECTORY / 'robot-yaml-watch', '/usr/local/bin/robot-yaml-watch', mode='755')
    hostapd_config = MACHINES_DIRECTORY / machine.name / 'hostapd.conf'
    if hostapd_config.is_file():
        install_file(hostapd_config, '/etc/hostapd/hostapd.conf', mode='600')
        systemd.service(name='Enable hostapd', service='hostapd', running=None, enabled=True)
    # Unit files written just before a power cut came back empty.
    server.shell(
        name='Flush unit files to disk',
        commands=[shlex.join(
            ['sync', *[f'{INSTALLED_UNIT_DIRECTORY}/{unit}' for unit in INSTALLED_UNIT_FILES]])],
        _if=any_changed(*installed_units))
    systemd.daemon_reload(name='Reload systemd units', _if=any_changed(*installed_units))
    for domain in DOMAINS:
        systemd.service(
            name=f'Set {domain_service(domain)} enablement', service=domain_service(domain),
            running=None, enabled=domain in machine.domains)
    for service in ALWAYS_ENABLED_SERVICES:
        systemd.service(name=f'Enable {service}', service=service, running=None, enabled=True)


@deploy('Robot system')
def robot_system():
    machine = load_machine(host.data.robot)
    robot_hardware()
    pixi()
    udev_rules()
    persistent_journal()
    files.link(
        name='Boot to multi-user target', path=f'{INSTALLED_UNIT_DIRECTORY}/default.target',
        target=MULTI_USER_TARGET)
    if 'network_manager' in host.groups:
        wifi_profiles()
    if 'raspberry_pis' in host.groups:
        raspberry_pi_boot()
    if 'jetsons' in host.groups:
        jetson_boot(machine)
    system_services()
    robot_units(machine)
