# Changelog: Layer Intervalometer, park the head

## 0.0.2

The head now goes to the spot and back at your printer's own top speed and acceleration (the
`max_velocity` and `max_accel` in printer.cfg), instead of whatever the slicer had set for the
layer. On the first layers that was a slow first-layer acceleration, and the park crawled. The
speed and acceleration the print had are put back as soon as the head is back. Works with every
Layer Intervalometer from 0.0.14 on; 0.0.14 and 0.0.15 still ask for 150 mm/s, which is kept.

## 0.0.1

The first version: the `LI_PARK_SHOT` macro, for parked pictures with Layer Intervalometer 0.0.14
or newer. It does nothing unless the plugin has asked for a park, so a file sliced with the line
prints as before without the plugin. It lives in its own package so that the plugin's updates
never restart Klipper; this one restarts Klipper when it is installed.
