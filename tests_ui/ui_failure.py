"""Capture synthetic UI geometry only when a browser regression fails."""

import json
from pathlib import Path


def capture_failure(test):
    result = test._outcome.result
    if not any(entry[0] is test for entry in result.failures + result.errors):
        return
    folder = Path(__file__).resolve().parents[1] / 'work/ui-failures'
    folder.mkdir(parents=True, exist_ok=True)
    name = test.id().replace('.', '_')
    state = test.page.evaluate("""() => ({theme:document.body.dataset.theme,view:document.body.dataset.view,
        stylesheets:[...document.styleSheets].map(s=>({href:s.href,rules:s.cssRules.length})),
        resources:performance.getEntriesByType('resource').filter(r=>r.name.endsWith('.css')||r.name.endsWith('.js')).map(r=>({url:r.name,bytes:r.transferSize,duration:r.duration})),
        active:document.activeElement.id,targets:['.listen-toolbar','.transcript-panel','.answer-panel','#layout-menu',
        '#output','#transcript','#language','.preset-apply[data-preset="Meeting"]'].flatMap(selector=>
            [...document.querySelectorAll(selector)].map(el=>{const r=el.getBoundingClientRect(),s=getComputedStyle(el);
                const hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
                return {selector,rect:r.toJSON(),scrollTop:el.scrollTop,scrollHeight:el.scrollHeight,clientHeight:el.clientHeight,
                    z:s.zIndex,position:s.position,overflow:s.overflow,transform:s.transform,hit:hit?.outerHTML.slice(0,180)};}))})""")
    (folder / (name + '.json')).write_text(json.dumps(state, indent=2), encoding='utf-8')
    test.page.screenshot(path=str(folder / (name + '.png')), full_page=True)
    print('UI_FAILURE_DIAGNOSTIC ' + json.dumps(state), flush=True)
