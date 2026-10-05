# LangCards — devlog

Invented sample notes for the public demo and eval.

## Overview

A flashcard app for learning Portuguese vocabulary, built with React Native and Expo.

## Scheduling

Cards are scheduled with the FSRS algorithm. The older SM-2 schedule showed easy cards too
often; average daily reviews fell from 140 to 95 after switching.

## Sync

Reviews sync between phone and tablet through a small Cloudflare Worker with D1. Conflicts
are resolved per card by keeping the review with the later timestamp.

## Audio

Pronunciation clips are generated ahead of time and cached on the device, 31 MB for
4,000 words.

## Bugs

### Streak reset while travelling
The streak was computed in UTC, so a review late in the evening counted for the next day.
It now uses the device's local date.

### App froze opening a large deck
All 4,000 cards were rendered at once. Switching to a virtualized list fixed it.

## Rejected ideas

- Leaderboards: competing on streaks encouraged rushing through reviews.
