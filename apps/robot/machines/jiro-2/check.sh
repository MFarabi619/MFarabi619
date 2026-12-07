#!/bin/sh

ssh -q rpi5-16.local '
[ -x ~/.pixi/bin/pixi ] || echo "pixi: not installed"
# [ "$(systemctl is-enabled robot.service 2>/dev/null)" = enabled ] || echo "systemd: robot.service not enabled"
'
