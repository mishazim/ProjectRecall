# HomeLab — runbook

Invented sample notes for the public demo and eval.

## Machines

| Host | Role | Notes |
| --- | --- | --- |
| atlas | NAS | 4 x 8 TB in RAID-Z1, about 21 TB usable |
| hermes | reverse proxy | Caddy, terminates TLS for every service |
| vulcan | compute | runs the container workloads |

## Backups

Nightly restic snapshots go from atlas to a Backblaze B2 bucket at 03:15. Retention is 7 daily,
4 weekly and 12 monthly snapshots. A restore test is scheduled for the first Sunday of each month.

## Incidents

### Certificates stopped renewing
Caddy could not complete the HTTP-01 challenge after the ISP started blocking inbound port 80.
Switching to the DNS-01 challenge with the Cloudflare plugin fixed it.

### NAS pool degraded
One drive reported 112 reallocated sectors. It was replaced and the resilver took 19 hours.
SMART checks now run weekly and send an alert above 10 reallocated sectors.

## Power

The UPS carries the rack for about 25 minutes. atlas shuts down cleanly when battery charge
drops below 30%, triggered by NUT.
