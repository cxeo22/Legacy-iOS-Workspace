"""Headless Linux GUI construction check; never starts installation commands."""
import sys,tempfile,tkinter
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import installer
window=tkinter.Tk();window.after(700,window.destroy)
with tempfile.TemporaryDirectory() as folder,patch('tkinter.Tk',return_value=window):installer.gui(installer.SOURCE,Path(folder)/'managed',None,False)
print('Graphical installer opened and closed without running installation commands.')
