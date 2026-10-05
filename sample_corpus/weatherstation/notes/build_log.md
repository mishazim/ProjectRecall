# WeatherStation — build log

Invented sample notes for the public demo and eval.

## Hardware

An ESP32 with a BME280 for temperature, humidity and pressure, plus a tipping-bucket rain
gauge. It sits on a pole 2 m above the lawn.

## Power

An 18650 cell charged by a 6 V solar panel. Deep sleep between readings brings the average
draw to 0.4 mA, and the cell lasts about 3 weeks without sun.

## Data path

Readings are published over MQTT every 5 minutes to Mosquitto, then written to InfluxDB by
Telegraf. Raw readings are kept for 1 year and hourly means forever.

## Bugs

### Temperature read 4 degrees high at noon
The sensor sat in direct sun. A louvred radiation shield printed in white PETG fixed it.

### Station went silent for two days
The Wi-Fi reconnect loop never timed out after the router restarted. A watchdog now reboots
the board after 10 minutes offline.

### Rain gauge double-counted
Switch bounce produced two pulses per tip. A 50 ms debounce in the interrupt handler fixed it.

## Dashboard

Grafana shows the last 7 days by default. A panel compares readings with the airport
station 9 km away.
