from .i18n import tr
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from PySide6.QtCore import Qt, QTimer, QSettings, QRectF, QPointF
from PySide6.QtGui import QTransform, QBrush, QColor, QPixmap, QImage
from PySide6.QtWidgets import *
from .preview import Preview

class ProfilesMixin:
    def set_profile(self,i):
        data=self.profile.itemData(i) if i>=0 else None
        if data is not None and not (self.restoring and hasattr(self,"frame_defaults")):
            w,h,mode=data
            self.w.setValue(w)
            self.h.setValue(h)
            self.mode.setCurrentIndex(mode)
            if not self.restoring and getattr(self,'active_key',None) and self.active_key[0]=='frame':
                self.resize_check.setChecked(True)
                self.store_frame_settings()
                self.profile_preview_timer.start(0)

    def reload_profiles(self,index):
        self.profile.blockSignals(True)
        self.profile.clear()
        for name,w,h,mode in self.builtin_profiles+self.custom_profiles:
            self.profile.addItem(f'{name} ({w}×{h})' if (name,w,h,mode) in self.custom_profiles else name,(w,h,mode))
        self.profile.setCurrentIndex(index)
        self.profile.blockSignals(False)
        self.set_profile(index)

    def persist_profiles(self):
        import json
        self.profile_store.setValue('custom_profiles',json.dumps(self.custom_profiles,ensure_ascii=False))
        self.profile_store.sync()
        if self.profile_store.status()!=QSettings.Status.NoError:
            QMessageBox.warning(self,tr('profiles.persist_profiles'),tr('profiles.persist_profiles_2'))

    def save_profile(self):
        w,h,mode=self.w.value(),self.h.value(),self.mode.currentIndex()
        name,ok=QInputDialog.getText(self,tr('profiles.save_profile'),tr('profiles.save_profile_2'),text=f'{self.mode.currentText()} {w}×{h}')
        name=name.strip()
        if not ok or not name:
            return
        self.custom_profiles.append((name,w,h,mode))
        self.persist_profiles()
        self.reload_profiles(len(self.builtin_profiles)+len(self.custom_profiles)-1)

    def delete_profile(self):
        i=self.profile.currentIndex()-len(self.builtin_profiles)
        if not 0<=i<len(self.custom_profiles):
            QMessageBox.information(self,tr('profiles.persist_profiles'),tr('profiles.delete_profile'))
            return
        if QMessageBox.question(self,tr('profiles.delete_profile_2'),tr('profiles.delete_profile_3', v1=self.custom_profiles[i][0]))!=QMessageBox.StandardButton.Yes:
            return
        self.custom_profiles.pop(i)
        self.persist_profiles()
        self.reload_profiles(next(i for i, p in enumerate(self.builtin_profiles) if p[1:] == (256,384,1)))


    def init_library(self):
        import json
        from .profile_manager import validate
        legacy=[dict(name=n,settings=dict(w=w,h=h,mode=m),scope='global') for n,w,h,m in self.custom_profiles]
        try:
            self.library=validate(json.loads(self.profile_store.value('profile_library',json.dumps(legacy),type=str)))
        except Exception:
            self.library=legacy
        self.profile_favorites=self.profile_store.value('profile_favorites',[],type=list)
        self.profile_recent=self.profile_store.value('profile_recent',[],type=list)
        self.custom_profiles=[(r['name'],r['settings']['w'],r['settings']['h'],r['settings']['mode']) for r in self.library]

    def open_profile_manager(self):
        from .profile_manager import ProfileManager
        ProfileManager(self).exec()

    def sync_profile_label(self,*args):
        self.profile_button.setText(self.profile.currentText() or tr('pm.47'))

    def update_library(self,persist=True):
        import json
        old=list(self.custom_profiles)
        offset=len(self.builtin_profiles)
        self.custom_profiles=[(r['name'],r['settings']['w'],r['settings']['h'],r['settings']['mode']) for r in self.library]
        names=[r[0] for r in self.custom_profiles]
        def remap(i):
            if i<offset:
                return i
            n=old[i-offset][0] if i-offset<len(old) else None
            return offset+names.index(n) if n in names else -1
        index=remap(self.profile.currentIndex())
        for d in [*self.frame_settings.values(),getattr(self,'frame_defaults',{})]:
            if 'profile' in d:
                d['profile']=remap(d['profile'])
        self.profile.blockSignals(True)
        self.profile.clear()
        for n,w,h,m in self.builtin_profiles+self.custom_profiles:
            self.profile.addItem(n,(w,h,m))
        self.profile.setCurrentIndex(index)
        self.profile.blockSignals(False)
        self.sync_profile_label()
        if persist:
            self.profile_store.setValue('profile_library',json.dumps([r for r in self.library if r['scope']=='global'],ensure_ascii=False))
            self.profile_store.sync()
            self.history_reset()
            self.save_session()

    def restore_library(self,d):
        from .profile_manager import validate
        if 'profile_library' not in d:
            return
        records=validate(d['profile_library'])
        global_records=[r for r in self.library if r['scope']=='global']
        names={r['name'].casefold() for r in records}
        self.library=records+[r for r in global_records if r['name'].casefold() not in names]
        self.update_library(False)

    def apply_library_profile(self,i):
        if i<0:
            return
        self.history_capture()
        self.profile.setCurrentIndex(i)
        if i<len(self.builtin_profiles):
            self.set_profile(i)
        else:
            r=self.library[i-len(self.builtin_profiles)]
            s={'transform_x':100,'transform_y':100,'transform_dx':0,'transform_dy':0,**r['settings']}
            old=self.restoring
            self.restoring=True
            try:
                for n,v in s.items():
                    if n=='bg':
                        continue
                    w=getattr(self,n)
                    if isinstance(w,QCheckBox):
                        w.setChecked(v)
                    elif isinstance(w,QComboBox):
                        w.setCurrentIndex(v)
                    else:
                        w.setValue(v)
                if 'bg' in s and self.active_key and self.active_key[0]=='frame':
                    self.bg_by_path[self.active_key[1]]=s['bg']
            finally:
                self.restoring=old
            self.store_frame_settings()
            self.sync_bg()
        n=self.profile.currentText()
        self.profile_recent=[n]+[x for x in self.profile_recent if x!=n][:19]
        self.profile_store.setValue('profile_recent',self.profile_recent)
        self.sync_profile_label()
        self.history_capture()
        self.save_session()
        self.refresh_preview()
