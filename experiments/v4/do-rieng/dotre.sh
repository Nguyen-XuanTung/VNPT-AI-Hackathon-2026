#!/bin/bash
# dotre.sh   Đo nhanh gateway đang giữ request bao lâu: 6 lời gọi vài chữ tới V Pro. In các số giây.
cd "$(dirname "$0")/../.."; n="l4-tre$(date +%H%M)"; LAB=luong REPS=2 CAP=50000 timeout 200 bash runs/v4_dev/lab.sh "$n" runs/kit/tasks/examples d2.tra-nhieu-ma.s0004 > /dev/null 2>&1; echo "$(date +%H:%M) $(grep -hE '^(trọn|luồng)' runs/kit/jobs/$n/*__*/agent/lab.txt | tr '\n' ' ')" | tee -a runs/v4_dev/dotre.log
