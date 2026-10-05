# TransitMap — next steps

Invented sample notes for the public demo and eval.

## Overview

A web map of bus arrival predictions built on the city's GTFS-Realtime feed, with a FastAPI
backend and a MapLibre front end.

## Data pipeline

The vehicle-positions feed is polled every 15 seconds. Positions are stored in PostgreSQL with
PostGIS and snapped to route shapes. Raw positions older than 30 days are rolled up into hourly
averages and deleted.

## Prediction model

Arrival times come from a per-segment median of travel times over the last 4 weeks, bucketed by
hour and weekday. This simple model has a mean absolute error of 68 seconds, against 95 seconds
for the agency's own predictions. A gradient-boosted model was tried and gained only 3 seconds,
so it was not kept.

## Deployment

The API runs on a single Fly.io machine in the Chicago region with 512 MB of memory. It ran out
of memory when the feed parser kept every protobuf message in a list; switching to a streaming
parse fixed that.

## Known problems

- Detoured buses snap to the wrong shape and show impossible arrival times.
- The feed has no data for the night routes between 01:00 and 04:00.

## Ideas

- Push notifications when a bus is 5 minutes from a saved stop
- An accessibility layer showing which stops have shelters and benches
