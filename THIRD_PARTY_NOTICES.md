# Third-party notices — preliminary inventory

MIT applies to original AlphaForge code, not automatically to dependencies, model weights or third-party assets. This inventory is not a completed license audit; verify exact installed versions and retain their license texts before binary distribution.

| Direct dependency | Expected upstream licensing (verify version) | Upstream |
|---|---|---|
| PySide6 / Qt | LGPL-3.0 / GPL / commercial options; module-specific terms | https://doc.qt.io/qtforpython-6/licenses.html |
| Pillow | HPND-style | https://github.com/python-pillow/Pillow |
| NumPy | BSD-3-Clause | https://github.com/numpy/numpy |
| SciPy | BSD-3-Clause | https://github.com/scipy/scipy |
| psutil | BSD-3-Clause (verify version) | https://github.com/giampaolo/psutil |
| rembg | MIT | https://github.com/danielgatis/rembg |
| ONNX Runtime (transitive CPU runtime) | MIT | https://github.com/microsoft/onnxruntime |

Model identifiers used by the source: `u2net`, `isnet-general-use`, `birefnet-general`, `birefnet-general-lite`. Review the exact downloaded ONNX artifacts, upstream model cards, redistribution and usage terms separately. No weights are shipped here. Relevant upstream projects: https://github.com/xuebinqin/U-2-Net ; https://github.com/xuebinqin/DIS ; https://github.com/ZhengPeng7/BiRefNet .

Before shipping: resolve and lock dependencies, collect transitive notices and native-library licenses, verify Qt LGPL obligations (including replacement/relinking rights as applicable), Python runtime notices, model terms and logo/icon provenance. The existing artwork is retained; its rights must be confirmed by the maintainer. Development tools pytest and Ruff are not intended for the runtime bundle.
