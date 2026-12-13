"""Portable project archive and project lifecycle."""
import json, os, tempfile, zipfile, shutil, uuid
from pathlib import Path
from PySide6.QtWidgets import QFileDialog, QMessageBox
from .storage import DATA
from .i18n import tr

def remap(d, mapping):
    if isinstance(d, dict):
        return {mapping.get(k,k):remap(v,mapping) for k,v in d.items()}
    if isinstance(d,list):
        return [remap(v,mapping) for v in d]
    if isinstance(d,tuple):
        return [remap(v,mapping) for v in d]
    return mapping.get(d,d) if isinstance(d,str) else d

def write_project(path, data):
    paths=list(dict.fromkeys(data['sources']+data['paths']))
    mapping={p:f'assets/{i}/{Path(p).name}' for i,p in enumerate(paths)}
    fd,tmp=tempfile.mkstemp(dir=Path(path).parent)
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for p,n in mapping.items():
                z.write(p,n)
            z.writestr('project.json',json.dumps({'version':1,'data':remap(data,mapping)},ensure_ascii=False))
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def read_project(path):
    folder=DATA/'projects'/uuid.uuid4().hex
    folder.mkdir(parents=True)
    try:
        with zipfile.ZipFile(path) as z:
            obj=json.loads(z.read('project.json'))
            if obj['version']!=1:
                raise ValueError(tr('project.version'))
            d=obj['data']
            mapping={}
            for i,n in enumerate(dict.fromkeys(d['sources']+d['paths'])):
                parts=n.split('/')
                if len(parts)!=3 or parts[0]!='assets' or not parts[1].isdigit() or parts[2] in ('','.','..') or any(c in parts[2] for c in '\\:'):
                    raise ValueError(tr('project.invalid'))
                target=folder/str(i)/parts[2]
                target.parent.mkdir()
                with z.open(n) as src,target.open('wb') as dst:
                    shutil.copyfileobj(src,dst)
                mapping[n]=str(target)
            return remap(d,mapping)
    except Exception:
        shutil.rmtree(folder,ignore_errors=True)
        raise

class ProjectMixin:
    project_path=None
    project_baseline=None
    def fingerprint(self):
        d=self.session_data()
        d.pop('geometry',None)
        d.pop('views',None)
        d.pop('active',None)
        d.pop('last_export',None)
        d['settings'].pop('bg',None)
        for n in self.frame_controls:
            d['settings'].pop(n,None)
        return json.dumps(d,sort_keys=True,ensure_ascii=False)
    def dirty(self):
        return self.project_baseline is not None and self.fingerprint()!=self.project_baseline
    def update_project_title(self):
        name=Path(self.project_path).name if self.project_path else tr('project.untitled')
        self.setWindowTitle('AlphaForge v0.39.0 — '+name+(' *' if self.dirty() else ''))
    def mark_project_clean(self):
        self.project_baseline=self.fingerprint()
        self.update_project_title()
    def recent_projects(self):
        return self.profile_store.value('recent_projects',[],type=list)
    def add_recent(self,path):
        self.profile_store.setValue('recent_projects',[path]+[p for p in self.recent_projects() if p!=path][:9])
        self.app_menu.refresh_recent()
    def save_project(self, as_new=False):
        path=self.project_path
        if as_new or not path:
            path,_=QFileDialog.getSaveFileName(self,tr('project.save_as'),path or '',tr('project.save_filter'))
            if not path:
                return False
            if not path.lower().endswith('.alphaforge'):
                path+='.alphaforge'
        try:
            write_project(path,self.session_data())
            self.project_path=path
            self.mark_project_clean()
            self.add_recent(path)
            self.save_session()
            return True
        except Exception as e:
            self.fail(str(e))
            return False
    def confirm_project(self):
        if not self.dirty() and (self.project_path or not (self.paths or self.sources)):
            return True
        b=QMessageBox.StandardButton
        result=QMessageBox.question(self,tr('project.unsaved'),tr('project.prompt'),b.Save|b.Discard|b.Cancel,b.Save)
        return self.save_project() if result==b.Save else result==b.Discard
    def open_project(self,path=None):
        if not path:
            path,_=QFileDialog.getOpenFileName(self,tr('project.open'),'',tr('project.filter'))
        if not path or not str(path).lower().endswith('.alphaforge') or not self.confirm_project():
            return
        try:
            d=read_project(path)
        except Exception as e:
            self.fail(str(e))
            return
        self.clear_session()
        self.project_path=path
        self.load_session(d)
        self.mark_project_clean()
        self.add_recent(path)
        self.save_session()
