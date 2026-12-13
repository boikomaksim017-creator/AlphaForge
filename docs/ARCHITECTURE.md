# Architecture / Архитектура

## Entry and UI
`main.py` initializes Qt, palette, splash and `Window`. `window.py` composes editor mixins. `menu.py`, `workspace.py`, `inspector.py`, `preview.py` manage UI; `i18n.py` loads JSON catalogs, with English default and Russian fallback. Assets and offline manuals are package-relative.

## Processing pipeline
`jobs.py` snapshots per-frame settings and starts `worker.py` (QThread). `processing.py` opens RGBA, applies background removal, alpha adjustments and brush strokes. AI uses rembg sessions and content-keyed RAM/disk caches; existing alpha is multiplied by inferred coverage. Prepared-image caching is separate. `geometry()` and `fit()` use original-image bounds when supplied, keeping crop coordinates stable after masking. Worker outputs feed preview, PNG export, animation and atlas generation. `processing_progress.py` displays progress; cancellation is cooperative between frames, not interruption of inference.

## Editor state
`frames.py`, `frame_list.py`, `transform.py`, `crop_controls.py`, `alignment.py`, `brush.py` handle editing. `history.py`, `history_core.py`, `transform_history.py` maintain reversible state. `profiles.py` and `profile_manager.py` manage profiles. `animation.py`, `atlas.py`, `manual_atlas.py` implement output workflows.

## Persistence
`storage.py` stores session JSON and AI cache under the local application data directory. `session.py` restores editor state. `project.py` writes ZIP-based `.alphaforge` files with `project.json` (format version 1) and embedded source/frame assets; paths are remapped on import. Do not change format version for a documentation-only release. Qt settings store language and other preferences. Diagnostic logs can include local paths.

## Known limits / Ограничения
GUI and real model tests require a suitable environment. Existing code is not uniformly PEP 8 compliant; incremental refactoring should be separate from functional changes. Archive import needs resource-limit review. The dependency list is not locked yet. See release checklist and coding standards.
