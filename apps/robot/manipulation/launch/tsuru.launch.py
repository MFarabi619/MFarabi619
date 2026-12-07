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


from better_launch import launch_this
from robot_boot.launch_policy import include


@launch_this
def tsuru(
    arm: str = 'arm_0',
    gripper_pwm_chip: int = 0,
    gripper_pwm_channel: int = 0,
    gripper_gpio_line: int = 0,
    gripper_pwm_pin_function: str = '',
    gripper_lower_position_radians: float = 0.0,
    gripper_upper_position_radians: float = 0.0,
    gripper_closed_pulse_microseconds: float = 0.0,
    gripper_open_pulse_microseconds: float = 0.0,
):
    include(
        'robot_drivers', 'pwm_servo_driver.launch.py',
        node_name=f'{arm}_gripper_servo_driver',
        joint_name=f'{arm}_gripper_joint',
        pwm_chip=gripper_pwm_chip,
        pwm_channel=gripper_pwm_channel,
        gpio_line=gripper_gpio_line,
        pwm_pin_function=gripper_pwm_pin_function,
        lower_position_radians=gripper_lower_position_radians,
        upper_position_radians=gripper_upper_position_radians,
        lower_pulse_microseconds=gripper_open_pulse_microseconds,
        upper_pulse_microseconds=gripper_closed_pulse_microseconds,
        joint_commands_topic=f'manipulators/{arm}/joint_commands',
        joint_feedback_topic=f'manipulators/{arm}/joint_feedback',
    )
