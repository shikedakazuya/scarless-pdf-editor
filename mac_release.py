# SPDX-License-Identifier: AGPL-3.0-only
"""Mac release preflight and explicit notarization acceptance checks."""
import json, os, platform, re, subprocess, sys
from pathlib import Path

TEAM_ID = '8ULN98CHCB'
DEFAULT_PROFILE = 'Scarless Notarization'


def preflight():
    if sys.platform != 'darwin' or platform.machine() != 'arm64':
        raise RuntimeError('Run this build using native ARM64 Python on Apple Silicon.')
    identities = subprocess.check_output(['/usr/bin/security','find-identity','-v','-p','codesigning'],text=True)
    requested = os.environ.get('SCARLESS_MAC_SIGN_IDENTITY','').strip()
    team=os.environ.get('SCARLESS_MAC_TEAM_ID',TEAM_ID).strip()
    if not re.fullmatch(r'[A-Z0-9]{10}',team):raise ValueError('Invalid SCARLESS_MAC_TEAM_ID')
    matches = re.findall(r'^\s*\d+\)\s+([0-9A-Fa-f]{40})\s+"(Developer ID Application: .+? \('+team+r'\))"\s*$',identities,re.M)
    if requested:
        matches = [(digest,name) for digest,name in matches if requested in (digest,name)]
    if len(matches)!=1:
        raise RuntimeError('Expected exactly one valid Developer ID Application signing identity for team '+team+'. Set SCARLESS_MAC_SIGN_IDENTITY to its fingerprint if multiple exist.')
    profile = os.environ.get('SCARLESS_NOTARY_PROFILE',DEFAULT_PROFILE).strip()
    if not profile:raise RuntimeError('A notarization keychain profile is required.')
    subprocess.run(['/usr/bin/xcrun','notarytool','history','--keychain-profile',profile],check=True)
    print('Signing identity:',matches[0][1],flush=True)
    return matches[0][0],profile


def notarize(path,profile,log_dir,label):
    log_dir=Path(log_dir);log_dir.mkdir(parents=True,exist_ok=True)
    print('Submitting for Apple notarization:',path.name,flush=True)
    r=subprocess.run(['/usr/bin/xcrun','notarytool','submit',str(path),'--keychain-profile',profile,'--wait','--output-format','json'],capture_output=True,text=True)
    (log_dir/f'{label}-submission.json').write_text(r.stdout,encoding='utf-8')
    (log_dir/f'{label}-submission.stderr.txt').write_text(r.stderr,encoding='utf-8')
    try:result=json.loads(r.stdout)
    except ValueError:result={}
    submission=result.get('id')
    if submission:
        log=subprocess.run(['/usr/bin/xcrun','notarytool','log',submission,'--keychain-profile',profile],capture_output=True,text=True)
        (log_dir/f'{label}-notary-log.json').write_text(log.stdout,encoding='utf-8')
    if r.returncode or result.get('status')!='Accepted':
        raise RuntimeError(f'Apple notarization not accepted ({result.get("status","unknown")}). See {log_dir}.')
    print('Accepted:',submission,flush=True)
