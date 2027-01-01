#!/bin/bash
set -e
for pair in "$@"; do
  read -r a b <<<"$pair"
  python3 run.py "$a" "$b" >> completed.log
done
