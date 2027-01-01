"""Private release via Git. Optional isolated GitHub Pages demo via GitHub CLI."""
from pathlib import Path
from tempfile import mkdtemp,TemporaryDirectory
from urllib.request import urlopen
from urllib.error import HTTPError
import json,shutil,subprocess,sys,time
from build_site import build,render,fictional

ROOT=Path(__file__).resolve().parent
OWNER='amansingh0407'
ARCHIVE=OWNER+'/FundScope'
DEMO=OWNER+'/FundScope-Demo'
BRANCH='main'
FILES=['README.md','phase3.md','VALIDATION.md','FundScope-Report.pdf','make_report.py',
       'build_site.py','test_phase3.py','test_phase4.py','check_layout.py','release.py',
       'docs/index.html','demo/index.html','web/engine.js','web/template.html',
       'web/style.css','web/app.js','web/export.js']


def run(*cmd,cwd=ROOT):
    result=subprocess.run(cmd,cwd=cwd)
    if result.returncode:raise subprocess.CalledProcessError(result.returncode,cmd)


def read(*cmd,cwd=ROOT):
    return subprocess.check_output(cmd,cwd=cwd,text=True).strip()


def commit(folder,paths,title):
    run('git','add','--',*paths,cwd=folder)
    changes=read('git','diff','--cached','--name-only',cwd=folder)
    if changes:
        if not set(changes.splitlines())<=set(paths):
            raise SystemExit('Unexpected staged files')
        run('git','-c','user.name=Aman Singh','-c','user.email=amansingh0407@users.noreply.github.com',
            'commit','-m',title,cwd=folder)


def push(folder):
    run('git','push','origin','HEAD:main',cwd=folder)
    head=read('git','rev-parse','HEAD',cwd=folder)
    if read('git','ls-remote','origin','refs/heads/main',cwd=folder).split()[:1]!=[head]:
        raise SystemExit('GitHub commit verification failed')
    print('Verified remote main',head)


def screens():
    from check_layout import chrome
    run(sys.executable,'check_layout.py')
    (ROOT/'screenshots').mkdir(exist_ok=True)
    files=[]
    with TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        for name,size in [('desktop','1440,1040'),('mobile','390,900')]:
            target='screenshots/'+name+'.png'
            page=ROOT/'docs/index.html'
            if name=='mobile':
                page=Path(temp)/'mobile.html'
                from html import escape
                page.write_text('<meta charset="utf-8"><body style="margin:0"><iframe width="390" height="900" style="border:none" srcdoc="'+escape((ROOT/'docs/index.html').read_text('utf8'))+'"></iframe>',encoding='utf8')
            fresh=Path(temp)/(name+'.png')
            run(chrome,'--headless','--no-first-run','--disable-gpu','--disable-background-networking',
                '--user-data-dir='+str(Path(temp)/name),'--window-size='+size,
                '--screenshot='+str(fresh),page.as_uri())
            if fresh.stat().st_size<10000:raise ValueError('Check screenshot')
            shutil.copyfile(fresh,ROOT/target)
            files.append(target)
    return files


def archive():
    folder=Path(mkdtemp(prefix='FundScope-release-'))
    print('Working copy',folder,flush=True)
    run('git','clone','--branch',BRANCH,'--single-branch','https://github.com/'+ARCHIVE+'.git',str(folder))
    try:
        with urlopen('https://api.github.com/repos/'+ARCHIVE,timeout=20):
            raise SystemExit('Archive publicly accessible. Stopping private upload.')
    except HTTPError as e:
        if e.code!=404:raise
    if read('git','rev-parse','HEAD',cwd=folder)!='0ad91a364aefb7372bee2c226986cb164a82899b':
        if all((folder/f).is_file() and (folder/f).read_bytes().replace(b'\r\n',b'\n')==(ROOT/f).read_bytes().replace(b'\r\n',b'\n') for f in FILES):
            print('Private release already present')
            return
        raise SystemExit('Remote branch changed. Review before publishing.')
    assets=[]
    try:
        assets=screens()
    except (OSError,ValueError,SystemExit,subprocess.SubprocessError) as e:
        print('Browser checks pending:',e)
        if '--archive-only' not in sys.argv:
            raise SystemExit('Release paused before upload. Use --archive-only for private backup without browser checks.')
    for f in FILES+assets:
        dest=folder/f
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/f,dest)
    run(sys.executable,'-m','unittest','-b','-q',cwd=folder)
    commit(folder,FILES+assets,'Release FundScope dashboard, research note and validation suite')
    push(folder)


def public_demo():
    if not shutil.which('gh'):
        raise SystemExit('Public demo pending. GitHub CLI (gh) is required for Pages setup.')
    if read('gh','api','user','--jq','.login').lower()!=OWNER:
        raise SystemExit('Sign in to GitHub CLI as '+OWNER)
    html=(ROOT/'demo/index.html').read_text('utf8')
    if html!=render(fictional(),True):raise SystemExit('Unexpected demo contents')
    # New repo and new history. Never attach the private archive to a public remote.
    folder=Path(mkdtemp(prefix='FundScope-synthetic-'))
    (folder/'index.html').write_text(html,encoding='utf8')
    run('git','init','-b','main',cwd=folder)
    commit(folder,['index.html'],'Publish fictional FundScope calculator demo')
    run('gh','repo','create',DEMO,'--public','--description','FundScope calculator with fictional data only',cwd=folder)
    run('git','remote','add','origin','https://github.com/'+DEMO+'.git',cwd=folder)
    push(folder)
    subprocess.run(['gh','api','--method','POST','repos/'+DEMO+'/pages','--input','-'],
                   input=json.dumps({'source':{'branch':'main','path':'/'}}),text=True,check=True)
    verify()


def verify():
    url='https://'+OWNER+'.github.io/FundScope-Demo/'
    for attempt in range(24):
        try:
            with urlopen(url,timeout=12) as response:
                if response.read().decode('utf8').replace('\r\n','\n')==render(fictional(),True).replace('\r\n','\n'):
                    print('Verified public demo',url)
                    return
        except OSError:
            pass
        time.sleep(5)
    raise SystemExit('Pages pending. Retry python release.py --verify')


if __name__=='__main__':
    if sys.argv[1:]==['--verify']:
        verify()
    elif sys.argv[1:] in ([],['--archive-only'],['--demo']):
        build()
        run(sys.executable,'-m','unittest','-b','-q')
        if '--demo' in sys.argv:
            run(sys.executable,'check_layout.py')
            public_demo()
        else:
            try:
                archive()
            except (OSError,subprocess.CalledProcessError) as err:
                raise SystemExit('Release stopped. Check the message above. '+str(err))
    else:
        raise SystemExit('Use python release.py [--archive-only | --demo | --verify]')

