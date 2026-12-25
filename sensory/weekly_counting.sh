#!/bin/bash
# Tuesday counting video for Happy Bear Kids EN (25.12.2026 owner): the stronger long counting formats
# rotate by ISO week — Number Train / Number Carousel / Counting Planes — instead of short "Count 1 to 10 with X & Y".
cd /opt/kids_channel/sensory
case $(( 10#$(date +%V) % 3 )) in
  0) s=make_train_video.py ;;
  1) s=make_carousel_video.py ;;
  *) s=make_planes_video.py ;;
esac
echo "[$(date -u '+%F %T')] weekly counting: $s"
exec python3 "$s" --queue-dir /opt/kids_channel/output/queue
