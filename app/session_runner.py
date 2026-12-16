"""Run inside a new Linux session and acquire the real PTY as controlling terminal."""
import os,sys
if sys.platform!='linux':raise SystemExit('This engine requires Linux.')
import fcntl,termios
fcntl.ioctl(0,termios.TIOCSCTTY,0)
os.execvp(sys.argv[1],sys.argv[1:])
