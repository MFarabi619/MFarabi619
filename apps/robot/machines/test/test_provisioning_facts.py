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

from pyinfra_testing.facts import make_fact_tests

FACT_CASES_DIRECTORY = Path(__file__).parent / 'facts'

for fact_path in sorted(case.name for case in FACT_CASES_DIRECTORY.iterdir() if case.is_dir()):
    locals()[fact_path] = make_fact_tests('machines', fact_path, FACT_CASES_DIRECTORY / fact_path)
