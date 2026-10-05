# PixelQuest — devlog

Invented sample notes for the public demo and eval.

## Engine choices

The game is a 2D platformer written in Rust with the Bevy engine. Godot was the first choice
but was dropped because the team wanted deterministic fixed-step physics for speedrun replays.

## Physics

The simulation runs at a fixed 120 Hz and rendering interpolates between steps. Coyote time is
6 frames and the jump buffer is 8 frames; playtesters called the controls "floaty" until both
were added.

## Performance

Frame time spiked to 30 ms in the forest level. The cause was 9,000 individual leaf sprites
each issuing its own draw call. Batching them into a single texture atlas brought the frame
time down to 4 ms.

## Save system

Saves are written as RON files with a version number. A migration function runs for each
version step, so a save from version 2 loads by applying the 2-to-3 and 3-to-4 migrations in order.

## Audio

Music is streamed as Ogg Vorbis and sound effects are preloaded WAV files. The soundtrack
license from the composer allows commercial release but not a separate soundtrack sale.
