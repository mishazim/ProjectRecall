# HomeLab — network notes

Invented sample notes for the public demo and eval.

## Layout

Three VLANs: 10 for trusted devices, 20 for IoT and 30 for guests. IoT devices cannot open
connections to the trusted VLAN.

## DNS

Pi-hole runs on hermes and forwards to Unbound. Local names use the `home.arpa` zone. About
23% of queries are blocked.

## VPN

WireGuard runs on the router. Phones dropped large transfers until the MTU was lowered
to 1380.

## Incidents

### Whole house lost DNS
hermes ran out of disk because the Pi-hole query log grew to 26 GB. Log retention is now
14 days.

### Slow Wi-Fi upstairs
The upstairs access point had fallen back to a 100 Mbit link because of a damaged cable.
Replacing the cable restored gigabit.

## Monitoring

Uptime Kuma checks every service each minute and posts to a ntfy topic. Prometheus and
Grafana were removed as overkill for three machines.
