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


import math
import subprocess

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import JointState
from servo_calibration import ServoCalibration
from sysfs_pwm import PwmChannel

SERVO_PERIOD_NANOSECONDS = 20_000_000


def select_pin_function(gpio_line, pin_function):
    subprocess.run(['pinctrl', 'set', str(gpio_line), pin_function], check=True)


class PwmServoDriver(Node):
    def __init__(self):
        super().__init__('pwm_servo_driver')
        self.declare_parameter('joint_name', '')
        self.declare_parameter('pwm_chip', 0)
        self.declare_parameter('pwm_channel', 0)
        self.declare_parameter('gpio_line', 0)
        self.declare_parameter('pwm_pin_function', '')
        self.declare_parameter('lower_position_radians', 0.0)
        self.declare_parameter('upper_position_radians', 0.0)
        self.declare_parameter('lower_pulse_microseconds', 0.0)
        self.declare_parameter('upper_pulse_microseconds', 0.0)

        self.joint_name = self.get_parameter('joint_name').value
        self.calibration = ServoCalibration(
            self.get_parameter('lower_position_radians').value,
            self.get_parameter('upper_position_radians').value,
            self.get_parameter('lower_pulse_microseconds').value,
            self.get_parameter('upper_pulse_microseconds').value)
        pwm_pin_function = self.get_parameter('pwm_pin_function').value
        if pwm_pin_function:
            select_pin_function(self.get_parameter('gpio_line').value, pwm_pin_function)
        self.pwm = PwmChannel(
            self.get_parameter('pwm_chip').value,
            self.get_parameter('pwm_channel').value,
            SERVO_PERIOD_NANOSECONDS)

        self.feedback_publisher = self.create_publisher(
            JointState, 'joint_feedback', qos_profile_sensor_data)
        self.command_subscription = self.create_subscription(
            JointState, 'joint_commands', self.on_joint_commands, qos_profile_sensor_data)

    def on_joint_commands(self, message):
        if self.joint_name not in message.name:
            return
        joint_index = message.name.index(self.joint_name)
        if (joint_index >= len(message.position)
                or not math.isfinite(message.position[joint_index])):
            return
        position_radians = self.calibration.clamp(message.position[joint_index])
        self.pwm.write_duty_nanoseconds(
            self.calibration.pulse_nanoseconds_from_position_radians(position_radians))

        feedback = JointState()
        feedback.header.stamp = self.get_clock().now().to_msg()
        feedback.name = [self.joint_name]
        feedback.position = [position_radians]
        self.feedback_publisher.publish(feedback)


def main():
    rclpy.init()
    node = PwmServoDriver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.pwm.close()


if __name__ == '__main__':
    main()
