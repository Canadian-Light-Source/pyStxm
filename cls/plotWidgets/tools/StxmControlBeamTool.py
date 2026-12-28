"""
Created on Sept 18, 2017

@author: bergr
"""
import os

from PyQt5 import QtCore, QtWidgets, Qt, QtGui
from plotpy.tools import *
from qtpy import QtCore as QC
#CursorShape = type(QC.Qt.CursorShape.ArrowCursor)


from cls.plotWidgets.tools.utils import get_parent_who_has_attr, get_widget_with_objectname
from cls.plotWidgets.config import _

_dir = os.path.dirname(os.path.abspath(__file__))


class StxmControlBeamTool(SelectPointTool):
    changed = QtCore.pyqtSignal(object)

    TITLE = _("Drag beam to new location")
    # ICON = "point_selection.png"
    MARKER_STYLE_SECT = "plot"
    MARKER_STYLE_KEY = "marker/curve"
    CURSOR = QC.Qt.CursorShape.PointingHandCursor
    CHECKABLE = True

    def __init__(
        self,
        manager,
        icon=os.path.join(_dir, "directBeam.png"),
        toolbar_id=DefaultToolbarID,
    ):
        super(StxmControlBeamTool, self).__init__(
            manager,
            tip=_("Drag beam to new location"),
            icon=icon,
            mode="reuse",
            toolbar_id=toolbar_id,
            switch_to_default_tool=True,
        )

        # assert icon in ("reuse", "create")
        self.action.setCheckable(True)
        self.action.setChecked(False)
        self._my_checked_state = False
        self.action.toggled.connect(self.on_action_toggled)
        # self.SIG_TOOL_JOB_FINISHED.connect(self.on_job_finished)
        # self.SIG_VALIDATE_TOOL.connect(self.on_validate_tool)

    def set_enabled(self, en):
        self.action.setEnabled(en)

    def activate(self):
        """Activate tool"""
        # if(self.action.isChecked()):
        if self._my_checked_state:
            self.deactivate()
            return

        for baseplot, start_state in list(self.start_state.items()):
            baseplot.filter.set_state(start_state, None)

        self.action.setChecked(True)
        self.manager.set_active_tool(self)
        if self.marker is not None:
            self.marker.setVisible(True)
        self._my_checked_state = True

    def deactivate(self):
        """Deactivate tool"""
        if self.action.isChecked():
            self.action.setChecked(False)
        else:
            self.on_action_toggled(False)
        if self.manager.get_active_tool() is self:
            self.manager.activate_default_tool()

    def on_action_toggled(self, checked):
        if checked:
            return
        if self.marker is not None:
            self.marker.setVisible(False)
            plot = self.marker.plot()
            if plot is not None:
                plot.replot()
        self._my_checked_state = False

    def move(self, filter, event):
        if self.marker is None:
            return  # something is wrong ...
        self.marker.move_local_point_to(0, event.pos())
        filter.plot.replot()
        self.last_pos = self.marker.xValue(), self.marker.yValue()
        self.changed.emit(self.last_pos)
