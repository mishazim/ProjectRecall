# MediaBox — runbook

Invented sample notes for the public demo and eval.

## Hardware

A used mini PC with an Intel N100 and a 2-bay enclosure holding two 12 TB drives in a
mirror, about 11 TB usable.

## Services

Jellyfin serves video and Navidrome serves music. Both run in Docker Compose behind Traefik,
which gets certificates from Let's Encrypt with the TLS-ALPN-01 challenge.

## Transcoding

4K files stuttered on the tablet until hardware transcoding was enabled with Intel
Quick Sync. CPU use fell from 95% to 12% per stream.

## Backups

Only the configuration and the music library are backed up, with Borg to a Hetzner Storage
Box every Sunday at 04:00. Films can be re-ripped, so they are not. Retention is 8 weekly
archives.

## Incidents

### Library scan froze the box
A scan of 14,000 tracks used all the memory because the scanner thread count defaulted
to 16. Setting it to 2 fixed it.

### Drive overheating
One drive reached 58 °C in the enclosure in summer. A 92 mm fan on a USB controller keeps
both under 42 °C.

## Remote access

No ports are forwarded. Family members connect through Tailscale.
