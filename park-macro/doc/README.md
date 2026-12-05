# Layer Intervalometer: park the head

The Klipper macro `LI_PARK_SHOT`, which moves the head out of the camera's way for each picture
taken by Layer Intervalometer, and puts it back.

## Setting it up

1. Install this package. It restarts Klipper once, so not during a print. Without Bespok3d, the
   standalone installer of Layer Intervalometer places the same file when you answer yes to its
   park question.
2. In your slicer's printer settings, put this line in "Timelapse G-code" (Snapmaker Orca and
   Orca Slicer have the field; it is empty by default):

   ```
   LI_PARK_SHOT LAYER={layer_num}
   ```

3. For the last picture, of the finished part, to be parked too, put this line at the very top
   of "Machine end G-code", before anything there moves the head or the bed (Layer
   Intervalometer 0.0.17 or newer):

   ```
   LI_PARK_SHOT LAYER={total_layer_count}
   ```

4. On Layer Intervalometer's page, switch on "Move the head out of the way for each picture",
   and set where the head goes.

**Print sequence "by object" is not tested and not supported for now:** keep the slicer's print
sequence "by layer" while using Layer Intervalometer. "By object" prints each part to the top
before starting the next, so layer numbers repeat per part and the pictures and parks follow
layers that are not the print's.

## What it does

The slicer calls the macro at every layer change. Unless Layer Intervalometer has asked for a
park, it does nothing. When a picture is due, the plugin arms the macro for that layer; at that
layer's change the macro lifts the head by the lift set on the page (no higher than the printer
allows), moves it to the park spot, waits for it to arrive, tells the plugin the head is parked,
waits for the picture, and moves the head back to where it was. The plugin then fires the
camera.

It never retracts or unretracts: the slicer has already retracted when it calls the macro, and
unretracts by itself before the next layer. A slicer that does not retract before its timelapse
G-code may leave a small blob where the head left the print.

**Since 0.1.0, for pictures every few layers, the macro arms itself**: each time it parks, it sets
its next park, the next due layer, so a print of very short layers is parked at every due layer
however quickly the plugin answers. The plugin acknowledges each picture it takes; if it stops,
the macro stops arming itself after 3 parks with no picture, and the print goes on unparked. The
plugin disarms the macro when the print ends. With plugin 0.0.x, or for pictures by time, it parks
once per request, as before. A park that was asked for and never reached is dropped at the next
print.
