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


import argparse
import json
import socket
import sys
import time

from robot_boot.zenoh_router import connect_to_zenoh_router
from robot_machines.machine import MachineError, load_machine

CHECK_TIMEOUT_SECONDS = 15.0
NAV2_SERVERS = ('controller_server', 'planner_server', 'bt_navigator')
ALL_SCOPE = 'all'
REACHABILITY_SCOPE = 'reachability'


def check_result(check, passed, detail=''):
    return {'check': check, 'passed': passed, 'detail': detail}


def parse_probe_results(output_lines, check):
    for line in reversed(output_lines):
        if line.startswith('['):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
    last_output = next(
        (line.strip() for line in reversed(output_lines) if line.strip()), 'no output')
    return [check_result(check, False, last_output)]


def parse_arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument('--robot', default='taro')
    parser.add_argument('--scope', choices=(ALL_SCOPE, REACHABILITY_SCOPE), default=ALL_SCOPE)
    return parser.parse_args()


def robot_topic(machine, name):
    return f'/{name}' if machine.is_arm_only else f'/{machine.namespace}/{name}'


def spin_until_received(rclpy, node, received, required_checks, poll):
    deadline = time.monotonic() + CHECK_TIMEOUT_SECONDS
    while time.monotonic() < deadline and not all(key in received for key in required_checks):
        rclpy.spin_once(node, timeout_sec=0.2)
        poll()


def poll_nothing():
    return None


def subscribe(node, received, message_type, topic, key, qos):
    def record(message):
        received[key] = message
    node.create_subscription(message_type, topic, record, qos)


def transient_local_qos():
    from rclpy.qos import DurabilityPolicy, QoSProfile
    return QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)


def nav2_poller(node, machine, received, nav2_server_states):
    from lifecycle_msgs.srv import GetState

    clients = {
        server: node.create_client(GetState, robot_topic(machine, f'{server}/get_state'))
        for server in NAV2_SERVERS}
    pending_requests = {}

    def poll():
        for server, client in clients.items():
            request = pending_requests.get(server)
            if request is not None and request.done():
                if request.result() is not None:
                    nav2_server_states[server] = request.result().current_state.label
                del pending_requests[server]
            if server not in pending_requests and nav2_server_states.get(server) != 'active' \
                    and client.service_is_ready():
                pending_requests[server] = client.call_async(GetState.Request())
        if len(nav2_server_states) == len(clients) \
                and all(state == 'active' for state in nav2_server_states.values()):
            received['nav2'] = nav2_server_states

    return poll


def reachability_results(rclpy, node, machine):
    from std_msgs.msg import String

    received = {}
    subscribe(node, received, String, robot_topic(machine, 'robot_description'), 'urdf',
              transient_local_qos())
    spin_until_received(rclpy, node, received, ['urdf'], poll_nothing)
    return [check_result(
        f'ROS graph from {socket.gethostname()}', 'urdf' in received,
        '' if 'urdf' in received else 'robot_description not received')]


def ros_results(rclpy, node, machine):
    from rclpy.qos import qos_profile_sensor_data
    from robot_platform_msgs.msg import Feedback
    from sensor_msgs.msg import CompressedImage, JointState
    from std_msgs.msg import String
    from tf2_msgs.msg import TFMessage

    received = {}
    nav2_server_states = {}
    poll = poll_nothing
    subscribe(node, received, String, robot_topic(machine, 'robot_description'), 'urdf',
              transient_local_qos())
    required_checks = ['urdf']
    if machine.is_arm_only:
        subscribe(node, received, JointState, robot_topic(machine, 'joint_states'),
                  'joint_states', 10)
        required_checks.append('joint_states')
    else:
        subscribe(node, received, TFMessage, robot_topic(machine, 'tf'), 'tf', 10)
        subscribe(node, received, TFMessage, '/tf', 'bare_tf', 10)
        subscribe(node, received, Feedback, robot_topic(machine, 'platform/motors/feedback'),
                  'motor_feedback', qos_profile_sensor_data)
        required_checks += ['tf', 'motor_feedback']
    if machine.enabled_cameras:
        subscribe(node, received, CompressedImage,
                  robot_topic(machine, 'sensors/camera_0/color/image_raw/compressed'),
                  'camera', qos_profile_sensor_data)
        required_checks.append('camera')
    if not machine.is_arm_only and (
            machine.behaviors.nav2_person_follow or machine.behaviors.nav2_navigate_to_pose):
        poll = nav2_poller(node, machine, received, nav2_server_states)
        required_checks.append('nav2')

    spin_until_received(rclpy, node, received, required_checks, poll)
    nav2_detail = ', '.join(f'{server} {state}' for server, state in nav2_server_states.items())
    results = [
        check_result(
            key, key in received, nav2_detail if key == 'nav2' and key not in received else '')
        for key in required_checks]
    if 'urdf' in received and '<robot' not in received['urdf'].data:
        results.append(check_result('urdf_content', False, 'robot_description is not a URDF'))
    if not machine.is_arm_only:
        results.append(check_result(
            'no bare /tf leak', 'bare_tf' not in received,
            'transforms published on un-namespaced /tf' if 'bare_tf' in received else ''))
    return results


def probe(machine, scope):
    import rclpy

    try:
        rclpy.init()
    except Exception:
        return [check_result('zenoh router', False, f'{machine.mdns_hostname} unreachable')]
    node = rclpy.create_node('robot_health')
    try:
        if scope == REACHABILITY_SCOPE:
            return reachability_results(rclpy, node, machine)
        return ros_results(rclpy, node, machine)
    finally:
        node.destroy_node()
        rclpy.shutdown()


def main():
    arguments = parse_arguments()
    try:
        machine = load_machine(arguments.robot)
    except MachineError as error:
        sys.exit(str(error))
    connect_to_zenoh_router(machine.name)
    results = probe(machine, arguments.scope)
    print(json.dumps(results))
    sys.exit(0 if all(result['passed'] for result in results) else 1)


if __name__ == '__main__':
    main()
