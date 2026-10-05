# TrailCam

Classifies animals in camera-trap photos and posts a daily digest.

## Hardware

Two Browning trail cameras write to SD cards. A Raspberry Pi 5 in the shed pulls the cards'
contents over a USB hub every night at 02:00 and runs inference.

## Running it

```
python -m trailcam.ingest --source /mnt/sd
python -m trailcam.digest --email
```

## Digest

The digest is an HTML email with one thumbnail per species sighting, sent at 07:30. It is
built with Jinja2 and sent through a Fastmail SMTP app password stored in the system keyring.
