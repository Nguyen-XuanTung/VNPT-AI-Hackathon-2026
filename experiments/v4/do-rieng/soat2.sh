#!/bin/bash
# soat2.sh   So hai kiểu soát trên các lượt cũ, từng nhóm nhỏ để không chạm 600 giây của kit.
cd "$(dirname "$0")/../.."; i=0
for c in A-d1,D-d1,D-f-3,vidu/d1 A-f-1,A-f-2,A-f-3b,A-d6 A-s-1,F-s-1,A-w-2,A-d5 A-w-1,A-d3,S-w-2,S-f-2; do i=$((i+1)); LAB=audit2 CASES=$c CAP=1500000 bash runs/v4_dev/lab.sh ${1:-l4-s2}-$i runs/kit/tasks/examples d2.tra-nhieu-ma.s0004 > /dev/null 2>&1; done; echo XONG
