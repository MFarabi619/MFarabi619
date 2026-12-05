# Copyright 2026 Mumtahin Farabi
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL
# THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.


import os
import time

PWM_EXPORT_MAX_ATTEMPTS = 500
PWM_EXPORT_RETRY_DELAY_SECONDS = 0.01
NANOSECONDS_PER_SECOND = 1_000_000_000


def write_sysfs(path, value):
    with open(path, 'w') as file:
        file.write(value)


class PwmChannel:
    def __init__(self, chip, channel, period_nanoseconds):
        self.period_nanoseconds = period_nanoseconds
        self.channel_directory = f'/sys/class/pwm/pwmchip{chip}/pwm{channel}'
        duty_path = f'{self.channel_directory}/duty_cycle'
        if not os.access(self.channel_directory, os.F_OK):
            write_sysfs(f'/sys/class/pwm/pwmchip{chip}/export', str(channel))
        for _ in range(PWM_EXPORT_MAX_ATTEMPTS):
            if os.access(duty_path, os.W_OK):
                break
            time.sleep(PWM_EXPORT_RETRY_DELAY_SECONDS)
        write_sysfs(duty_path, '0')
        write_sysfs(f'{self.channel_directory}/period', str(period_nanoseconds))
        write_sysfs(f'{self.channel_directory}/enable', '1')
        self.duty_file = open(duty_path, 'w')
        self.last_duty_nanoseconds = 0

    def write_duty_nanoseconds(self, duty_nanoseconds):
        if duty_nanoseconds == self.last_duty_nanoseconds:
            return
        self.duty_file.seek(0)
        self.duty_file.write(str(duty_nanoseconds))
        self.duty_file.flush()
        self.last_duty_nanoseconds = duty_nanoseconds

    def close(self):
        self.write_duty_nanoseconds(0)
        write_sysfs(f'{self.channel_directory}/enable', '0')
        self.duty_file.close()
