# -*- coding: utf-8 -*-
"""Finalize a report HTML into a SELF-CONTAINED file with an in-page toolbar.

After the agent writes the report body (content + inline CSS), run this to stamp
a floating toolbar that gives the OPENED page three powers, with NO installs for
whoever receives the file:
  - Edit   : make the page text editable (contenteditable)
  - Save   : write changes back to the same .html (File System Access API)
  - Image  : export the page to PNG in-browser (html2canvas, BUNDLED inline)

html2canvas is embedded directly into the output, so the result is one portable
.html — works offline, opens in Edge/Chrome, recipients install nothing.

Idempotent + upgrade-aware: any prior report-kit / editable-html toolbar is
stripped and replaced with the current version.

Usage:
  python build_report.py report.html
  python build_report.py "reports/*.html" --out dist
"""
import argparse
import glob
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB = HERE / "assets" / "html2canvas.min.js"

START = "<!-- report-kit toolbar v1 -->"
END = "<!-- /report-kit toolbar -->"

# strip any prior injected pieces (report-kit OR the older editable-html), any version
CLEAN_RES = [
    re.compile(r"[ \t]*<!-- /?(?:report-kit|editable-html) toolbar[^>]*-->\n?", re.IGNORECASE),
    re.compile(r"[ \t]*<style data-edit-keep>.*?</style>\n?", re.DOTALL | re.IGNORECASE),
    re.compile(r"[ \t]*<script data-edit-keep>.*?</script>\n?", re.DOTALL | re.IGNORECASE),
]

CSS = r'''<style data-edit-keep>
  #__rk_bar{position:fixed;right:18px;bottom:18px;z-index:99999;display:flex;gap:8px;
    font-family:"Segoe UI","Microsoft JhengHei",system-ui,sans-serif}
  #__rk_bar button{border:0;border-radius:999px;padding:9px 16px;font-size:13px;font-weight:700;
    cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,.25)}
  #__rk_bar .b_edit{background:#2563eb;color:#fff}
  #__rk_bar .b_edit.on{background:#d97706}
  #__rk_bar .b_save{background:#16a34a;color:#fff;display:none}
  #__rk_bar .b_save.show{display:inline-block}
  #__rk_bar .b_snap{background:#7c3aed;color:#fff}
  #__rk_toast{position:fixed;right:18px;bottom:64px;z-index:99999;background:#0f172a;color:#fff;
    padding:8px 14px;border-radius:8px;font-size:12.5px;opacity:0;transition:opacity .25s;
    font-family:"Segoe UI","Microsoft JhengHei",system-ui,sans-serif;pointer-events:none}
  body.__rk_editing [contenteditable="true"]{outline:2px dashed rgba(217,119,6,.6)}
  @media print{#__rk_bar,#__rk_toast{display:none}}
</style>'''

TOOLBAR_JS = r'''<script data-edit-keep>
(function(){
  if(window.__rkToolbarLoaded) return; window.__rkToolbarLoaded=true;
  var handle=null, editing=false;
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x)e.textContent=x;return e;}
  function toast(m){var t=document.getElementById('__rk_toast');if(!t)return;t.textContent=m;t.style.opacity=1;setTimeout(function(){t.style.opacity=0;},1900);}
  function serialize(){
    var clone=document.documentElement.cloneNode(true);
    clone.querySelectorAll('[data-rk-ui]').forEach(function(n){n.remove();});
    clone.querySelectorAll('[contenteditable]').forEach(function(n){n.removeAttribute('contenteditable');});
    var b=clone.querySelector('body'); if(b) b.classList.remove('__rk_editing');
    return '<!DOCTYPE html>\n'+clone.outerHTML;
  }
  async function save(){
    try{
      if(!window.showSaveFilePicker){
        var blob=new Blob([serialize()],{type:'text/html'});
        var a=document.createElement('a');a.href=URL.createObjectURL(blob);
        a.download=(location.pathname.split('/').pop()||'report.html');a.click();
        toast('已下載(此瀏覽器不支援直接寫回)');return;
      }
      if(!handle){ var p=await window.showOpenFilePicker({types:[{description:'HTML',accept:{'text/html':['.html','.htm']}}]}); handle=p[0]; }
      if((await handle.requestPermission({mode:'readwrite'}))!=='granted'){toast('權限被拒');return;}
      var w=await handle.createWritable();await w.write(serialize());await w.close();
      toast('已存檔 ✓');
    }catch(e){ if(e.name!=='AbortError') toast('存檔失敗: '+e.message); }
  }
  async function snap(){
    var bar=document.getElementById('__rk_bar'), toa=document.getElementById('__rk_toast');
    try{
      if(!window.html2canvas){ toast('截圖元件未內嵌'); return; }
      toast('產生圖片中…');
      if(editing) toggle();
      if(bar) bar.style.visibility='hidden'; if(toa) toa.style.visibility='hidden';
      var canvas=await html2canvas(document.body,{scale:2,useCORS:true,
        backgroundColor:getComputedStyle(document.body).backgroundColor||'#ffffff',
        windowWidth:document.documentElement.scrollWidth});
      if(bar) bar.style.visibility=''; if(toa) toa.style.visibility='';
      var name=(location.pathname.split('/').pop()||'report.html').replace(/\.html?$/i,'')+'.png';
      var blob=await new Promise(function(r){canvas.toBlob(r,'image/png');});
      if(window.showSaveFilePicker){
        var h=await window.showSaveFilePicker({suggestedName:name,types:[{description:'PNG',accept:{'image/png':['.png']}}]});
        var w=await h.createWritable();await w.write(blob);await w.close();
      }else{ var a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click(); }
      toast('已另存圖片 ✓');
    }catch(e){ if(bar) bar.style.visibility=''; if(toa) toa.style.visibility='';
      if(e.name!=='AbortError') toast('截圖失敗: '+(e&&e.message||e)); }
  }
  function toggle(){
    editing=!editing;
    document.body.contentEditable=editing;
    document.body.classList.toggle('__rk_editing',editing);
    var eb=document.querySelector('#__rk_bar .b_edit'), sb=document.querySelector('#__rk_bar .b_save');
    eb.classList.toggle('on',editing); eb.textContent=editing?'✓ 編輯中':'✏️ 編輯';
    sb.classList.toggle('show',editing);
  }
  function build(){
    var bar=el('div'); bar.id='__rk_bar'; bar.setAttribute('data-rk-ui',''); bar.contentEditable='false';
    var b1=el('button','b_edit','✏️ 編輯'); b1.onclick=toggle;
    var b2=el('button','b_save','💾 存檔'); b2.onclick=save;
    var b3=el('button','b_snap','📷 另存圖片'); b3.onclick=snap;
    bar.appendChild(b1); bar.appendChild(b2); bar.appendChild(b3); document.body.appendChild(bar);
    var t=el('div'); t.id='__rk_toast'; t.setAttribute('data-rk-ui',''); t.contentEditable='false'; document.body.appendChild(t);
    document.addEventListener('keydown',function(e){if((e.ctrlKey||e.metaKey)&&String(e.key).toLowerCase()==='s'){e.preventDefault();if(editing)save();}});
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',build); else build();
})();
</script>'''


def lib_script():
    if not LIB.exists():
        sys.exit(f"missing bundled lib: {LIB}\n(run the skill install step to fetch html2canvas.min.js)")
    code = LIB.read_text(encoding="utf-8")
    code = code.replace("</script", "<\\/script")  # safe to inline inside <script>
    return "<script data-edit-keep>/* html2canvas 1.4.1 (bundled, offline) */\n" + code + "\n</script>"


def block():
    return "\n".join([START, CSS, lib_script(), TOOLBAR_JS, END])


def strip_existing(html):
    had = False
    for rx in CLEAN_RES:
        html, k = rx.subn("", html)
        had = had or k > 0
    return html, had


def expand_inputs(inputs):
    files = []
    for item in inputs:
        p = Path(item)
        if p.is_dir():
            files += sorted(str(x) for x in p.glob("*.html"))
        elif any(ch in item for ch in "*?["):
            files += sorted(glob.glob(item))
        elif p.exists():
            files.append(str(p))
        else:
            print(f"!! not found: {item}", file=sys.stderr)
    seen, out = set(), []
    for f in files:
        rp = os.path.abspath(f)
        if rp not in seen:
            seen.add(rp)
            out.append(rp)
    return out


def main():
    ap = argparse.ArgumentParser(description="Finalize report HTML into a self-contained file")
    ap.add_argument("inputs", nargs="+", help="HTML file(s) / glob(s) / dir(s)")
    ap.add_argument("--out", default=None, help="output dir (default: in place)")
    args = ap.parse_args()

    files = expand_inputs(args.inputs)
    if not files:
        sys.exit("usage: python build_report.py <html...> [--out dir]")
    if args.out:
        os.makedirs(args.out, exist_ok=True)
    blk = block()
    n = 0
    for f in files:
        html = Path(f).read_text(encoding="utf-8")
        html, had = strip_existing(html)
        low = html.lower()
        idx = low.rfind("</body>")
        if idx == -1:
            print(f"!! no </body>, skipped: {f}")
            continue
        out_html = html[:idx] + blk + "\n" + html[idx:]
        dest = os.path.join(args.out, Path(f).name) if args.out else f
        Path(dest).write_text(out_html, encoding="utf-8")
        kb = len(out_html.encode("utf-8")) // 1024
        print(f"{'rebuilt' if had else 'built'}: {dest}  ({kb} KB, self-contained)")
        n += 1
    print(f"\ndone: {n} self-contained report(s)")


if __name__ == "__main__":
    main()
