from .i18n import tr
from .frame_names import export_stem, save_unique_png
from pathlib import Path
import logging
import time
from .ai_diagnostics import record_event
from PySide6.QtCore import QThread, Signal
from .processing import processor

class Worker(QThread):
    result=Signal(object)
    error=Signal(str)
    progress=Signal(str)
    model_stage=Signal(str,str)
    diagnostic=Signal(str)
    frame_progress = Signal(int, int)
    cancelled = Signal()
    def __init__(self,paths,s,strokes,index,folder=None,bg_by_path=None,single=None):
        super().__init__()
        self.bg_by_path=bg_by_path or {}
        self.single=single
        self.bypass_cache = False
        self.frame_names = {}
        self.paths=paths
        self.s=s
        self.strokes=strokes
        self.index=index
        self.folder=folder
    def run(self):
        with processor.ai.batch():
            self.run_batch()

    def run_batch(self):
        try:
            s=self.s
            configs=[self.per_frame[p] for p in self.paths]
            ids=list(range(len(self.paths))) if self.folder else [self.index]
            prepared={}
            errors=[]
            for completed, i in enumerate(ids):
                if self.isInterruptionRequested():
                    self.cancelled.emit()
                    return
                self.frame_progress.emit(completed, len(ids))
                self.model_stage.emit('starting', '')
                self.progress.emit(tr('worker.run', v1=i + 1, v2=len(self.paths)))
                try:
                    path = self.paths[i]
                    started = time.monotonic()
                    events = []

                    def notify(stage, model):
                        events.append(tr("ai." + stage, model=model))
                        record_event(path, stage, model)
                        self.model_stage.emit(stage, model)

                    prepared[i] = processor.prepare(
                        path, configs[i], self.strokes.get(path, []), notify,
                        bypass_cache=self.bypass_cache,
                    )
                    elapsed = time.monotonic() - started
                    record_event(path, "complete", f"{elapsed:.3f}s")
                    self.diagnostic.emit(f"{Path(path).name}: {' / '.join(events)} ({elapsed:.2f} s)")
                except Exception as e:
                    record_event(self.paths[i], "error", str(e))
                    errors.append(f'{self.paths[i]}: {e}')
                self.frame_progress.emit(completed + 1, len(ids))
            if self.isInterruptionRequested():
                self.cancelled.emit()
                return
            if errors:
                raise RuntimeError('\n'.join(errors))
            self.model_stage.emit("finalizing", "")
            def fit(i,im):
                return processor.fit(im, configs[i], original=prepared[i][0])
            if self.single:
                fit(self.index,prepared[self.index][1]).save(self.single,format='PNG')
                self.result.emit(('export',1))
                return
            if self.folder in ('__atlas__','__animation__'):
                self.result.emit(('animation' if self.folder=='__animation__' else 'atlas',[(self.paths[i],fit(i,im)) for i,(_,im) in prepared.items()]))
                return
            if self.folder:
                for i,(_,im) in prepared.items():
                    if self.isInterruptionRequested():
                        self.cancelled.emit()
                        return
                    if getattr(self,"selected",None) is not None and i not in self.selected:
                        continue
                    stem = export_stem(self.paths[i], self.frame_names)
                    save_unique_png(fit(i, im), self.folder, stem)
                self.result.emit(('export',len(self.selected) if getattr(self,'selected',None) is not None else len(prepared)))
            else:
                orig,im=prepared[self.index]
                self.result.emit(('preview',orig,im,fit(self.index,im)))
        except Exception as e:
            self.error.emit(str(e))

