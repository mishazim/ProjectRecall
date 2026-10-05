# StarHopper — devlog

Invented sample notes for the public demo and eval.

## Engine choices

A top-down space shooter made in Godot 4 with GDScript. Unity was ruled out after the
runtime fee announcement.

## Movement

The ship uses Newtonian drift with a damping factor of 0.92 per frame. Without damping,
playtesters could not stop the ship and called it "slippery".

## Performance

Frame rate fell below 30 fps when more than 400 bullets were on screen. Each bullet was a
full scene with its own script. Moving bullets into a MultiMesh with one manager script
holds 60 fps at 3,000 bullets.

## Save system

Progress is a single JSON file. A save corrupted by a crash during writing led to writing a
temporary file first and renaming it over the old one.

## Audio

Music is original chiptune written in FamiTracker. Sound effects come from a CC0 pack, so
there are no licence limits on selling a soundtrack.

## Difficulty

Enemy waves are built from a budget of points that grows 15% each wave. A fixed list of
waves felt repetitive after the third run.
