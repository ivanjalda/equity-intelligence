// PROPUESTA exit-intent de Equity Intrinsic: una vez por sesión, solo escritorio, cierra con Esc, sin cupones.
(function(){
  if (sessionStorage.getItem('exitShown') || matchMedia('(pointer:coarse)').matches) return;
  document.addEventListener('mouseout', function(e){
    if (e.relatedTarget || e.clientY > 10) return;
    sessionStorage.setItem('exitShown','1');
    var d=document.createElement('div'); d.setAttribute('role','dialog'); d.setAttribute('aria-modal','true'); d.setAttribute('aria-label',"Analiza gratis el valor intr\u00ednseco");
    d.style.cssText='position:fixed;inset:0;background:rgba(0,0,0,.6);display:flex;align-items:center;justify-content:center;z-index:9999';
    d.innerHTML='<div style="background:#fff;color:#111;padding:24px;border-radius:12px;width:min(92vw,420px)"><p><strong>Analiza gratis el valor intrínseco</strong></p><p><a href="/index.html#planes">Analiza gratis el valor intrínseco</a></p><button type="button" id="exitX">Cerrar</button></div>';
    document.body.appendChild(d); document.getElementById('exitX').onclick=function(){d.remove()};
    document.addEventListener('keydown', function(k){ if(k.key==='Escape') d.remove() });
  });
})();
