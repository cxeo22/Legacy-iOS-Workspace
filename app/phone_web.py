"""Offline, restricted Qt WebEngine host for the credited Three.js phone scene."""
from pathlib import Path
from PySide6.QtCore import QUrl,QFile,QIODevice
from PySide6.QtGui import QColor
ROOT=Path(__file__).resolve().parent.parent/'assets'/'phone3d'
AVAILABLE=False
try:
 from PySide6.QtWebEngineCore import (QWebEngineUrlScheme,QWebEngineUrlSchemeHandler,QWebEngineUrlRequestJob,QWebEngineProfile,QWebEngineUrlRequestInterceptor,QWebEnginePage,QWebEngineSettings)
 from PySide6.QtWebEngineWidgets import QWebEngineView
 AVAILABLE=True
except ImportError:pass

def register_scheme():
 if not AVAILABLE:return
 if QWebEngineUrlScheme.schemeByName(b'phone3d').name():return
 scheme=QWebEngineUrlScheme(b'phone3d');scheme.setSyntax(QWebEngineUrlScheme.Syntax.Host)
 scheme.setFlags(QWebEngineUrlScheme.Flag.SecureScheme|QWebEngineUrlScheme.Flag.LocalScheme|QWebEngineUrlScheme.Flag.LocalAccessAllowed|QWebEngineUrlScheme.Flag.CorsEnabled)
 QWebEngineUrlScheme.registerScheme(scheme)

if AVAILABLE:
 class Handler(QWebEngineUrlSchemeHandler):
  def requestStarted(self,job):
   url=job.requestUrl();relative=url.path().lstrip('/') or 'index.html';path=(ROOT/relative).resolve()
   if url.host()!='local' or not path.is_relative_to(ROOT.resolve()) or not path.is_file() or job.requestMethod()!=b'GET':job.fail(QWebEngineUrlRequestJob.Error.RequestDenied);return
   types={'.html':b'text/html','.js':b'text/javascript','.css':b'text/css','.svg':b'image/svg+xml'}
   if path.suffix not in types:job.fail(QWebEngineUrlRequestJob.Error.RequestDenied);return
   file=QFile(str(path),job)
   if not file.open(QIODevice.OpenModeFlag.ReadOnly):job.fail(QWebEngineUrlRequestJob.Error.UrlNotFound);return
   job.reply(types[path.suffix],file)
 class OfflineOnly(QWebEngineUrlRequestInterceptor):
  def interceptRequest(self,info):
   url=info.requestUrl();allowed=(url.scheme()=='phone3d' and url.host()=='local') or url.scheme() in ('data','blob','about')
   if not allowed:info.block(True)
 class Page(QWebEnginePage):
  def javaScriptConsoleMessage(self,level,message,line,source):
   if not hasattr(self,'messages'):self.messages=[]
   self.messages.append(str(message))
   if 'context lost' in str(message).lower() and hasattr(self,'fallback'):self.fallback()
  def acceptNavigationRequest(self,url,kind,is_main):return url.scheme()=='phone3d' and url.host()=='local'
 def make_view(parent,on_failure):
  view=QWebEngineView(parent);profile=QWebEngineProfile(view);profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.MemoryHttpCache);profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.NoPersistentCookies)
  handler=Handler(profile);profile.installUrlSchemeHandler(b'phone3d',handler);interceptor=OfflineOnly(profile);profile.setUrlRequestInterceptor(interceptor)
  page=Page(profile,view);page.fallback=on_failure;page.setBackgroundColor(QColor('#000000'));view.setPage(page)
  page.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls,False)
  page.settings().setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows,False)
  page.settings().setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled,False)
  profile.downloadRequested.connect(lambda item:item.cancel())
  def loaded(ok):
   if not ok:on_failure();return
   page.runJavaScript('document.body.dataset.renderer',lambda value:on_failure() if value in ('unavailable',None,'') else None)
  view.loadFinished.connect(loaded);view.renderProcessTerminated.connect(lambda *args:on_failure())
  view.setUrl(QUrl('phone3d://local/index.html'));view._profile=profile;view._handler=handler;view._interceptor=interceptor
  return view
else:
 def make_view(parent,on_failure):return None
