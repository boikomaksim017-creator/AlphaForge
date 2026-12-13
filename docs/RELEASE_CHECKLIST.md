# Release checklist / План выпуска

## 0.37 source preparation
- [x] MIT text and maintainer attribution added to original code documentation.
- [x] Bilingual README, contribution guide, architecture, security notes and CI configuration.
- [ ] Maintainer confirms artwork and third-party rights; complete exact-version license inventory.
- [ ] Review remaining lint findings and archive resource limits.
- [ ] Publish repository and verify CI on GitHub.

## 0.38 distribution
- [ ] Resolve and lock dependencies on Windows x64 / Python 3.11.
- [ ] Build PyInstaller onedir package with Qt plugins, locales, assets, help and rembg/ONNX dependencies.
- [ ] Collect runtime notices; verify Qt distribution obligations and model download terms.
- [ ] Create portable ZIP and installer; record hashes.

## 0.39.0 release validation
- [ ] Test clean Windows without Python, model download and offline inference for all four models.
- [ ] Verify language, progress, cancellation, project round-trip, undo/redo, geometry, PNG and atlas export.
- [ ] Verify installation/uninstallation and upgrade behavior; document signing status.
- [ ] Publish only after maintainer approval.

- [ ] Process 20–30 distinct uncached frames; inspect peak and retained RAM, all three modes, model switching and worker exit.
- [ ] Verify the packaged EXE behaves like the source version.
- [ ] Upload only validated installer and portable ZIP to tag `v0.39.0`.
