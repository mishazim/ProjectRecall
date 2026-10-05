# ChessCoach — next steps

Invented sample notes for the public demo and eval.

## Overview

Analyses a player's games and points out recurring mistakes. A Rust command-line tool that
drives Stockfish over UCI.

## Analysis

Every move is evaluated at depth 18. A blunder is a move that loses more than
200 centipawns. Analysing one game takes about 40 seconds on 8 threads.

## Mistake patterns

Blunders are tagged by motif: hanging piece, missed fork, back-rank mate. Tagging is
rule-based; a small neural classifier was tried and agreed with the rules 94% of the time,
so it was dropped.

## Performance

The first version started a new engine process for every position and spent most of its
time on startup. Keeping one engine alive per thread made analysis 6x faster.

## Importing games

Games are pulled from the Lichess API as PGN. The API allows 20 games per second with a token.

## Output

A report in Markdown with a diagram for each of the five worst blunders, rendered as SVG.

## To do

- [ ] Opening repertoire gaps
- [ ] Time-trouble statistics from clock data
