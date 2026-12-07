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

from pyinfra_testing.operations import make_operation_tests

OPERATION_CASES_DIRECTORY = Path(__file__).parent / 'operations'

for operation_path in sorted(
        case.name for case in OPERATION_CASES_DIRECTORY.iterdir() if case.is_dir()):
    locals()[operation_path] = make_operation_tests(
        'machines', operation_path, OPERATION_CASES_DIRECTORY / operation_path)
