# PixelQuest — release plan

Invented sample notes for the public demo and eval.

## Builds

GitHub Actions builds Windows, Linux and macOS on every tag. The macOS build is notarized,
which adds about 6 minutes.

## Store page

The Steam page went live with a demo of the first two levels. Wishlists reached 1,900 in the
first month.

## Controller support

Gamepads go through the gilrs crate. The Switch Pro controller reported swapped A and B
buttons until a mapping override was added.

## Bugs found in the demo

### Crash on ultrawide monitors
The camera assumed a 16:9 aspect ratio and divided by zero in the letterbox calculation
at 32:9.

### Speedrun timer drift
The timer counted rendered frames instead of physics steps, so it ran slow on 60 Hz displays.

## Pricing

The launch price is planned at 14.99 with a 10% launch discount.
