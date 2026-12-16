"""Workflow definitions and command construction. Does not import GUI modules."""
from dataclasses import dataclass
from pathlib import Path
import re, shlex, platform, shutil

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / 'engine'
@dataclass(frozen=True)
class Workflow:
    name: str
    subtitle: str
    details: str
    flags: tuple = ()
    route: str = 'Main menu'

WORKFLOWS = (
    Workflow('Restore & downgrade','Bring your device back to the version you need.','Signed OTA restores, SHSH restores, powdersn0w, blobless restores, tethered restores and custom IPSWs stay in the original engine. Available choices depend on the connected model and firmware. Restoring can erase data.',route='Select Restore/Downgrade from the original menu'),
    Workflow('SHSH & tickets','Keep the signatures that matter.','Save onboard SHSH, retrieve Cydia blobs and use the original signing workflows. The engine decides which methods apply to your device.',route='Select Save SHSH Blobs from the original menu'),
    Workflow('Jailbreak','Original jailbreak methods. One workspace.','Access the upstream jailbreak methods for supported legacy iOS releases. Read the engine’s device and version checks before proceeding.',route='Select Jailbreak from the original menu'),
    Workflow('DFU assistant','Step-by-step guidance into DFU mode.','Launch the original DFU helper. Follow its timing and device-specific instructions. DFU mode and recovery mode are different.',('--dfuhelper',),'Original DFU helper'),
    Workflow('Recovery','Leave recovery when you are ready.','Ask the original engine to exit recovery. Tethered devices may still require their appropriate boot method.',('--exit-recovery',),'Original exit-recovery operation'),
    Workflow('SSH ramdisk','Open a deeper device workspace.','Boot an upstream SSH ramdisk for a supported device. Image selection, exploit setup, SSH and device checks remain in the original engine.',('--sshrd',),'Original SSH ramdisk workflow'),
    Workflow('Apps & TrollStore','Install, manage and recover your apps.','AppSync IPA installation, app dumping, app listing, sideloading and TrollStore methods are available through the original engine where supported.',route='Select App Management / TrollStore in the original menu'),
    Workflow('Backups & data','Keep your data close.','Use the original backup, restore, mounting and data-management workflows. Backups may contain personal information. Erasing and restoring remain explicit upstream actions.',route='Select Data Management in the original menu'),
    Workflow('Device utilities','The smaller tools, all together.','Pairing, battery/device reports, reboot/shutdown, activation, NVRAM, baseband and activation-record tools remain subject to upstream availability and safeguards.',route='Select Useful Utilities in the original menu'),
    Workflow('Offline workspace','Prepare files without a connected device.','Open the original no-device mode for the workflows it supports. Internet access may still be needed to retrieve tools or firmware.',('--no-device',),'Original no-device menu'),
)

def documented_options(engine=ENGINE):
    text=(engine/'restore.sh').read_text(encoding='utf-8')
    return set(re.findall(r'^    (--[a-z0-9-]+)',text,re.M))

def build_command(workflow, extra='', device='', ecid='', engine=ENGINE):
    allowed=documented_options(engine)
    tokens=shlex.split(extra)
    for token in tokens:
        if token.split('=',1)[0] not in allowed:
            raise ValueError('Use a documented option, with values joined by =: '+token)
    if device and not re.fullmatch(r'(?:iPhone|iPad|iPod|AppleTV)\d+,\d+',device):
        raise ValueError('Use a product identifier such as iPhone5,1.')
    if ecid and not re.fullmatch(r'(?:0[xX][0-9a-fA-F]{1,16}|\d{1,20})',ecid):
        raise ValueError('ECID must be decimal or 0x-prefixed hexadecimal.')
    if ecid:
        if int(ecid,16 if ecid.lower().startswith('0x') else 10)>2**64-1:raise ValueError('ECID is larger than 64 bits.')
    flags=['--no-color',*workflow.flags,*tokens]
    if device:flags.append('--device='+device)
    if ecid:flags.append('--ecid='+ecid)
    return ['bash',str(engine/'restore.sh'),*dict.fromkeys(flags)]

def readiness(engine=ENGINE):
    return [('Linux',platform.system()=='Linux','A real Linux session is required for the original USB backends.'),
            ('Original engine',(engine/'restore.sh').is_file(),'The bundled upstream script and resources.'),
            ('Bash',bool(shutil.which('bash')),'The engine runs in Bash.'),
            ('sudo',bool(shutil.which('sudo')),'The engine requests privileges itself when needed.'),
            ('USB tools',bool(shutil.which('lsusb')),'usbutils helps identify connected devices.')]
