#!/bin/sh

ssh -q jetson-orin-nano.local '
# nmcli -g NAME connection show 2>/dev/null | grep -qx oak-poe || echo "networkmanager: oak-poe ethernet profile missing (camera link dead)"
[ -x ~/.pixi/bin/pixi ] || echo "pixi: not installed"
# [ "$(systemctl is-enabled robot.service 2>/dev/null)" = enabled ] || echo "systemd: robot.service not enabled"
'
