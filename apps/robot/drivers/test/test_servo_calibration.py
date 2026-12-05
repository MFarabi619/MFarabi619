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


import pytest

CLOSED_POSITION_RADIANS = -0.85
OPEN_POSITION_RADIANS = 0.0
CLOSED_PULSE_MICROSECONDS = 500.0
OPEN_PULSE_MICROSECONDS = 2500.0
CLOSED_PULSE_NANOSECONDS = 500_000
OPEN_PULSE_NANOSECONDS = 2_500_000
MIDDLE_PULSE_NANOSECONDS = 1_500_000


@pytest.fixture
def gripper_calibration(servo_calibration_module):
    return servo_calibration_module.ServoCalibration(
        CLOSED_POSITION_RADIANS, OPEN_POSITION_RADIANS,
        CLOSED_PULSE_MICROSECONDS, OPEN_PULSE_MICROSECONDS)


def test_limits_map_to_their_measured_pulses(gripper_calibration):
    assert gripper_calibration.pulse_nanoseconds_from_position_radians(
        CLOSED_POSITION_RADIANS) == CLOSED_PULSE_NANOSECONDS
    assert gripper_calibration.pulse_nanoseconds_from_position_radians(
        OPEN_POSITION_RADIANS) == OPEN_PULSE_NANOSECONDS


def test_pulse_is_linear_between_the_limits(gripper_calibration):
    middle_position_radians = (CLOSED_POSITION_RADIANS + OPEN_POSITION_RADIANS) / 2
    assert gripper_calibration.pulse_nanoseconds_from_position_radians(
        middle_position_radians) == MIDDLE_PULSE_NANOSECONDS


def test_positions_past_a_limit_hold_that_limit_pulse(gripper_calibration):
    assert gripper_calibration.pulse_nanoseconds_from_position_radians(
        CLOSED_POSITION_RADIANS - 1.0) == CLOSED_PULSE_NANOSECONDS
    assert gripper_calibration.pulse_nanoseconds_from_position_radians(
        OPEN_POSITION_RADIANS + 1.0) == OPEN_PULSE_NANOSECONDS


def test_clamp_reports_the_position_the_servo_is_sent_to(gripper_calibration):
    assert gripper_calibration.clamp(OPEN_POSITION_RADIANS + 1.0) == OPEN_POSITION_RADIANS


def test_inverted_limits_are_rejected(servo_calibration_module):
    with pytest.raises(ValueError, match='must exceed'):
        servo_calibration_module.ServoCalibration(
            OPEN_POSITION_RADIANS, CLOSED_POSITION_RADIANS,
            CLOSED_PULSE_MICROSECONDS, OPEN_PULSE_MICROSECONDS)
