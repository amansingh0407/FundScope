"""Optional local headless Chrome smoke check with real CSS viewport widths."""
import json
from pathlib import Path
import subprocess
import shutil
import tempfile
from html import escape

ROOT = Path(__file__).resolve().parent
chrome = shutil.which('google-chrome') or shutil.which('chromium') or r'C:\Program Files\Google\Chrome\Application\chrome.exe'
probe = """<script>
try{
  const result=[];
  function check(){
    const wide=[...document.querySelectorAll('.panel,.controls,.plot,.bar,main')].filter(x=>x.scrollWidth>x.clientWidth+2);
    if(document.body.scrollWidth>innerWidth+2||wide.length||$('error').textContent||
       document.querySelectorAll('#leaderboard tbody tr').length!==5||document.querySelectorAll('#minis article').length!==4)throw Error('Layout or calculation failed at '+innerWidth+' '+wide.map(x=>x.className));
    result.push(innerWidth);
  }
  check();
  if(document.querySelectorAll('svg.chart').length!==4)throw Error('Missing default chart');
  $('dayMode').click();check();$('nightMode').click();check();
  $('lump').click();check();$('views').lastChild.click();check();
  $('periods').firstChild.click();check();$('periods').lastChild.click();check();
  $('sip').click();$('views').firstChild.click();
  $('step').value='10';update();check();
  if(model.paid<=1200000)throw Error('Step-up failed');
  $('method').click();if(!$('help').open)throw Error('Guide');$('help').close();
  $('growth').querySelector('.legend button').click();check();
  $('growth').querySelector('.actions button').click();
  if(!$('growth').classList.contains('expanded'))throw Error('Expand');
  $('growth').querySelector('.actions button').click();
  $('leaderboard').querySelector('button').click();
  $('start').value='2026-12-31';update();
  if(!$('output').hidden)throw Error('Date validation');
  $('periods').lastChild.click();
  selects[3].value='';update();
  if(model.rows.length!==4)throw Error('Remove a fund');
  const mixed=options.find(k=>db[k].category==='Large Cap');
  selects[3].value=mixed;update();
  if(!$('bench').disabled||model.rows.length!==4)throw Error('Category guard');
  parent.document.querySelector('output').append('PASS'+innerWidth+' ');
}catch(e){parent.document.querySelector('output').append('FAIL '+e.message)}
</script>"""
widths = [320,375,768,1100,1440]
def check(folder):
    html = (ROOT/folder/'index.html').read_text(encoding='utf8').replace('</body>',probe+'</body>')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        tmp=Path(temp)
        page=tmp/'check.html'
        page.write_text('<!doctype html><meta charset="utf-8"><output></output>'+
            ''.join(f'<iframe width="{w}" height="1000" srcdoc="{escape(html)}"></iframe>' for w in widths),encoding='utf8')
        result=subprocess.run([chrome,'--headless','--disable-gpu','--no-first-run','--disable-background-networking',
            '--user-data-dir='+str(tmp/'profile'),'--dump-dom',page.as_uri()],capture_output=True,timeout=60)
        if result.returncode:
            raise SystemExit(result.stderr.decode(errors='replace')[-500:])
        status=result.stdout.decode('utf8').split('<output>')[-1].split('</output>')[0][:300]
        print(status)
        if not all('PASS'+str(w) in status for w in widths):
            raise SystemExit('Layout checks incomplete')
    

if __name__=='__main__':
    for folder in ['docs','demo']:
        check(folder)
