from .i18n import tr
"""Profile library dialog. Frame settings are snapshots, not live links."""
import json, zipfile
from pathlib import Path
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt

RANGES={'transform_x':(1,1600),'transform_y':(1,1600),'transform_dx':(-32768,32768),'transform_dy':(-32768,32768),'fit_mode':(0,3),'w':(1,4096),'h':(1,4096),'mode':(0,1),'filter':(0,2),'anchor':(0,1),'content_scale':(1,400),'solid':(0,255),'cut':(0,254),'edge':(0,150),'bg_method':(0,5),'bg_color':(0,16777215),'bg_tolerance':(0,100),'bg_protect':(0,10),'bg_holes':(0,100),'bg_smooth':(0,30)}
BOOLS=('resize_check','force','bg')
def validate(records):
    if not isinstance(records,list):
        raise ValueError(tr('pm.0'))
    result=[]
    for r in records:
        name=r['name'].strip()
        s=r['settings']
        scope=r.get('scope','project')
        if not name or len(name)>200 or scope not in ('global','project'):
            raise ValueError(tr('pm.1'))
        clean={}
        for k,(lo,hi) in RANGES.items():
            if k in s:
                if type(s[k]) is not int or not lo<=s[k]<=hi:
                    raise ValueError(k)
                clean[k]=s[k]
        if not all(k in clean for k in ('w','h','mode')):
            raise ValueError(tr('pm.2'))
        for k in BOOLS:
            if k in s:
                if type(s[k]) is not bool:
                    raise ValueError(k)
                clean[k]=s[k]
        result.append(dict(name=name,settings=clean,scope=scope))
    return result

class ProfileManager(QDialog):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner=owner
        self.setWindowTitle(tr('pm.3'))
        self.resize(660,500)
        layout=QVBoxLayout(self)
        self.search=QLineEdit()
        self.search.setPlaceholderText(tr('pm.4'))
        layout.addWidget(self.search)
        self.category=QComboBox()
        self.category.addItems([tr('pm.5'),tr('pm.6'),tr('pm.7'),tr('pm.8'),tr('pm.9'),tr('pm.10'),tr('pm.11')])
        layout.addWidget(self.category)
        self.list=QListWidget()
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        layout.addWidget(self.list)
        for actions in [[(tr('pm.12'),self.create),(tr('pm.13'),self.edit),(tr('pm.14'),self.duplicate),(tr('pm.15'),self.delete)],[(tr('pm.16'),self.favorite),(tr('pm.17'),self.import_file),(tr('pm.18'),self.export_file),(tr('pm.19'),self.apply)]]:
            row=QHBoxLayout()
            layout.addLayout(row)
            for title,fn in actions:
                b=QPushButton(title)
                row.addWidget(b)
                b.clicked.connect(fn)
                key={"create":12,"edit":13,"duplicate":14,"delete":15,"favorite":16,"import_file":17,"export_file":18,"apply":19}[fn.__name__]
                b.setToolTip(tr("help.pm."+str(key)))
        self.search.setToolTip(tr("help.pm.search"))
        self.category.setToolTip(tr("help.pm.category"))
        self.list.setToolTip(tr("help.pm.list"))
        self.search.textChanged.connect(self.refresh)
        self.category.currentIndexChanged.connect(self.refresh)
        self.list.itemDoubleClicked.connect(lambda _:self.apply())
        self.refresh()
    def entries(self):
        return [dict(name=n,settings=dict(w=w,h=h,mode=m),scope='builtin') for n,w,h,m in self.owner.builtin_profiles]+self.owner.library
    def refresh(self,*args):
        self.list.clear()
        q=self.search.text().lower().replace('x','×')
        cat=self.category.currentIndex()
        for i,r in enumerate(self.entries()):
            s=r['settings']
            n=r['name']
            size=f"{s['w']}×{s['h']}"
            fav=n in self.owner.profile_favorites
            if q not in (n+' '+size).lower().replace('x','×'):continue
            if not [True,s['mode']==0,s['mode']==1,r['scope']=='global',r['scope']=='project',fav,n in self.owner.profile_recent][cat]:
                continue
            item=QListWidgetItem(('★ ' if fav else '')+n+' — '+size)
            item.setData(Qt.UserRole,i)
            self.list.addItem(item)
            if i==self.owner.profile.currentIndex():
                self.list.setCurrentItem(item)
    def indices(self):
        return [x.data(Qt.UserRole) for x in self.list.selectedItems()]
    def current(self):
        ids=self.indices()
        return ids[0] if len(ids)==1 else None
    def dialog(self,r=None):
        o=self.owner
        s=dict(r['settings']) if r else {**o.read_frame_settings(),'bg':o.bg.isChecked()}
        s.pop('profile',None)
        d=QDialog(self)
        d.setWindowTitle(tr('pm.20'))
        f=QFormLayout(d)
        name=QLineEdit(r['name'] if r else '')
        f.addRow(tr('pm.21'),name)
        scope=QComboBox()
        scope.addItems([tr('pm.22'),tr('pm.23')])
        scope.setCurrentIndex(int(bool(r and r['scope']=='global')))
        f.addRow(tr('pm.24'),scope)
        from .tooltips import FIELDS
        name.setToolTip(tr("help.pm.name"))
        scope.setToolTip(tr("help.pm.scope"))
        fields={}
        labels={'fit_mode':tr('fit.label'),'w':tr('pm.25'),'h':tr('pm.26'),'mode':tr('pm.27'),'filter':tr('pm.28'),'anchor':tr('pm.29'),'content_scale':tr('pm.30'),'solid':tr('pm.31'),'cut':tr('pm.32'),'edge':tr('pm.33')}
        defaults=o.read_frame_settings()
        from .background import ColorSpin, method_names
        labels.update({k:tr('bg.'+v) for k,v in [('bg_method','method'),('bg_color','color'),('bg_tolerance','tolerance'),('bg_protect','protect'),('bg_holes','holes'),('bg_smooth','smooth')]})
        labels.update({k:tr('transform.'+k) for k in ('transform_x','transform_y','transform_dx','transform_dy')})
        for k,(lo,hi) in RANGES.items():
            if k in ('fit_mode','content_scale'):
                b=QSpinBox(d)
                b.setRange(lo,hi)
                b.setValue(s.get(k,0 if k=='fit_mode' else 100))
                b.hide()
                fields[k]=b
                continue
            if k=='fit_mode':
                b=QComboBox()
                b.addItems([tr('fit.'+v) for v in ('manual','contain','cover','stretch')])
                b.setCurrentIndex(s.get(k,0))
                f.addRow(labels[k],b)
                fields[k]=b
                b.setToolTip(tr('fit.hint'))
                continue
            if k=='bg_method':
                b=QComboBox()
                b.addItems(method_names())
                b.setCurrentIndex(s.get(k,0))
                f.addRow(labels[k],b)
                fields[k]=b
                b.setToolTip(tr('bg.help.method'))
                continue
            b=ColorSpin() if k=='bg_color' else QSpinBox()
            b.setRange(lo,hi)
            b.setValue(s.get(k,defaults.get(k,lo)))
            f.addRow(labels[k],b)
            fields[k]=b
            b.setToolTip(FIELDS.get(k,tr("bg.help."+k.removeprefix("bg_"))))
            f.labelForField(b).setToolTip(b.toolTip())
        for k,label in zip(BOOLS,[tr('pm.34'),tr('pm.35'),tr('pm.36')]):
            b=QCheckBox()
            b.setChecked(s.get(k,k=='resize_check'))
            f.addRow(label,b)
            fields[k]=b
            b.setToolTip(FIELDS.get(k,tr("bg.help."+k.removeprefix("bg_"))))
            f.labelForField(b).setToolTip(b.toolTip())
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.accepted.connect(d.accept)
        buttons.rejected.connect(d.reject)
        f.addRow(buttons)
        if not d.exec():
            return None
        try:
            return validate([dict(name=name.text(),scope=('global' if scope.currentIndex() else 'project'),settings={k:b.isChecked() if isinstance(b,QCheckBox) else b.currentIndex() if isinstance(b,QComboBox) else b.value() for k,b in fields.items()})])[0]
        except Exception as e:
            QMessageBox.warning(self,tr('pm.37'),str(e))
            return None
    def put(self,r,old=None):
        if not r:
            return
        if any(x['name'].casefold()==r['name'].casefold() for i,x in enumerate(self.entries()) if i!=old):
            QMessageBox.warning(self,tr('pm.37'),tr('pm.38'))
            return
        lib=self.owner.library
        offset=len(self.owner.builtin_profiles)
        if old is None:
            lib.append(r)
        else:
            lib[old-offset]=r
        self.owner.update_library()
        self.refresh()
    def create(self):
        self.put(self.dialog())
    def edit(self):
        i=self.current()
        if i is not None and i>=len(self.owner.builtin_profiles):
            self.put(self.dialog(self.entries()[i]),i)
    def duplicate(self):
        i=self.current()
        if i is not None:
            r=dict(self.entries()[i])
            r['name']+=tr('pm.39')
            r['scope']='project'
            self.put(self.dialog(r))
    def delete(self):
        ids=[i for i in self.indices() if i>=len(self.owner.builtin_profiles)]
        if not ids or QMessageBox.question(self,tr('pm.40'),tr('pm.41'))!=QMessageBox.Yes:
            return
        for i in sorted(ids,reverse=True):
            self.owner.library.pop(i-len(self.owner.builtin_profiles))
        self.owner.update_library()
        self.refresh()
    def favorite(self):
        for i in self.indices():
            n=self.entries()[i]['name']
            f=self.owner.profile_favorites
            if n in f:
                f.remove(n)
            else:
                f.append(n)
        self.owner.profile_store.setValue('profile_favorites',self.owner.profile_favorites)
        self.refresh()
    def apply(self):
        i=self.current()
        if i is not None:
            self.owner.apply_library_profile(i)
            self.accept()
    def export_file(self):
        records=[self.entries()[i] for i in self.indices()]
        records=[{**r,'scope':'project' if r['scope']=='builtin' else r['scope']} for r in records]
        if not records:
            return
        p,_=QFileDialog.getSaveFileName(self,tr('pm.42'),'','AlphaForge profiles (*.afprofile)')
        if p:
            try:
                Path(p if p.endswith('.afprofile') else p+'.afprofile').write_text(json.dumps({'version':1,'profiles':records},ensure_ascii=False,indent=2),encoding='utf-8')
            except Exception as e:
                QMessageBox.warning(self,tr('pm.18'),str(e))
    def import_file(self):
        p,_=QFileDialog.getOpenFileName(self,tr('pm.43'),'','AlphaForge (*.afprofile *.alphaforge)')
        if not p:
            return
        try:
            if p.endswith('.alphaforge'):
                with zipfile.ZipFile(p) as z:
                    records=json.loads(z.read('project.json'))['data'].get('profile_library',[])
            else:
                records=json.loads(Path(p).read_text(encoding='utf-8'))['profiles']
            records=validate(records)
            for r in records:
                r['scope']='project'
                matches=[i for i,x in enumerate(self.entries()) if x['name'].casefold()==r['name'].casefold()]
                if matches:
                    i=matches[0]
                    answer=QMessageBox.question(self,tr('pm.44'),tr('pm.conflict',name=r['name']),QMessageBox.Yes|QMessageBox.No|QMessageBox.Cancel)
                    if answer==QMessageBox.Cancel:
                        continue
                    if answer==QMessageBox.Yes and i>=len(self.owner.builtin_profiles):
                        self.put(r,i)
                        continue
                    n,ok=QInputDialog.getText(self,tr('pm.17'),tr('pm.45'),text=r['name']+tr('pm.46'))
                    if not ok:
                        continue
                    r['name']=n.strip()
                self.put(r)
        except Exception as e:
            QMessageBox.warning(self,tr('pm.17'),str(e))
