# TrailCam — hardware notes

Invented sample notes for the public demo and eval.

## Cameras

Two Browning units strapped to trees at 60 cm height, angled slightly down. A third camera
is planned for the creek crossing.

## Power

Each camera runs on 8 AA lithium cells, which last about 5 months. Alkaline cells died in
3 weeks in freezing weather.

## Storage

32 GB SD cards. One card failed after 14 months of nightly reads; the cards are now
replaced yearly.

## Shed computer

The Raspberry Pi 5 boots from an NVMe drive because the SD card boot image corrupted twice
after power cuts.

## Problems

### False triggers
Sunlit grass moving in wind produced up to 900 empty frames a day. Lowering the motion
sensitivity to "medium" and trimming the grass halved that.

### Lens fogging
Morning dew fogged the lens until a small rain hood was added.
