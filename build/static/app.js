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
      if(!isNaN(v))el.textContent=fmt(v,cur,el.classList.contains('c'))});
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
        r.hidden=!ok;if(ok)n++});
      cnt.textContent=cnt.getAttribute('data-shown')+' '+n+' '+cnt.getAttribute('data-of')+' '+rows.length;
    }
    function order(){var k=sort.value,b=tbl.tBodies[0];
      rows.sort(function(a,c){return k==='v'?parseFloat(c.getAttribute('data-v'))-parseFloat(a.getAttribute('data-v')):c.getAttribute('data-date').localeCompare(a.getAttribute('data-date'))});
      rows.forEach(function(r){b.appendChild(r)})}
    q.addEventListener('input',run);sels.forEach(function(s){s.addEventListener('change',run)});sort.addEventListener('change',order);run();
  }
  // tabs
  var tabs=[].slice.call(document.querySelectorAll('[data-tab]'));
  tabs.forEach(function(b){b.addEventListener('click',function(){
    tabs.forEach(function(x){x.setAttribute('aria-selected',x===b?'true':'false')});
    document.querySelectorAll('[data-panel]').forEach(function(p){p.hidden=p.getAttribute('data-panel')!==b.getAttribute('data-tab')});
  })});
})();
