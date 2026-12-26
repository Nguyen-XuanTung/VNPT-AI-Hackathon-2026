#!/bin/bash
# soat.sh <model> <think> <hậu tố>   Soát bằng lời, một model, lần lượt các đề có bộ bài đúng/sai.
cd "$(dirname "$0")/../.."
for t in ${DE:-f-1 f-2 f-3 s-1}; do LAB=audit LAB_CHECK=v4_blind/a/check NOTES=0 REPS=${REPS:-1} CAP=600000 AK="audit_model=$1 think=$2" bash runs/v4_dev/lab.sh l4-au$3-$t-$1 runs/v4_blind/a/tasks $t 2>&1 | tail -n 3 | cut -c1-600; done; echo XONG
