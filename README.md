# PhotoSem

A desktop photo library that groups photos by visual similarity and supports
Chinese text-to-image search. Everything runs locally — no upload, no cloud.

## Features

- **Auto grouping** — clusters visually similar photos without labels or a
  preset number of categories. Every run is a full rebuild, so adding photos
  simply re-partitions the library.
- **Text search** — query the library in Chinese/English, e.g. `海边日落` or `Cat`,
  and get ranked results in a 30-40 milliseconds.
- **Incremental indexing** — files are content-addressed, so only new or
  changed photos are ever hashed or embedded again.

## Requirements

- Python 3.10+
- A CPU is enough; a CUDA GPU makes indexing roughly an order of magnitude faster.

```bash
pip install -r requirements.txt
```

Model weights (DINOv2, Chinese-CLIP) are downloaded on first run, so the first
launch needs network access and takes a few minutes.

## Usage

```bash
python main.py
```

1. **Set photo source** — add one or more folders.
2. Wait for indexing (progress in the status bar).
3. **Start analysis** — clusters appear as cards.
4. **Text search** — type a Chinese query, results update after a short debounce.

## Current implementation

The choices below are implementation details and are expected to change as the
project evolves. What the app guarantees is the behaviour described above, not
this particular stack.

| Stage | Current choice |
|---|---|
| Image embedding | DINOv2 (384-d CLS token) |
| Dimensionality reduction | UMAP (10-d, cosine) |
| Clustering | HDBSCAN |
| Text / image embedding | Chinese-CLIP (512-d joint space) |
| File identity | SHA-256 content hash |

Embeddings are stored in SQLite alongside file metadata (`size`, `mtime`) so
that unchanged files are never re-processed.

## Project layout

```
main.py                  entry point
config.py                model names and tunables
core/
  feature_extractor.py   model loading + image/text encoders
  photo_controller.py    indexing, clustering and search orchestration
  db_manager.py          SQLite schema and queries
  cluster.py             HDBSCAN wrapper
  dim_reducer.py         PCA / UMAP helpers
  hasher.py              SHA-256 file hashing
  utils.py               file scanning helpers
gui/
  main_window.py         main window, page routing, search UI
  workers.py             QThread workers
  flow_card.py           category card widget
  viewer.py              image viewer
  qss.py                 stylesheet
```

## Known limitations

- Clustering is a full rebuild: adding photos changes cluster ids.
- The dimensionality reduction is refit on every run, so results are
  deterministic only for a fixed input set (seeded).
- No EXIF/time-based grouping yet.
- Windows-first; other platforms are untested.

## License

Code is released under the MIT License — see [LICENSE](LICENSE).

Model weights are downloaded separately and remain under their own licenses
(DINOv2, Chinese-CLIP). This repository does not redistribute them.
