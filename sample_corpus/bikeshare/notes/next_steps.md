# BikeShare Map — next steps

Invented sample notes for the public demo and eval.

## Overview

Shows how many bikes and docks are free at each station, with a forecast for the next hour.
Go backend, SvelteKit front end.

## Data pipeline

The GBFS station-status feed is polled every 60 seconds. Snapshots go into TimescaleDB, and
data older than 90 days is downsampled to 15-minute averages.

## Forecast

A gradient-boosted model predicts free bikes 30 minutes ahead from hour, weekday, weather
and the last three readings. Mean absolute error is 1.8 bikes, against 2.9 for "same as now".

## Deployment

Runs on a Hetzner VPS with 2 GB of memory behind Caddy. Memory grew steadily until the HTTP
client was reused instead of created per poll; each new client leaked a connection pool.

## Known problems

- Stations that are moved keep their old coordinates until the next full sync at midnight.
- The weather API allows 1,000 calls a day, so weather is refreshed only every 10 minutes.

## Ideas

- Alert when a favourite station is about to run empty
- Heat map of where bikes pile up on weekends
