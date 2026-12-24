#!/bin/bash
set -e
sysctl -w vm.max_map_count=262144
exec java -jar /app/search-node.jar
