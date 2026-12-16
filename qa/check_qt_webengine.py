"""Offline Qt WebEngine smoke check. Never connects to a device or disables sandboxing."""
import os,sys,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(ROOT/'app'))
from phone_web import register_scheme,make_view,AVAILABLE
register_scheme()
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication,QWidget,QVBoxLayout
app=QApplication([]);host=QWidget();host.resize(420,420);layout=QVBoxLayout(host);failures=[]
view=make_view(host,lambda:failures.append('fallback'));layout.addWidget(view);host.show()
report={};started=time.monotonic()
def check():
 if time.monotonic()-started>12:
  report.update(timeout=True,failures=failures,console=getattr(view.page(),'messages',[]));finish();return
 view.page().runJavaScript('JSON.stringify({renderer:document.body.dataset.renderer,logo:document.body.dataset.logo,rotation:document.body.dataset.rotation,paused:document.body.dataset.paused})',got)
def got(value):
 try:data=json.loads(value or '{}')
 except Exception:data={}
 if data.get('renderer')=='three-webgl' and data.get('logo')=='loaded':
  report.update(data);report.update(failures=failures,console=getattr(view.page(),'messages',[]));host.grab().save(str(ROOT/'preview-qt-3d.png'));finish()
def finish():
 timer.stop();(ROOT/'qt-3d-check.json').write_text(json.dumps(report,indent=2));app.quit()
timer=QTimer();timer.setInterval(250);timer.timeout.connect(check);timer.start();app.exec()
print(json.dumps(report));raise SystemExit(0 if report.get('renderer')=='three-webgl' else 1)
