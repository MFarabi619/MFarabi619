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


from dataclasses import dataclass

NANOSECONDS_PER_MICROSECOND = 1_000


@dataclass(frozen=True)
class ServoCalibration:
    lower_position_radians: float
    upper_position_radians: float
    lower_pulse_microseconds: float
    upper_pulse_microseconds: float

    def __post_init__(self):
        if self.upper_position_radians <= self.lower_position_radians:
            raise ValueError('upper_position_radians must exceed lower_position_radians')

    def clamp(self, position_radians):
        return min(max(position_radians, self.lower_position_radians), self.upper_position_radians)

    def pulse_nanoseconds_from_position_radians(self, position_radians):
        travel_fraction = (
            (self.clamp(position_radians) - self.lower_position_radians)
            / (self.upper_position_radians - self.lower_position_radians))
        pulse_microseconds = self.lower_pulse_microseconds + travel_fraction * (
            self.upper_pulse_microseconds - self.lower_pulse_microseconds)
        return round(pulse_microseconds * NANOSECONDS_PER_MICROSECOND)
