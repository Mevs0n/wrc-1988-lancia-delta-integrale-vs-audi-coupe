#!/bin/sh
# Makes a whole stage.   STAGE=cropton DEM=dem.npz BUILD_DIR=… OUT=public/assets/rac sh pipeline/tracks/all.sh      (python with numpy, scipy, pillow; node; g++)
set -e; cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1
python3 plants.py; python3 props.py; python3 light.py $1 & L=$!; python3 ground.py road; python3 ground.py land; wait $L; python3 ground.py track; python3 settle.py
