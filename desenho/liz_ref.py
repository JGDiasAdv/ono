# mede a tela Ao vivo da Liz, montada a partir dos arquivos dela, sem o servidor
import re, pathlib, json
from playwright.sync_api import sync_playwright
I = pathlib.Path('/mnt/user-data/uploads/Liz/liz-python/liz/recursos/interface')
h = (I / 'index.html').read_text(encoding='utf-8')
h = re.sub(r'<script.*?</script>', '', h, flags=re.S).replace('<head>', f'<head><base href="file://{I}/">')
pathlib.Path('/tmp/ono/n/liz_ref.html').write_text(h, encoding='utf-8')
with sync_playwright() as pw:
    b = pw.chromium.launch(channel='chrome'); g = b.new_page(viewport={'width': 840, 'height': 762})
    g.goto('file:///tmp/ono/n/liz_ref.html')
    r = g.evaluate("""() => { const m = document.getElementById('av-modelo').content.firstElementChild.cloneNode(true);
      m.classList.add('calma'); m.querySelector('[data-c=lista]').classList.add('on');
      const t = m.querySelector('.terminal'); for (let i = 0; i < 9; i++) t.insertAdjacentHTML('beforeend', '<div class="ln"><span class="h">12:33:0' + i + '</span><span class="p">></span><span class="t">olhando a lista de conversas</span></div>');
      const l = document.querySelector('#lista') || document.querySelector('.lista'); l.textContent = ''; l.append(m); document.body.className = '';
      const R = s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(x => +x.toFixed(1)); };
      return Object.fromEntries(['.topo', '.topo svg', '.abas', '.av', '.av-cena', '.av-tit', '.cerebro', '.sinapse', '.aba-wa', '.varre', '.terminal'].map(s => [s, R(s)])); }""")
    print(json.dumps(r)); g.wait_for_timeout(400); g.screenshot(path='/tmp/ono/n/liz_ref.png'); b.close()
