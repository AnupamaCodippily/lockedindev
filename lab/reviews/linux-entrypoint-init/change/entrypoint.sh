#!/bin/bash

cleanup() {
  kill -9 $(jobs -p)
}
trap cleanup EXIT

python metrics_helper.py &

while true; do
  python worker.py
  echo "worker stopped, restarting"
  sleep 1
done

exit 0
