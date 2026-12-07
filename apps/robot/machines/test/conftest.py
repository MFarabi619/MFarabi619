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


import importlib.util
import os
import sys

from rich.box import ROUNDED
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


def import_source_package(name, directory):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(directory, '__init__.py'), submodule_search_locations=[directory])
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    return package


import_source_package(
    'robot_machines', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

# pyinfra runs from apps/robot, so provisioning is imported as machines.provisioning.
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    suite_tallies = {}
    for outcome in ('passed', 'failed', 'skipped'):
        for report in terminalreporter.stats.get(outcome, []):
            if outcome != 'skipped' and report.when != 'call':
                continue
            suite = report.nodeid.split('::')[0].split('/')[-1]
            suite_tally = suite_tallies.setdefault(
                suite, {'passed': 0, 'failed': 0, 'skipped': 0, 'duration': 0.0})
            suite_tally[outcome] += 1
            suite_tally['duration'] += getattr(report, 'duration', 0.0)
    if not suite_tallies:
        return

    from machines.terminal_theme import TERMINAL_THEME

    console = Console(theme=TERMINAL_THEME)
    table = Table(
        title='robot tests', box=ROUNDED, border_style='border', title_justify='left')
    table.add_column('suite')
    table.add_column('pass', justify='right')
    table.add_column('fail', justify='right')
    table.add_column('skip', justify='right')
    table.add_column('time', justify='right')
    table.add_column('', justify='center')

    total = {'passed': 0, 'failed': 0, 'skipped': 0}
    for suite in sorted(suite_tallies):
        suite_tally = suite_tallies[suite]
        for outcome in total:
            total[outcome] += suite_tally[outcome]
        mark = Text('✓', style='pass') if suite_tally['failed'] == 0 else Text(
            '✗', style='fail')
        table.add_row(
            suite,
            Text(str(suite_tally['passed']), style='pass'),
            Text(str(suite_tally['failed']), style='fail' if suite_tally['failed'] else 'dim'),
            Text(str(suite_tally['skipped']), style='skip' if suite_tally['skipped'] else 'dim'),
            f"{suite_tally['duration'] * 1000:.0f} ms",
            mark)
    console.print(table)

    banner = Text.assemble(
        ('✓ ', 'pass'), f"{total['passed']} passed",
        ('   ✗ ', 'fail'), f"{total['failed']} failed",
        ('   • ', 'skip'), f"{total['skipped']} skipped")
    console.print(Panel(
        banner, border_style='pass' if total['failed'] == 0 else 'fail'))
