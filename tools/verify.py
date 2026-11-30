"""Prueft das Repository gegen releases.json.

Pakete:
- Jede Version: genau die Dateien selected.min.css und selected.min.js, SRI und Groesse stimmen.
- Release-Protokoll releases/<paket>/<version>.md vorhanden.
- Ist "commit" gesetzt: 40 Hex-Zeichen, Vorfahre von HEAD, und die Dateien haben in genau
  diesem Commit dieselbe SRI (die commit-gebundene jsDelivr-Adresse liefert also dieselben Bytes).
- Ist "tag" gesetzt: Name sel-<paket>-<version>; existiert der Tag lokal, zeigt er auf "commit".
Lader:
- loader/<version>/loader.html vorhanden, SRI stimmt.
Allgemein:
- Keine Dateien in Versionsordnern ohne Eintrag; keine Muster, die nach Zugangsdaten aussehen.
- Mit --against <git-ref>: keine Version entfernt; Dateien, SRI und Groesse unveraendert;
  commit und tag nur von leer auf einen Wert, danach unveraenderlich. Lader ab Status
  "eingebaut" unveraenderlich.
Aufruf: python3 tools/verify.py [--against origin/main] | --sri <datei>
"""
import base64, hashlib, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ['selected.min.css', 'selected.min.js']
STATUS = {'entwurf', 'staging-test', 'freigegeben', 'zurueckgezogen'}
LOADER_STATUS = {'entwurf', 'eingebaut', 'abgeloest'}
NAME = re.compile(r'^[a-z0-9-]{1,40}$')
VERSION = re.compile(r'^\d+\.\d+\.\d+$')
COMMIT = re.compile(r'^[0-9a-f]{40}$')
SECRET = re.compile(r'(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|gho_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}'
                    r'|-----BEGIN [A-Z ]*PRIVATE KEY-----|xox[baprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9]{32,})')


def sri_bytes(b):
    return 'sha384-' + base64.b64encode(hashlib.sha384(b).digest()).decode()


def git(*args):
    return subprocess.check_output(['git'] + list(args), cwd=ROOT, stderr=subprocess.DEVNULL)


def main():
    if '--sri' in sys.argv:
        p = sys.argv[sys.argv.index('--sri') + 1]
        b = open(p, 'rb').read()
        print(sri_bytes(b), len(b))
        return
    rel = json.load(open(os.path.join(ROOT, 'releases.json')))
    errors = []
    if rel.get('schema') != 1: errors.append('releases.json: schema muss 1 sein')
    seen = set()
    for r in rel.get('releases', []):
        key = (r.get('paket'), r.get('version'))
        tag = 'sel-%s-%s' % key
        if not NAME.match(key[0] or '') or not VERSION.match(key[1] or ''):
            errors.append('Ungueltiger Name/Version: %s@%s' % key); continue
        if key in seen: errors.append('Version doppelt: %s@%s' % key)
        seen.add(key)
        if r.get('status') not in STATUS: errors.append('%s@%s: Status ungueltig' % key)
        if r.get('vertrag') != 1: errors.append('%s@%s: Vertragsversion muss 1 sein' % key)
        if sorted(r.get('files', {})) != FILES: errors.append('%s@%s: files muss genau %s enthalten' % (key + (FILES,)))
        d = os.path.join(ROOT, 'packages', key[0], key[1])
        if not os.path.isdir(d): errors.append('Ordner fehlt: packages/%s/%s' % key); continue
        if sorted(os.listdir(d)) != FILES: errors.append('%s@%s: Ordner enthaelt %s' % (key + (sorted(os.listdir(d)),)))
        if not os.path.isfile(os.path.join(ROOT, 'releases', key[0], key[1] + '.md')):
            errors.append('%s@%s: Release-Protokoll fehlt' % key)
        for f, meta in r.get('files', {}).items():
            p = os.path.join(d, f)
            if not os.path.isfile(p): continue
            b = open(p, 'rb').read()
            if sri_bytes(b) != meta.get('sri'): errors.append('%s@%s/%s: SRI weicht ab' % (key + (f,)))
            if len(b) != meta.get('bytes'): errors.append('%s@%s/%s: Groesse weicht ab' % (key + (f,)))
        c = r.get('commit')
        if c is not None:
            if not COMMIT.match(c): errors.append('%s@%s: commit muss 40 Hex-Zeichen haben' % key)
            else:
                try:
                    subprocess.check_call(['git', 'merge-base', '--is-ancestor', c, 'HEAD'], cwd=ROOT,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    for f, meta in r.get('files', {}).items():
                        if sri_bytes(git('show', '%s:packages/%s/%s/%s' % (c, key[0], key[1], f))) != meta.get('sri'):
                            errors.append('%s@%s/%s: Datei im Commit %s weicht ab' % (key + (f, c[:7])))
                except (subprocess.CalledProcessError, FileNotFoundError):
                    errors.append('%s@%s: commit %s nicht erreichbar oder Datei fehlt darin' % (key + (c[:7],)))
        t = r.get('tag')
        if t is not None:
            if t != tag: errors.append('%s@%s: Tag muss %s heissen' % (key + (tag,)))
            if c is None: errors.append('%s@%s: Tag ohne commit' % key)
            try:
                if git('rev-parse', '-q', '--verify', 'refs/tags/%s^{commit}' % t).decode().strip() != c:
                    errors.append('%s@%s: Tag %s zeigt nicht auf commit' % (key + (t,)))
            except subprocess.CalledProcessError:
                pass  # Tag lokal nicht vorhanden (z. B. vor dem Setzen) – Pruefung entfaellt
    def ls(*p):
        p = os.path.join(ROOT, *p)
        return sorted(os.listdir(p)) if os.path.isdir(p) else []
    for name in ls('packages'):
        for v in ls('packages', name):
            if (name, v) not in seen: errors.append('Versionsordner ohne Eintrag: packages/%s/%s' % (name, v))
    lseen = set()
    for l in rel.get('loader', []):
        v = l.get('version'); lseen.add(v)
        p = os.path.join(ROOT, 'loader', v or '', 'loader.html')
        if l.get('status') not in LOADER_STATUS: errors.append('Lader %s: Status ungueltig' % v)
        if not os.path.isfile(p): errors.append('Lader %s: loader.html fehlt' % v); continue
        if sri_bytes(open(p, 'rb').read()) != l.get('sri'): errors.append('Lader %s: SRI weicht ab' % v)
    for v in ls('loader'):
        if v not in lseen: errors.append('Laderordner ohne Eintrag: loader/%s' % v)
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x != '.git']
        for f in files:
            try:
                if SECRET.search(open(os.path.join(base, f), encoding='utf-8', errors='ignore').read()):
                    errors.append('Moegliche Zugangsdaten in %s' % os.path.relpath(os.path.join(base, f), ROOT))
            except OSError:
                pass
    if '--against' in sys.argv:
        ref = sys.argv[sys.argv.index('--against') + 1]
        try:
            old = json.loads(git('show', '%s:releases.json' % ref))
        except subprocess.CalledProcessError:
            old = {'releases': [], 'loader': []}
        new = {(r['paket'], r['version']): r for r in rel.get('releases', [])}
        for r in old.get('releases', []):
            k = (r['paket'], r['version'])
            if k not in new: errors.append('Version entfernt: %s@%s' % k); continue
            n = new[k]
            if r['files'] != n['files'] or r.get('vertrag') != n.get('vertrag'):
                errors.append('Version veraendert: %s@%s (neue Version anlegen)' % k)
            for f in ('commit', 'tag'):
                if r.get(f) is not None and r.get(f) != n.get(f):
                    errors.append('%s@%s: %s darf nach dem Setzen nicht mehr geaendert werden' % (k + (f,)))
        nl = {l['version']: l for l in rel.get('loader', [])}
        for l in old.get('loader', []):
            if l['version'] not in nl: errors.append('Lader entfernt: %s' % l['version']); continue
            if l.get('status') != 'entwurf' and l.get('sri') != nl[l['version']].get('sri'):
                errors.append('Lader %s veraendert, obwohl eingebaut (neue Laderversion anlegen)' % l['version'])
    for e in errors: print('FEHLER', e)
    print('OK' if not errors else '%d Fehler' % len(errors))
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
