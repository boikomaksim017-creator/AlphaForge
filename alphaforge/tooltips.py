"""Localized contextual help for processing controls."""
from .i18n import tr
BUTTONS = {
**{k:tr("help."+k) for k in ("frame.copy_settings","frame.paste_settings","frame.scale_all")},
'button.load_source':tr('help.button.load_source'),
'button.add_frames':tr('help.button.add_frames'),
'button.remove_selected':tr('help.button.remove_selected'),
'button.result_to_source':tr('help.button.result_to_source'),
'button.confirm_crop':tr('help.button.confirm_crop'),
'button.reset_zoom':tr('help.button.reset_zoom'),
'button.save_profile':tr('help.button.save_profile'),
'button.delete_profile':tr('help.button.delete_profile'),
'button.apply_bg_all':tr('help.button.apply_bg_all'),
'button.reset_mask':tr('help.button.reset_mask'),
'button.refresh_preview':tr('help.button.refresh_preview'),
'button.export_one':tr('help.button.export_one'),
'button.export_all':tr('help.button.export_all'),
'button.animation':tr('help.button.animation'),
'button.atlas':tr('help.button.atlas'),
'button.new_session':tr('help.button.new_session'),
'button.row':tr('help.button.row'),
'button.column':tr('help.button.column'),
'button.auto_cell':tr('help.button.auto_cell'),
'button.refresh_atlas':tr('help.button.refresh_atlas'),
'button.save_png':tr('help.button.save_png'),
'button.choose_color':tr('help.button.choose_color'),
'button.previous':tr('help.button.previous'),
'button.next':tr('help.button.next'),
'button.fit':tr('help.button.fit'),
'button.actual_size':tr('help.button.actual_size'),
}
FIELDS = {
'source_files':tr('help.field.source_files'),
'files':tr('help.field.files'),
'crop_toggle':tr('help.field.crop_toggle'),
'profile':tr('help.field.profile'),
'w':tr('help.field.w'),
'h':tr('help.field.h'),
'resize_check':tr('help.field.resize_check'),
'filter':tr('help.field.filter'),
'mode':tr('help.field.mode'),
'bg':tr('help.field.bg'),
'force':tr('help.field.force'),
'solid':tr('help.field.solid'),
'cut':tr('help.field.cut'),
'edge':tr('help.field.edge'),
'anchor':tr('help.field.anchor'),
'content_scale':tr('frame.scale_hint'),
'grid':tr('help.field.grid'),
'brush':tr('help.field.brush'),
'radius':tr('help.field.radius'),
'brush_speed':tr('help.field.brush_speed'),
'brush_hardness':tr('help.field.brush_hardness'),
'white_threshold':tr('help.field.white_threshold'),
'white_saturation':tr('help.field.white_saturation'),
'average_radius':tr('help.field.average_radius'),
'auto_restore':tr('help.field.auto_restore'),
}
OPTIONS = {
'filter':[tr('help.option.filter.0'),tr('help.option.filter.1'),tr('help.option.filter.2')],
'mode':[tr('help.option.mode.0'),tr('help.option.mode.1')],
'anchor':[tr('help.option.anchor.0'),tr('help.option.anchor.1')],
'brush':[tr('help.option.brush.0'),tr('help.option.brush.1'),tr('help.option.brush.2'),tr('help.option.brush.3'),tr('help.option.brush.4'),tr('help.option.brush.5'),tr('help.option.brush.6'),tr('help.option.brush.7')],
}
VIEW_HELP=tr('help.view')

def apply_window_help(window, form):
    from PySide6.QtCore import Qt
    for name, tip in FIELDS.items():
        widget=getattr(window,name)
        widget.setToolTip(tip)
        if name == "auto_restore":
            continue
        label=form.labelForField(widget)
        if label is not None:
            label.setToolTip(tip)
    for name, tips in OPTIONS.items():
        combo=getattr(window,name)
        for i,tip in enumerate(tips):
            combo.setItemData(i,tip,Qt.ToolTipRole)
    for name,key in [('profile_button','help.field.profile'),('canvas_guides','help.guides.canvas'),('anchor_guides','help.guides.anchor')]:
        getattr(window,name).setToolTip(tr(key))
    for view in window.views:
        view.setToolTip(VIEW_HELP)
        view.viewport().setToolTip(VIEW_HELP)
