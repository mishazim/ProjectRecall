# BirdSong — next steps

Invented sample notes for the public demo and eval. Nothing here is a real project.

## Status

The classifier is an EfficientNet-B0 on mel spectrograms, trained on 18,500 five-second clips
covering 64 species. Top-1 accuracy is 83.2% on the held-out recordings. Dawn chorus clips with
overlapping calls are the weak spot at 61%.

## Bugs fixed

### Loss went to NaN in epoch 2
Mixed-precision training overflowed in the log-mel step when a clip was pure silence. Adding an
epsilon of 1e-6 before the log fixed it.

### GPU ran out of memory during validation
Validation ran without `torch.no_grad()`, so gradients piled up until the 8 GB card overflowed.
Wrapping the loop fixed it and made validation 3x faster.

### Robin and blackbird confused
Both sing in the same 2-4 kHz band. Raising the spectrogram resolution from 64 to 128 mel bins
lifted robin precision from 0.66 to 0.81.

## Decisions

- Clips are resampled to 22.05 kHz. 44.1 kHz doubled the preprocessing time for no measurable gain.
- Background-noise augmentation mixes in rain and traffic recordings at a random level
  between 5 and 20 dB SNR.

## Deployment

The model is exported to ONNX and runs on a Raspberry Pi Zero 2 W with a USB microphone.
Inference takes 410 ms per clip, so the device keeps up with real time.

## To do

- [ ] Add a "not a bird" class for dogs and car alarms
- [ ] Try a 3-second window for short calls
