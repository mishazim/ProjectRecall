# TransitMap — front end notes

Invented sample notes for the public demo and eval.

## Map

MapLibre GL with vector tiles from a self-hosted Protomaps file. A single 180 MB PMTiles
file covers the metro area.

## Markers

Buses are drawn as a symbol layer, not as HTML markers. With 700 buses, HTML markers dropped
panning to 12 fps.

## Updates

The browser receives positions over server-sent events. WebSockets were tried first, but the
proxy closed idle connections after 60 seconds.

## Accessibility

Arrival times are also listed in a plain table for screen readers. Route colours are paired
with patterns for colour-blind riders.

## Offline

A service worker caches the tiles and the stop list, so the map opens underground without a
connection and shows the last known times in grey.

## Bugs

### Map jumped on phone rotation
The resize handler ran before the container had its new size. Deferring it with
requestAnimationFrame fixed it.
