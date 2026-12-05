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


from better_launch import BetterLaunch, launch_this
from robot_boot.launch_policy import RESPAWN
from robot_boot.zenoh_router import ensure_zenoh_router


@launch_this
def pwm_servo_driver(
    node_name: str = 'pwm_servo_driver',
    joint_name: str = '',
    pwm_chip: int = 0,
    pwm_channel: int = 0,
    gpio_line: int = 0,
    pwm_pin_function: str = '',
    lower_position_radians: float = 0.0,
    upper_position_radians: float = 0.0,
    lower_pulse_microseconds: float = 0.0,
    upper_pulse_microseconds: float = 0.0,
    joint_commands_topic: str = 'joint_commands',
    joint_feedback_topic: str = 'joint_feedback',
):
    bl = BetterLaunch()
    ensure_zenoh_router(bl)
    bl.node(
        package='robot_drivers',
        executable='pwm_servo_driver',
        name=node_name,
        params={
            'joint_name': joint_name,
            'pwm_chip': pwm_chip,
            'pwm_channel': pwm_channel,
            'gpio_line': gpio_line,
            'pwm_pin_function': pwm_pin_function,
            'lower_position_radians': lower_position_radians,
            'upper_position_radians': upper_position_radians,
            'lower_pulse_microseconds': lower_pulse_microseconds,
            'upper_pulse_microseconds': upper_pulse_microseconds,
        },
        remaps={
            'joint_commands': joint_commands_topic,
            'joint_feedback': joint_feedback_topic,
        },
        **RESPAWN,
    )
