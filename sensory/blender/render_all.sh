#!/bin/bash
# side-view sprite loops for the 3D vehicles video (12 frames = one wheel turn)
M="/opt/kids_channel/assets/3d/kenney_car_kit/src/Models/GLB format"
OUT=/opt/kids_channel/assets/3d/sprites
for m in firetruck ambulance police garbage-truck tractor tractor-shovel delivery taxi van race; do
  [ -f "$OUT/$m/f11.png" ] && continue
  blender -b -noaudio --python /opt/kids_channel/sensory/blender/vehicle_sprites.py -- "$M/$m.glb" "$OUT/$m" 12 1024 side > /dev/null 2>&1
  echo "$m done"
done
