#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../out"

curl -fsS --max-time 300 "https://overpass-api.de/api/interpreter" \
  --data-urlencode 'data=[out:json][timeout:90];rel(1707121);out geom;' -o nyungwe_osm.json.tmp
mv nyungwe_osm.json.tmp nyungwe_osm.json

curl -fsS --max-time 900 -L -C - -o rwa_sectors.geojson \
  "https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/RWA/ADM3/geoBoundaries-RWA-ADM3.geojson"
