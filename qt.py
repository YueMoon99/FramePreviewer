"""Use the original PyQt6 binding, or an existing PySide6 installation."""
try:
    from PyQt6 import QtCore as C, QtGui as G, QtWidgets as W, QtSvg as Svg
    from PyQt6.QtCore import pyqtSignal as Signal, pyqtSlot as Slot
except ImportError:
    from PySide6 import QtCore as C, QtGui as G, QtWidgets as W, QtSvg as Svg
    from PySide6.QtCore import Signal, Slot

Qt = C.Qt
__all__ = ['C', 'G', 'W', 'Svg', 'Qt', 'Signal', 'Slot']
