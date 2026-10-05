# TrailCam — next steps

Invented sample notes for the public demo and eval. Nothing here is a real project.

## Status

The wildlife classifier is a ResNet-34 fine-tuned on 41,000 camera-trap images across 23 species.
Validation accuracy is 91.4%. Night-time infrared frames are the weak spot at 78%.

## Bugs fixed

### Training crashed after epoch 3
The DataLoader workers were leaking file handles because each worker reopened the HDF5 archive
on every batch. Opening the archive once per worker in `worker_init_fn` fixed it. Symptom was
`OSError: Too many open files` roughly 40 minutes into a run.

### Deer mislabeled as elk
About 600 labels from the second volunteer batch were swapped. Relabeling them raised deer
recall from 0.71 to 0.89.

## Decisions

- Images are resized to 384 px on the long side. 512 px gave only 0.3 points more accuracy
  and doubled training time.
- Empty frames are filtered by a separate motion-detection step before classification, which
  cuts inference volume by about 70%.

## To do

- [ ] Collect more infrared frames for raccoon and opossum
- [ ] Export to ONNX for the Raspberry Pi 5
