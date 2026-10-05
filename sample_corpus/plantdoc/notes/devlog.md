# PlantDoc — devlog

Invented sample notes for the public demo and eval.

## Overview

A phone app that photographs a leaf and names the disease. The model is a MobileNetV3 trained
on 27,000 leaf photos across 38 disease classes.

## Data problems

### Lab photos did not transfer
Accuracy was 96% on the public dataset but 54% on photos taken in the garden, because the
dataset was shot on plain grey backgrounds. Adding 3,200 field photos brought garden accuracy
to 82%.

### Duplicate photos leaked across the split
Burst shots of the same leaf ended up in both the training and test sets. Splitting by
plant ID instead of by image dropped the reported accuracy by 5 points, which is the honest number.

## Model decisions

- Input size is 224 px. 320 px improved accuracy by 1.1 points but tripled latency on a
  mid-range phone.
- The model is quantized to int8 with TensorFlow Lite and is 4.2 MB on disk.

## App

Built with Flutter. Inference runs on the device, so the app works without a signal in the
field. A result under 0.5 confidence shows "not sure" and asks for a second photo from
another angle.

## Rejected ideas

- Cloud inference: rejected because gardens often have no coverage.
- A chat assistant for treatment advice: out of scope; the app links to the extension
  service's pages instead.
