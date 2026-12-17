"""Inject the owner-authorized shared credential into a release, not Git source."""
import os
from pathlib import Path
key=os.environ.get('GEMINI_API_KEY','').strip()
if not key:raise SystemExit('Missing repository GEMINI_API_KEY secret. Release was not packaged.')
path=Path(__file__).resolve().parent.parent/'app/_gemini_builtin.py'
path.write_text('# Generated in the release runner. Public downloads expose this shared key.\nAPI_KEY = '+repr(key)+'\n',encoding='utf-8')
path.chmod(0o600)
print('Configured the publisher shared Gemini key for this release.')
