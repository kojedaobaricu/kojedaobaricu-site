(function(){
  var lang=document.body.getAttribute('data-lang')||'sr';
  var KEY='kdb-cur';
  var def=lang==='sr'?'RSD':'EUR';
  var cur=def;try{cur=localStorage.getItem(KEY)||def}catch(e){}
  function num(x,dec){return new Intl.NumberFormat(lang==='sr'?'sr-Latn-RS':'en-GB',{minimumFractionDigits:dec,maximumFractionDigits:dec}).format(x)}
  function fmt(x,c,compact){
    if(compact&&Math.abs(x)>=1e6){var big=Math.abs(x)>=1e9,v=x/(big?1e9:1e6),u=big?(lang==='sr'?'mlrd.':'bn'):(lang==='sr'?'mil.':'m'),n=num(v,v<10?2:1);
      return lang==='sr'?n+' '+u+' '+c:c+' '+n+u}
    var s=num(Math.round(x),0);return lang==='sr'?s+' '+c:c+' '+s}
  function apply(){
    document.querySelectorAll('.m').forEach(function(el){var v=parseFloat(el.getAttribute('data-'+cur.toLowerCase()));
      if(!isNaN(v))el.textContent=el.classList.contains('b')?num(Math.round(v),0):fmt(v,cur,el.classList.contains('c'))});
    document.querySelectorAll('.curlbl').forEach(function(el){el.textContent='('+cur+')'});
    document.querySelectorAll('.curtag').forEach(function(el){el.textContent=cur});
  }
  var sel=document.getElementById('cur');
  if(sel){sel.value=cur;sel.addEventListener('change',function(){cur=sel.value;try{localStorage.setItem(KEY,cur)}catch(e){}apply()})}
  apply();
  // records filter
  var tbl=document.getElementById('records');
  if(tbl){
    var rows=[].slice.call(tbl.tBodies[0].rows),q=document.getElementById('q'),cnt=document.getElementById('count'),sort=document.getElementById('sort');
    var sels=[].slice.call(document.querySelectorAll('[data-filter]'));
    var params=new URLSearchParams(location.search);
    if(params.get('q'))q.value=params.get('q');
    sels.forEach(function(s){var p=params.get(s.getAttribute('data-filter'));if(p)s.value=p});
    function run(){
      var terms=q.value.toLowerCase().trim().split(/\s+/).filter(Boolean),n=0;
      rows.forEach(function(r){var ok=terms.every(function(t){return r.getAttribute('data-q').indexOf(t)>=0});
        sels.forEach(function(s){if(s.value&&r.getAttribute('data-'+s.getAttribute('data-filter'))!==s.value)ok=false});
        if(r.classList.contains('cf-hide'))ok=false;r.hidden=!ok;if(ok)n++});
      cnt.textContent=cnt.getAttribute('data-shown')+' '+n+' '+cnt.getAttribute('data-of')+' '+rows.length;
    }
    function order(){var k=sort.value,b=tbl.tBodies[0];
      rows.sort(function(a,c){return k==='v'?parseFloat(c.getAttribute('data-v'))-parseFloat(a.getAttribute('data-v')):c.getAttribute('data-date').localeCompare(a.getAttribute('data-date'))});
      rows.forEach(function(r){b.appendChild(r)})}
    window.kdbRefilter=run;q.addEventListener('input',run);sels.forEach(function(s){s.addEventListener('change',run)});sort.addEventListener('change',order);run();
  }
  // tabs
  var tabs=[].slice.call(document.querySelectorAll('[data-tab]'));
  tabs.forEach(function(b){b.addEventListener('click',function(){
    tabs.forEach(function(x){x.setAttribute('aria-selected',x===b?'true':'false')});
    document.querySelectorAll('[data-panel]').forEach(function(p){p.hidden=p.getAttribute('data-panel')!==b.getAttribute('data-tab')});
  })});
  // sortable + searchable columns on every table
  var L=lang==='sr'?{sort:'Sortiraj',find:'Pretraži kolonu',ph:'Upišite reč ili frazu',clear:'Obriši'}:{sort:'Sort',find:'Search this column',ph:'Type a word or phrase',clear:'Clear'};
  function fold(x){return (x||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'dj')}
  var coll=new Intl.Collator(lang==='sr'?'sr-Latn':'en',{sensitivity:'base',numeric:true});
  function key(td){if(!td)return '';var d=td.getAttribute('data-sort');if(d!==null)return d;
    var m=td.querySelector('.m[data-eur]');if(m)return m.getAttribute('data-eur');
    if(td.querySelector('.na'))return '';return td.textContent.trim()}
  function isNum(v){return v!==''&&!isNaN(parseFloat(v))&&/^-?[\d.,\s]+$/.test(v)}
  function toNum(v){return parseFloat(String(v).replace(/[\s,]/g,''))}
  var pop=null;
  function closePop(){if(pop){pop.remove();pop=null}}
  document.addEventListener('click',function(e){if(pop&&!pop.contains(e.target)&&!e.target.closest('.colfind'))closePop()});
  document.addEventListener('keydown',function(e){if(e.key==='Escape')closePop()});function place(){if(!pop)return;var rc=pop._th.getBoundingClientRect(),w=Math.min(300,window.innerWidth-16);pop.style.width=w+'px';pop.style.top=(rc.bottom+4)+'px';pop.style.left=Math.max(8,Math.min(rc.left,window.innerWidth-w-8))+'px'}window.addEventListener('scroll',place,{passive:true});window.addEventListener('resize',place);
  [].slice.call(document.querySelectorAll('main table')).forEach(function(tb){
    if(!tb.tHead||!tb.tBodies[0]||tb.tBodies[0].rows.length<2)return;
    var body=tb.tBodies[0],ths=[].slice.call(tb.tHead.rows[0].cells),filters={};
    function rows(){return [].slice.call(body.rows)}
    function refilter(){
      rows().forEach(function(r){var ok=true;for(var i in filters){var f=filters[i];if(f&&fold(r.cells[i]?r.cells[i].textContent:'').indexOf(f)<0)ok=false}
        r.classList.toggle('cf-hide',!ok)});
      if(tb.id==='records'&&window.kdbRefilter)window.kdbRefilter();
    }
    ths.forEach(function(th,i){
      var label=th.textContent.trim();if(!label)return;
      var kids=[].slice.call(th.childNodes);th.textContent='';th.classList.add('sortable');
      var wrap=document.createElement('span');wrap.className='thw';
      var b=document.createElement('button');b.type='button';b.className='colsort';b.title=L.sort+': '+label;
      b.innerHTML='<span class="lbl"></span><span class="arr" aria-hidden="true"></span>';kids.forEach(function(k){b.querySelector('.lbl').appendChild(k)});
      var fb=document.createElement('button');fb.type='button';fb.className='colfind';fb.title=L.find+': '+label;fb.setAttribute('aria-label',L.find+': '+label);
      fb.innerHTML='<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><circle cx="6.5" cy="6.5" r="4.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M10 10l4 4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
      wrap.appendChild(b);wrap.appendChild(fb);th.appendChild(wrap);
      b.addEventListener('click',function(){
        var vals=rows().map(function(r){return key(r.cells[i])}).filter(function(v){return v!==''});
        var num=vals.length&&vals.every(isNum),date=!num&&vals.length&&vals.every(function(v){return /^\d{4}-\d{2}-\d{2}/.test(v)});
        var cur=th.getAttribute('aria-sort');
        var dir=cur?(cur==='ascending'?'descending':'ascending'):((num||date)?'descending':'ascending');
        ths.forEach(function(x){x.removeAttribute('aria-sort')});th.setAttribute('aria-sort',dir);
        var s=dir==='ascending'?1:-1;
        rows().sort(function(a,c){var x=key(a.cells[i]),y=key(c.cells[i]);
          if(x===''&&y==='')return 0;if(x==='')return 1;if(y==='')return -1;
          if(num)return s*(toNum(x)-toNum(y));if(date)return s*x.localeCompare(y);return s*coll.compare(x,y)})
          .forEach(function(r){body.appendChild(r)});
      });
      fb.addEventListener('click',function(e){
        e.stopPropagation();var open=pop&&pop._th===th;closePop();if(open)return;
        pop=document.createElement('div');pop.className='colpop';pop.setAttribute('data-col',i);
        pop.innerHTML='<label><span></span><input type="search"></label><button type="button"></button>';
        pop.querySelector('span').textContent=L.find+': '+label;
        var inp=pop.querySelector('input');inp.placeholder=L.ph;inp.value=th.getAttribute('data-f')||'';
        var cl=pop.querySelector('button');cl.textContent=L.clear;
        function set(v){th.setAttribute('data-f',v);filters[i]=fold(v.trim());th.classList.toggle('filtered',!!v.trim());refilter();if(v.trim())tb.dispatchEvent(new Event('kdb-filter'))}
        inp.addEventListener('input',function(){set(inp.value)});
        cl.addEventListener('click',function(){inp.value='';set('');closePop()});
        inp.addEventListener('keydown',function(e){if(e.key==='Enter')closePop()});
        pop._th=th;document.body.appendChild(pop);place();inp.focus();
      });
    });
  });
  // count-up and draw animations on the home page
  var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function ease(p){return 1-Math.pow(1-p,3)}
  function animate(card){
    var D=1600,t0=null;
    var ms=[].slice.call(card.querySelectorAll('.m')),cs=[].slice.call(card.querySelectorAll('.cnt[data-to]')),rs=[].slice.call(card.querySelectorAll('rect.reveal'));
    function frame(ts){if(t0===null)t0=ts;var p=Math.min(1,(ts-t0)/D),e=ease(p);
      ms.forEach(function(el){var v=parseFloat(el.getAttribute('data-'+cur.toLowerCase()));if(isNaN(v))return;var x=v*e;
        el.textContent=el.classList.contains('b')?num(Math.round(x),0):fmt(x,cur,el.classList.contains('c'))});
      cs.forEach(function(el){el.textContent=num(Math.round(parseFloat(el.getAttribute('data-to'))*e),0)+(el.getAttribute('data-suffix')||'')});
      rs.forEach(function(r){r.setAttribute('width',(300*p).toFixed(1))});
      if(p<1)requestAnimationFrame(frame);else apply();}
    requestAnimationFrame(frame);
  }
  var cards=[].slice.call(document.querySelectorAll('.anim'));
  cards.forEach(function(c){var b=c.querySelector('.replay');if(b)b.addEventListener('click',function(){animate(c)})});
  if(!reduce&&cards.length){
    if('IntersectionObserver' in window){var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){io.unobserve(e.target);animate(e.target)}})},{threshold:.3});cards.forEach(function(c){io.observe(c)})}
    else cards.forEach(animate);
  }
})();
// See more / See less under long tables
(function(){[].forEach.call(document.querySelectorAll('.seemore'),function(b){
  var wrap=b.parentNode.previousElementSibling,tb=wrap&&wrap.querySelector('table');if(!tb)return;
  b.addEventListener('click',function(){var c=tb.classList.toggle('collapsed');b.textContent=b.getAttribute(c?'data-more':'data-less');
    if(c)wrap.scrollIntoView({block:'nearest'})});
  tb.addEventListener('kdb-filter',function(){tb.classList.remove('collapsed');b.textContent=b.getAttribute('data-less')});
})})();
// filters above a single table (Top donors)
(function(){[].forEach.call(document.querySelectorAll('form.tfilter'),function(f){
  var wrap=f.nextElementSibling,tb=wrap&&wrap.querySelector('table');if(!tb)return;
  var sels=[].slice.call(f.querySelectorAll('select[data-filter]'));
  function run(){var any=false;sels.forEach(function(s){if(s.value)any=true});
    [].forEach.call(tb.tBodies[0].rows,function(r){var ok=true;sels.forEach(function(s){if(s.value&&r.getAttribute('data-'+s.getAttribute('data-filter'))!==s.value)ok=false});r.hidden=!ok});
    if(any)tb.dispatchEvent(new Event('kdb-filter'))}
  sels.forEach(function(s){s.addEventListener('change',run)});
})})();
