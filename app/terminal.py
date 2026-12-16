"""Qt terminal displaying the original engine through a real Linux pseudo-terminal."""
import codecs,os,signal,struct,subprocess,sys
from pathlib import Path
import pyte
from PySide6.QtCore import Qt,QTimer,Signal
from PySide6.QtGui import QFont,QKeySequence,QTextCursor
from PySide6.QtWidgets import QPlainTextEdit,QApplication

class Terminal(QPlainTextEdit):
    finished=Signal(int)
    def __init__(self):
        super().__init__();self.setObjectName('Terminal');self.setReadOnly(True)
        self.setFont(QFont('Ubuntu Mono',11));self.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.screen=pyte.HistoryScreen(100,28,history=1500);self.stream=pyte.Stream(self.screen)
        self.decoder=codecs.getincrementaldecoder('utf-8')('replace');self.proc=None;self.master=None;self.snapshot='';self.pending_text='';self.last_text=''
        self.timer=QTimer(self);self.timer.timeout.connect(self.drain);self.timer.setInterval(40)
        self.setPlainText('Your original Legacy iOS Kit session will appear here.\n\nArrow keys, Enter and password prompts work inside this terminal.\nCtrl+Shift+C copies selected text. Ctrl+C interrupts the running engine.')
    def running(self):return self.proc is not None and self.proc.poll() is None
    def start(self,command,cwd):
        if sys.platform!='linux':raise RuntimeError('The original USB engine runs on Linux. The Windows preview cannot operate devices.')
        if self.running():raise RuntimeError('Finish the current session before opening another workflow.')
        import pty
        self.screen.reset();self.decoder.reset();self.last_text='';self.screen.history.top.clear();self.screen.history.bottom.clear()
        master,slave=pty.openpty();self.master=master;os.set_blocking(master,False)
        env=dict(os.environ,TERM='xterm',COLORTERM='truecolor',PYTHONUNBUFFERED='1')
        runner=Path(__file__).with_name('session_runner.py')
        try:
            self.proc=subprocess.Popen([sys.executable,str(runner),*command],cwd=cwd,env=env,stdin=slave,stdout=slave,stderr=slave,start_new_session=True,close_fds=True)
        except Exception:
            os.close(master);self.master=None;raise
        finally:os.close(slave)
        self.resize_terminal();self.timer.start();self.setFocus()
    def resize_terminal(self):
        cols=max(60,int(self.viewport().width()/max(1,self.fontMetrics().horizontalAdvance('M'))))
        rows=max(15,int(self.viewport().height()/max(1,self.fontMetrics().height())))
        self.screen.resize(rows,cols)
        if self.master is not None and sys.platform=='linux':
            import fcntl,termios
            try:fcntl.ioctl(self.master,termios.TIOCSWINSZ,struct.pack('HHHH',rows,cols,0,0))
            except OSError:pass
    def resizeEvent(self,event):super().resizeEvent(event);self.resize_terminal()
    def write(self,data):
        if self.master is not None and self.running():
            try:os.write(self.master,data)
            except OSError:pass
    def keyPressEvent(self,event):
        if event.matches(QKeySequence.Copy) and event.modifiers()&Qt.ShiftModifier:self.copy();return
        if event.modifiers()&(Qt.ControlModifier|Qt.ShiftModifier)==(Qt.ControlModifier|Qt.ShiftModifier):
            if event.key()==Qt.Key_C:self.copy();return
            if event.key()==Qt.Key_V:self.write(QApplication.clipboard().text().encode());return
        if not self.running():super().keyPressEvent(event);return
        keys={Qt.Key_Return:b'\r',Qt.Key_Enter:b'\r',Qt.Key_Backspace:b'\x7f',Qt.Key_Up:b'\x1b[A',Qt.Key_Down:b'\x1b[B',Qt.Key_Right:b'\x1b[C',Qt.Key_Left:b'\x1b[D',Qt.Key_Escape:b'\x1b',Qt.Key_Tab:b'\t',Qt.Key_Home:b'\x1b[H',Qt.Key_End:b'\x1b[F',Qt.Key_Delete:b'\x1b[3~',Qt.Key_Backtab:b'\x1b[Z',Qt.Key_PageUp:b'\x1b[5~',Qt.Key_PageDown:b'\x1b[6~'}
        if event.modifiers()&Qt.ControlModifier and Qt.Key_A<=event.key()<=Qt.Key_Z:self.write(bytes([event.key()-Qt.Key_A+1]));return
        self.write(keys.get(event.key(),event.text().encode('utf-8')))
    def insertFromMimeData(self,source):
        if self.running():self.write(source.text().encode('utf-8'))
    def render(self):
        def line_text(line):return ''.join(line[i].data if i in line else ' ' for i in range(self.screen.columns)).rstrip()
        text='\n'.join([*(line_text(line) for line in self.screen.history.top),*self.screen.display]).rstrip()
        if text==self.last_text:return
        at_bottom=self.verticalScrollBar().value()>=self.verticalScrollBar().maximum()-3
        self.setPlainText(text);self.last_text=text
        if at_bottom:self.moveCursor(QTextCursor.End)
    def drain(self):
        if self.master is None:return
        for _ in range(8):
            try:data=os.read(self.master,32768)
            except BlockingIOError:break
            except OSError:break
            if not data:break
            self.stream.feed(self.decoder.decode(data))
        self.render()
        if self.proc is not None and self.proc.poll() is not None:
            code=self.proc.returncode;self.timer.stop();os.close(self.master);self.master=None;self.finished.emit(code)
    def interrupt(self):
        if self.running():os.killpg(self.proc.pid,signal.SIGINT)
