#!/usr/bin/env python3
"""
Construit le paquet de PRODUCTION (propriétaire) à partir du code du dépôt.

Le code du dépôt (branche main) utilise la configuration Firebase du projet de TEST.
Ce script fabrique une copie dont SEULE la configuration Firebase est remplacée par
celle du projet de production (tools/owner-config.json) et dont la version du cache
(sw.js) est renouvelée. Le dépôt n'est jamais modifié.

Utilisation :
    python3 tools/build-owner-package.py                 # depuis le commit courant (HEAD)
    python3 tools/build-owner-package.py --ref origin/main
    python3 tools/build-owner-package.py --config autre-config.json

Résultat : dist/<version>/site-a-deployer.zip   -> à envoyer à Cloudflare (New deployment)
           dist/<version>/code-source.zip       -> copie de sauvegarde (avec firestore.rules)
"""
import argparse, datetime, json, os, re, subprocess, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEPLOY = ['index.html', 'sw.js', 'manifest.webmanifest']          # + icons/*
ICON_DIR = 'icons/'
SOURCE_EXTRA = ['firestore.rules']
CFG_RE = re.compile(r'const cfg=\{[^}]*\};')
KEYS = ['apiKey', 'authDomain', 'projectId', 'storageBucket', 'messagingSenderId', 'appId']


def git(*args, binary=False):
    r = subprocess.run(['git', '-C', ROOT] + list(args), capture_output=True)
    if r.returncode:
        sys.exit('git %s : %s' % (' '.join(args), r.stderr.decode(errors='replace').strip()))
    return r.stdout if binary else r.stdout.decode()


def load_config(path):
    with open(path, encoding='utf-8') as fh:
        c = json.load(fh)
    c = {k: c.get(k) for k in KEYS}
    missing = [k for k, v in c.items() if not v]
    if missing:
        sys.exit('Configuration incomplète, champs manquants : ' + ', '.join(missing))
    pid = c['projectId']
    problems = []
    if not (c['apiKey'].startswith('AIza') and len(c['apiKey']) == 39):
        problems.append('apiKey : format inattendu (39 caractères commençant par AIza)')
    if c['authDomain'] != pid + '.firebaseapp.com':
        problems.append('authDomain ne correspond pas à projectId')
    if c['storageBucket'] != pid + '.firebasestorage.app':
        problems.append('storageBucket ne correspond pas à projectId')
    if c['appId'].split(':')[1:2] != [c['messagingSenderId']]:
        problems.append('appId ne contient pas messagingSenderId')
    if problems:
        sys.exit('Configuration suspecte :\n  - ' + '\n  - '.join(problems))
    return c


def cfg_line(c):
    return 'const cfg={' + ','.join('%s:"%s"' % (k, c[k]) for k in KEYS) + '};'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ref', default='HEAD', help="commit/branche à empaqueter (défaut : HEAD)")
    ap.add_argument('--config', default=os.path.join(ROOT, 'tools', 'owner-config.json'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'dist'))
    a = ap.parse_args()

    cfg = load_config(a.config)
    sha = git('rev-parse', '--short', a.ref).strip()
    files = git('ls-tree', '-r', '--name-only', a.ref).split('\n')
    files = [f for f in files if f]
    deploy_files = [f for f in files if f in DEPLOY or f.startswith(ICON_DIR)]
    for need in DEPLOY:
        if need not in deploy_files:
            sys.exit('Fichier absent du commit %s : %s' % (sha, need))

    version = 'v-owner-%s-%s' % (datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M'), sha)
    out = os.path.join(a.out, version)
    os.makedirs(out)

    content = {}
    for f in deploy_files + [x for x in SOURCE_EXTRA if x in files]:
        data = git('show', '%s:%s' % (a.ref, f), binary=True)
        if f == 'index.html':
            s = data.decode('utf-8')
            found = CFG_RE.findall(s)
            if len(found) != 1:
                sys.exit("index.html : la ligne « const cfg={...}; » est introuvable ou en double")
            old_pid = re.search(r'projectId:"([^"]+)"', found[0]).group(1)
            s = CFG_RE.sub(lambda m: cfg_line(cfg), s)
            if old_pid != cfg['projectId'] and ('"%s"' % old_pid in s or old_pid + '.firebase' in s):
                sys.exit("Des traces de l'ancien projet (%s) subsistent dans index.html" % old_pid)
            data = s.encode('utf-8')
        elif f == 'sw.js':
            s, n = re.subn(r"const VERSION = '[^']*';", "const VERSION = '%s';" % version, data.decode('utf-8'))
            if n != 1:
                sys.exit("sw.js : la ligne « const VERSION = '...'; » est introuvable")
            data = s.encode('utf-8')
        content[f] = data

    def pack(name, names):
        p = os.path.join(out, name)
        with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as z:
            for f in names:
                z.writestr(f, content[f])
        return p

    p1 = pack('site-a-deployer.zip', deploy_files)
    p2 = pack('code-source.zip', list(content))
    print('Commit empaqueté        :', sha)
    print('Projet Firebase (prod)  :', cfg['projectId'])
    print('Version du cache        :', version)
    print('À envoyer à Cloudflare  :', p1, '(%d Ko)' % (os.path.getsize(p1) // 1024))
    print('Sauvegarde du code      :', p2, '(%d Ko)' % (os.path.getsize(p2) // 1024))
    print("Si firestore.rules a changé : la publier dans les DEUX projets Firebase (test et production).")


if __name__ == '__main__':
    main()
