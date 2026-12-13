# Changelog

## 0.39.0 — First Public Windows Release preparation

- Synchronize application, installer and portable package versions.
- Add bilingual release notes and final Windows validation checklist.
- Preserve 0.38.2 image processing and AI runtime behavior.
- Windows binaries and third-party compliance remain subject to maintainer validation.

## 0.38.2 — AI Runtime Optimization

- Low memory default for new users; explicit ONNX allocation and thread settings.
- Child RSS and peak diagnostics, between-frame memory-based recycling.
- Localized initialization, result preparation and release stages.

## 0.38.1

- Isolate AI inference in a recyclable process; bounded RAM result cache.
- Add AI memory modes and manual release.


## 0.37.0 — 2026-12-13
- Public repository preparation, MIT license for original code, bilingual documentation, CI and release checklist.
- Correct stale version labels. No intended image-processing changes.

## 0.36.3
- Stable geometry based on original image.

## 0.36.2
- AI progress dialog, cooperative cancellation, English default.

## 0.36.1
- AI cache diagnostics, bypass and source alpha preservation.

## 0.36
- Compact preview and workspace layout.

## Earlier releases (retained notes)

0.30.1: Color removal: silhouette protection (external only), enclosed hole restoration, mask smoothing (0–30, tenths of a pixel). All default to zero.

0.30.2: Offline background removal reference in Help menu (Russian and English).

0.30.3: Content fitting, model preparation indicator and startup splash.

0.30.4: Expanded viewport navigation, three-second minimum splash and dark startup palette.

0.30.5: Automatic fitting uses visible alpha bounds for tiles and sprites; manual scale controls disabled in automatic modes.

0.31: Free transform dialog, independent X/Y scale and offsets; legacy fitting retained internally. GUI not tested in this environment.

0.32.1: Local transform Undo/Redo (one completed drag per action), offline RU/EN user manual in Help. Unit tests: python -m unittest discover -s tests. Windows GUI not tested.

0.32.2: Persistent history memory and action limits, immediate trimming, updated RU/EN manuals.

0.32.3: Fix cumulative displacement when dragging transform content.

0.33: Reusable integer-pixel crop rectangle, size lock, exact dimensions, arrow nudging and bottom-center guide. Crop options are session-local. For aligned animation frames use neutral transform and disable canvas resizing. Windows GUI not tested.

0.34: Shared editor-only reference overlay for crop and transform, adjustable opacity and normalized pivot guides. Reference is a session-local snapshot, not project data. No automatic alignment. Windows GUI not tested.

0.34.1: Editor history integration and bilingual tooltips. Crop/reference history is transient. Windows GUI validation pending.

0.35: Working frame ordering, custom names, collision-safe batch PNG export, bilingual help.

## 0.38.0
- Added Windows packaging configuration, installer and manual CI build.
- No editor algorithm changes.
