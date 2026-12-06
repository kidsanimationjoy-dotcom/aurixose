package com.aurixose.app;

/**
 * A second, DOM-owned cursor inside the active WebView.
 * It never reads physical pointer events or sends system mouse input.
 */
public final class ArrowVirtualCursor {
    private ArrowVirtualCursor() {}

    public static final String INIT_JS =
        "(function(){"
        + "if(window.__aurixoseVirtualArrow)return 'ready';"
        + "const style=document.createElement('style');"
        + "style.textContent='#__aurixose_virtual_arrow{position:fixed;z-index:2147483647;pointer-events:none;"
        + "display:none;align-items:center;gap:5px;padding:5px 8px;border-radius:8px;"
        + "background:#7c3aed;color:#fff;font:700 12px Arial,sans-serif;box-shadow:0 2px 12px #0008;"
        + "border:2px solid #fff;transform:translate(-10px,-70%)}"
        + ".__aurixose_arrow_target{outline:3px solid #a78bfa!important;outline-offset:3px!important}';"
        + "document.documentElement.appendChild(style);"
        + "const cursor=document.createElement('div');cursor.id='__aurixose_virtual_arrow';"
        + "cursor.textContent='➤ ARROW';document.documentElement.appendChild(cursor);"
        + "let index=-1,last=null;"
        + "const targets=()=>Array.from(document.querySelectorAll('input,select,textarea,[contenteditable=true]'))"
        + ".filter(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e),t=(e.type||'').toLowerCase();"
        + "return r.width>0&&r.height>0&&r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<innerWidth"
        + "&&s.display!=='none'&&s.visibility!=='hidden'&&!e.disabled"
        + "&&!['hidden','password','submit','button','reset','file','image'].includes(t);});"
        + "const place=()=>{if(!last||!last.isConnected){cursor.style.display='none';return false;}"
        + "const r=last.getBoundingClientRect();if(r.width<=0||r.height<=0){cursor.style.display='none';return false;}"
        + "cursor.style.left=Math.max(4,Math.min(innerWidth-120,r.left))+'px';"
        + "cursor.style.top=Math.max(24,Math.min(innerHeight-8,r.top))+'px';cursor.style.display='inline-flex';return true;};"
        + "const move=step=>{const list=targets();if(!list.length){cursor.style.display='none';return 'no-visible-fields';}"
        + "if(step===0&&last&&list.includes(last)){index=list.indexOf(last);place();return 'ready';}"
        + "if(index<0)index=step<0?list.length-1:0;else if(step!==0)index=(index+step+list.length)%list.length;"
        + "index=Math.max(0,Math.min(list.length-1,index));if(last)last.classList.remove('__aurixose_arrow_target');"
        + "last=list[index];last.classList.add('__aurixose_arrow_target');cursor.textContent='➤ ARROW '+(index+1)+'/'+list.length;"
        + "place();return 'field-'+(index+1);};"
        + "window.__aurixoseVirtualArrow={next:()=>move(1),previous:()=>move(-1),refresh:()=>move(0),"
        + "focus:()=>{if(!last||!last.isConnected)return 'no-selection';try{last.focus({preventScroll:true});}catch(e){last.focus();}place();return 'focused';},"
        + "clear:()=>{if(last)last.classList.remove('__aurixose_arrow_target');last=null;cursor.style.display='none';return 'cleared';}};"
        + "addEventListener('scroll',place,true);addEventListener('resize',place);return 'ready';"
        + "})();";

    public static final String NEXT_JS =
        "(function(){return window.__aurixoseVirtualArrow?window.__aurixoseVirtualArrow.next():'not-ready';})()";
    public static final String PREVIOUS_JS =
        "(function(){return window.__aurixoseVirtualArrow?window.__aurixoseVirtualArrow.previous():'not-ready';})()";
    public static final String FOCUS_JS =
        "(function(){return window.__aurixoseVirtualArrow?window.__aurixoseVirtualArrow.focus():'not-ready';})()";
}
