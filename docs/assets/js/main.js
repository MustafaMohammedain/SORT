'use strict';
const el=id=>document.getElementById(id);
const all=s=>Array.from(document.querySelectorAll(s));
let dataset='parcels',method='zigzag',source=false,format='steps',group=0,focusId=null,copyTimer;
const P=()=>dataset==='parcels',S=()=>dataset==='sheets',R=()=>dataset==='survey';
const entry=()=>DATA.layers[dataset][method];
const choices=()=>P()?['BLK1','BLK2','BLK3']:R()?['STN 01–12','STN 13–24','STN 25–36']:['All sheets'];
const extent=r=>P()?Number(r.block.slice(-1))-1:R()?Math.floor((Number(r.station_tag.slice(-2))-1)/12):0;
const visibleRows=()=>entry().rows.filter(r=>extent(r)===group);
const code=t=>'<code>'+t+'</code>';
const esc=t=>String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const fmt=t=>esc(t).replace(/("(?:\\.|[^"\\])*"|'[^']*'|#[^\n]*|\b(?:True|False|true|false|if|import|raise|from|[0-9]+(?:\.[0-9]+)?)\b)/g,m=>'<span class="'+(m[0]==='#'?'cm':/["']/.test(m[0])?'str':'kw')+'">'+m+'</span>');
function draw(){
 const rows=visibleRows(),isRoad=R(),isParcel=P(),isSheet=S();
 const H=isSheet?476:322,W=640;
 const coords=rows.flatMap(r=>r.ring||[r.p]),xs=coords.map(v=>v[0]),ys=coords.map(v=>v[1]);
 const xmin=Math.min(...xs),ymin=Math.min(...ys),xmax=Math.max(...xs),ymax=Math.max(...ys);
 const k=Math.min((W-(isRoad?92:94))/(xmax-xmin),(H-(isSheet?66:72))/(ymax-ymin));
 const xy=([x,y])=>[+(W/2+(x-(xmin+xmax)/2)*k).toFixed(2),+(H/2-3-(y-(ymin+ymax)/2)*k).toFixed(2)];
 const points=rows.map(r=>xy(r.p));
 const path=a=>a.map(p=>p.join(',')).join(' ');
 const c='var(--accent)',ink='#0f1722',muted='var(--sub)',red='var(--red)';
 const t=(x,y,val,size,color=ink,anchor='middle',weight=550)=>'<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'" fill="'+color+'" font-size="'+size+'" font-weight="'+weight+'">'+val+'</text>';
 const seg=(x,y,u,v,color,width,dash='')=>'<line x1="'+x+'" y1="'+y+'" x2="'+u+'" y2="'+v+'" stroke="'+color+'" stroke-width="'+width+'" stroke-dasharray="'+dash+'"/>';
 let out='<title>'+dataset+' • '+(source?'input feature IDs':method)+'</title>';
 if(isRoad){
   const pointsRoad=path(DATA.road.map(xy));
   out+='<polyline points="'+pointsRoad+'" fill="none" stroke="var(--silver)" stroke-width="12" stroke-linejoin="round"/><polyline points="'+pointsRoad+'" fill="none" stroke="white" stroke-dasharray="7 6" stroke-width="1.8"/>';
 }
 if(!isRoad) rows.forEach((r,i)=>{
   const coords=path(r.ring.map(xy));
   out+='<polygon points="'+coords+'" fill="'+(source?'var(--shade)':(i===0?'var(--pale)':i===rows.length-1?'var(--shade)':i%2?'var(--face)':'var(--shade)'))+'" stroke="'+(source?'var(--silver)':i===0?'var(--accent)':'var(--silver)')+'" stroke-width="'+(isSheet?1.25:1.8)+'" stroke-linejoin="round"/>';
 });
 if(!source) for(let i=1;i<points.length;i++){
   const [x,y]=points[i-1],[u,v]=points[i];
   const jump=method==='reading'&&i%(isSheet?8:4)===0;
   const color=jump?'var(--accent)':c;
   const angle=180*Math.atan2(v-y,u-x)/Math.PI;
   const width=isSheet?2:isRoad?2.4:3;
   if(!jump)out+=seg(x,y,u,v,'#ffffff',width+3);
   out+=seg(x,y,u,v,color,width,jump?'7 6':'');
   const factor=isSheet ? 0.61 : isRoad ? 0.71 : 1;
   out+='<path transform="translate('+((x+u)/2)+' '+((y+v)/2)+') rotate('+angle+') scale('+factor+')" d="M-6 -6 L7 0 L-6 6 L-3 0Z" fill="'+color+'"/>';
 }
 rows.forEach((r,i)=>{
    const [x,y]=points[i];
    const radius=isParcel?20:isSheet?13.3:16;
    const value=source?r.id:isParcel?r.val.slice(-2):isSheet?r.val.slice(1):r.val;
    const isFirst=!source&&(isParcel?i===0:entry().rows[0].id===r.id),isLast=!source&&(isParcel?i===rows.length-1:entry().rows.at(-1).id===r.id);
    const aria='Feature '+r.id+', '+r.val+(isRoad?', '+r.chainage.toFixed(2)+' metres':'');
    out+='<g role="button" tabindex="0" class="hit" data-id="'+r.id+'" aria-label="'+aria+'"><title>'+aria+'</title>';
    if(r.ring)out+='<polygon class="edge" points="'+path(r.ring.map(xy))+'" fill="transparent" stroke="none"/>';
    out+='<circle class="halo" cx="'+x+'" cy="'+y+'" r="'+(radius+3)+'" fill="none" stroke="none" stroke-width="1.5"/>';
    const fill=source?'#384452':isFirst?'#c50f22':isLast?'#384452':ink;
    if(isLast)out+='<rect class="node" x="'+(x-radius)+'" y="'+(y-radius)+'" height="'+(2*radius)+'" width="'+(2*radius)+'" rx="5" fill="'+fill+'" stroke="white" stroke-width="2.2"/>';
    else out+='<circle class="node" cx="'+x+'" cy="'+y+'" r="'+radius+'" fill="'+fill+'" stroke="white" stroke-width="2.3"/>';
    out+='<text class="nodeText" x="'+x+'" y="'+(y+(isParcel?6:isSheet?4.4:5.2))+'" text-anchor="middle" font-size="'+(isParcel?17:isSheet?12.2:14.5)+'" font-weight="600" fill="white">'+value+'</text></g>';
 });
 const scaleMetres=isSheet?200:100, len=k*scaleMetres;
 out+='<g pointer-events="none">'+t(26,22,'N',13,'var(--ink)')+'<path d="M26 28L34 51L26 45L18 51Z" fill="var(--ink)"/><path d="M26 32L26 44L20 48Z" fill="var(--surface)"/>';
 out+='<path d="M18 '+(H-22)+' v5 h'+len+' v-5" fill="none" stroke="'+muted+'" stroke-width="2"/>'+t(len+27,H-13,scaleMetres+' m',12,muted,'start');
 out+=t(622,H-13,'EPSG:32640',12,muted,'end')+'</g>';
 const svg=el('drawing'); svg.dataset.layer=dataset;
 svg.setAttribute('viewBox','0 0 640 '+H);svg.innerHTML=out;
 all('#drawing .hit').forEach(g=>{
   const set=()=>selectRow(+g.dataset.id,true);
   g.onclick=set;g.onfocus=set;g.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();set()}};
 });
 let cap=source?'The map shows source IDs. The table below keeps the last selected order.':
 isParcel?(method==='zigzag'?'<b>Follow 04 → 05.</b> The second row runs right to left.':'<b>Follow 04 → 05.</b> Each row starts on the left.')+' Change blocks to see numbering restart.':
 isSheet?(method==='zigzag'?'<b>Follow 08 → 09.</b> The second row turns back along the 25° grid.':'<b>Follow 08 → 09.</b> Return to the left edge of the 25° grid for each row.'):
 '<b>12 of 36 survey points.</b> The grey line is the road. Arrows show '+(method==='forward'?'increasing':'decreasing')+' chainage.';
 el('caption').innerHTML=cap;
}
function selectRow(id,scroll=false){
 const r=entry().rows.find(x=>x.id===id);
 if(!r)return;
 if(extent(r)!==group){group=extent(r);el('choose').value=group;draw()}
 focusId=r.id;
 el('detail').textContent='FID '+r.id+' → '+r.val+(R()?' · '+r.chainage.toFixed(1)+' m':'');
 all('#drawing .hit').forEach(g=>{g.classList.toggle('mark',+g.dataset.id===id);g.setAttribute('aria-pressed',+g.dataset.id===id)});
 all('#tbl tbody tr').forEach(tr=>{
   let selected=+tr.dataset.id===id;tr.classList.toggle('selected',selected);tr.setAttribute('aria-selected',selected);
   if(scroll&&selected){
     const b=el('tbl'),box=b.getBoundingClientRect(),at=tr.getBoundingClientRect();
     if(at.top<box.top+43||at.bottom>box.bottom)b.scrollTop+=at.top-box.top-b.clientHeight*.45;
   }
 });
}
function table(){
 const rows=entry().rows;
 let fields=P()?['orig_fid','name','block','parcel_id']:S()?['orig_fid','sheet_code','sheet_no']:['orig_fid','station_tag','chainage (m)','station'];
 el('numrows').textContent=rows.length+' features';
 el('tbl').innerHTML='<table><thead><tr>'+fields.map(f=>'<th scope="col">'+f+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>{
  const cells=P()?[r.id,r.name,r.block,r.val]:S()?[r.id,r.sheet_code,r.val]:[r.id,r.station_tag,r.chainage.toFixed(2),r.val];
  return '<tr data-id="'+r.id+'">'+cells.map((s,i)=>'<td>'+(i===0?'<button aria-label="Show feature '+r.id+' on the map" style="padding:0;text-decoration:underline;text-underline-offset:3px">'+s+'</button>':esc(s))+'</td>').join('')+'</tr>'
 }).join('')+'</tbody></table>';
 el('tbl').scrollTop=0;
 all('#tbl tbody tr').forEach(tr=>tr.onclick=()=>{selectRow(+tr.dataset.id);if(el('explore').getBoundingClientRect().bottom<90)el('explore').scrollIntoView({block:'center'})});
 el('tblnote').innerHTML='Select a row or map feature to match its original ID to its new number. '+(R()?'Chainage is rounded to two decimals here.':'The field <code>orig_fid</code> preserves the source ID.');
}
function copyText(){
 const text=entry()[format];
 const fallback=()=>{let range=document.createRange();range.selectNodeContents(el('snippet'));const sel=window.getSelection();sel.removeAllRanges();sel.addRange(range);let ok=false;try{ok=document.execCommand('copy')}catch{}if(ok)sel.removeAllRanges();return ok};
 const show=ok=>{el('copy').querySelector('span').textContent=ok?'Copied':'Select & copy';clearTimeout(copyTimer);copyTimer=setTimeout(()=>el('copy').querySelector('span').textContent='Copy',2200)};
 if(navigator.clipboard?.writeText)navigator.clipboard.writeText(text).then(()=>show(true),()=>show(fallback()));else show(fallback());
}
function details(){
 const e=entry(),zz=method==='zigzag',asc=method==='forward';
 const layer=code(e.layer),pack=code('sort_demo_pack.gpkg'),road=code('road_corridor');
 const titles=P()?['01   /   Cadastral mapping','Number parcels by block','Start at the top left of each block. Give all eight parcels a two-digit number and keep the block name in the ID.']:S()?['02   /   Map production','Number a rotated sheet grid','Follow the rows of the 25° grid. The first sheet is at the upper left of the grid in its own orientation.']:['03   /   Corridor surveys','Order survey points by chainage','Project each point onto the reference line and measure from its start. Use signed offset to break a tie.'];
 ['caseTag','headline','overview'].forEach((id,i)=>el(id).textContent=titles[i]);
 const how=zz?'Turn on':'Turn off';
 let steps=['Open '+pack+' and add '+layer+(R()?' and '+road:'')+'. In <b>Vector → SORT</b>, choose '+layer+' as the input.'];
 if(P())steps.push('Select <b>Grid</b> for reading order. Use <b>Point on surface</b>, <b>Rows</b> and <b>Top-left</b>. '+how+' <b>Serpentine</b>.','Group by '+code('block')+'. Enable <b>Restart numbering in each group</b>. Set the order field to '+code('parcel_id')+' and the ID template to '+code('{@block}-P{n:02d}')+'.');
 else if(S())steps.push('Select <b>Grid</b> for reading order. Set <b>Bands</b> to <b>Rows</b>, start at <b>Top-left</b> and use a grid rotation of <b>25° counter-clockwise</b>.',''+how+' <b>Serpentine</b>. Leave grouping off. Set the order field to '+code('sheet_no')+' and use '+code('S{n:02d}')+' as the ID template.');
 else steps.push('Choose <b>Advanced</b>. Set level 1 to <b>Chainage along a line</b> in <b>'+(asc?'ascending':'descending')+'</b> order. Set level 2 to <b>Offset from a line (signed)</b> in ascending order. Use '+road+' for both levels.','Use '+code('station')+' for the order field. Turn on <b>Also write level-1 value to</b> and enter '+code('chainage')+'. The sample CRS uses metres.');
 steps.push('Click <b>Preview on map</b>. Clear <b>Write the order to this layer</b>, choose <b>Create a new sorted layer</b> and click <b>Run</b>.');
 el('steps').innerHTML=steps.map(s=>'<li><div>'+s+'</div></li>').join('');
 el('check').innerHTML='<b>Check the result.</b> '+(P()?'You should see 24 unique IDs. After '+code('BLK1-P08')+' comes '+code('BLK2-P01')+'.':S()?'You should see 48 IDs, from '+code('S01')+' to '+code('S48')+'. Sheet '+code('S09')+' corresponds to '+code(e.rows[8].sheet_code)+'.':'You should see 36 stations. Station 1 is '+code(e.rows[0].station_tag)+' at '+e.rows[0].chainage.toFixed(2)+' m.');
 el('pathmore').hidden=!P();el('extra').innerHTML=fmt(e.path);
 const isSteps=format==='steps';
 el('steps').hidden=!isSteps;
 el('export').textContent=format==='code'?'Save .py':'Save .json';
 ['runTip','copy','snippet','export'].forEach(id=>el(id).hidden=isSteps);
 el('copy').querySelector('span').textContent='Copy';
 el('runTip').innerHTML='Load '+layer+(R()?' and '+road:'')+' from '+pack+' with the names shown. '+(format==='spec'?'Open <b>Processing Toolbox → SORT → Sort features (multi-level)</b>. Choose '+layer+' and paste this into <b>SORT specification (JSON)</b>. Run to a temporary layer.':'With SORT enabled, paste this into the <b>QGIS Python Console editor</b> and run it. It adds a temporary result layer.');
 el('snippet').innerHTML=isSteps?'':fmt(e[format]);el('snippet').scrollTop=0;
 all('[data-f]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.f===format));
}
function render(reset=true){
 if(reset){
   el('choose').innerHTML=choices().map((s,i)=>'<option value="'+i+'">'+s+'</option>').join('');
   el('choose').hidden=S();el('choose').value=group;
   const modes=R()?[['source','Input IDs'],['forward','Ascending'],['reverse','Descending']]:[['source','Input IDs'],['reading','Reading'],['zigzag','Zigzag']];
   el('modes').innerHTML=modes.map(([id,title])=>'<button data-m="'+id+'">'+title+'</button>').join('');
   all('[data-m]').forEach(b=>b.onclick=()=>{source=b.dataset.m==='source';if(!source)method=b.dataset.m;render(false)});
 }
 all('[data-m]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.m===(source?'source':method)));
 all('[data-d]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.d===dataset));
 draw();table();details();
 const list=visibleRows(),r=list.find(r=>r.id===focusId)||list[0];selectRow(r.id,true);
}
el('choose').onchange=()=>{group=+el('choose').value;draw();selectRow(visibleRows()[0].id,true)};
all('[data-d]').forEach(b=>b.onclick=()=>{dataset=b.dataset.d;source=false;group=0;focusId=null;method=R()?'forward':'zigzag';el('pathmore').open=false;render()});
all('[data-f]').forEach(b=>b.onclick=()=>{format=b.dataset.f;details()});
el('copy').onclick=copyText;el('installApp').onclick=()=>el('installer').showModal();el('close').onclick=()=>el('installer').close();
function syncTheme(){
  const root=document.documentElement;
  all('#theme button').forEach(b=>{
    b.setAttribute('aria-pressed',String(root.dataset.theme===b.value));
    b.onclick=()=>{
      root.dataset.theme=b.value;
      try{localStorage.setItem('sort-docs-theme',b.value)}catch{}
      syncTheme();
    };
  });
}
syncTheme();
render();

// Spatial examples are computed with SORT Core. Only the drawing is done here.
function showMethod(index){
  const [title,points,description]=orders[index];
  const svg=el('orderView');
  el('orderCaption').textContent=description;
  el('modeName').textContent=title;
  all('[data-order]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.order===index)));
  let html='<title>'+title+' sequence. '+description+'</title>';
  if(index===6)html+='<path d="M169 145h14M176 138v14" stroke="var(--sub)" stroke-width="1.8"/>';
  for(let j=1;j<points.length;j++){
    const [x,y]=points[j-1], [u,v]=points[j];
    const skip=(index===0&&j%4===0)||(index===4&&Math.hypot(u-x,v-y)>80);
    html+='<path d="M'+x+' '+y+'L'+u+' '+v+'" fill="none" stroke="var(--accent)" stroke-width="2.6" '+(skip?'stroke-dasharray="6 5"':'')+'/>';
    html+='<path transform="translate('+((x+u)*.5)+' '+((y+v)*.5)+') rotate('+Math.atan2(v-y,u-x)*180/Math.PI+')" d="M-4 -4 L5 0 L-4 4 L-2 0Z" fill="var(--accent)"/>';
  }
  points.forEach(([x,y],j)=>{
    html+='<g transform="translate('+x+' '+y+')">'+(j===15?'<rect width="27" height="27" x="-13.5" y="-13.5" rx="4" fill="#384452"':'<circle r="13.5" fill="'+(j===0?'#c50f22':'#0f1722')+'"')+' stroke="white" stroke-width="1.6"/><text x="0" y="4" fill="white" font-family="Geist,monospace" font-size="11.5" font-weight="600" text-anchor="middle">'+String(j+1).padStart(2,'0')+'</text></g>';
  });
  svg.innerHTML=html;
}
el('methodBtns').innerHTML=orders.map(([title],i)=>'<button type="button" data-order="'+i+'">'+title+'</button>').join('');
all('[data-order]').forEach(b=>b.onclick=()=>showMethod(+b.dataset.order));
showMethod(1);

// Search and bookmark the reference without changing older GitHub Pages links.
const topics=all('.topic'),chapters=all('.chapter'),query=el('filter');
let beforeSearch=null;
function filterTopics(){
  const words=query.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  if(words.length&&!beforeSearch)beforeSearch=topics.map(d=>d.open);
  let count=0;
  topics.forEach((item,i)=>{
    const content=(item.id+' '+item.textContent).toLowerCase();
    item.hidden=!words.every(w=>content.includes(w));
    if(!item.hidden)count++;
    if(words.length)item.open=!item.hidden;
    else if(beforeSearch)item.open=beforeSearch[i];
  });
  if(!words.length)beforeSearch=null;
  chapters.forEach(ch=>{
    ch.hidden=Array.from(ch.querySelectorAll('.topic')).every(topic=>topic.hidden);
    const link=document.querySelector('.contents a[href="#'+ch.id+'"]');
    if(link)link.hidden=ch.hidden;
  });
  el('matches').textContent=words.length?(count===0?'No matching topics. Try “grid”, “raster” or “rank”.':count+' matching topic'+(count===1?'':'s')):'';
}
query.addEventListener('input',filterTopics);
function visitAnchor(){
  const key=location.hash.slice(1);
  if(!key)return;
  const target=el(key);
  if(!target)return;
  if(target.matches('.chapter,.topic')){
    if(query.value){query.value='';filterTopics()}
    if(target.matches('.topic'))target.open=true;
    const chapter=target.closest('.chapter');
    all('.contents a').forEach(link=>{if(link.hash==='#'+chapter.id)link.setAttribute('aria-current','location');else link.removeAttribute('aria-current')});
    requestAnimationFrame(()=>target.scrollIntoView({block:'start'}));
  }
}
window.addEventListener('hashchange',visitAnchor);
all('a[href^="#"]').forEach(a=>a.addEventListener('click',()=>{
  if(a.hash===location.hash)visitAnchor();
  if(el('installer').open)el('installer').close();
}));
all('[data-run]').forEach(b=>b.onclick=()=>{
  const [kind,output]=b.dataset.run.split(':');
  document.querySelector('[data-d="'+kind+'"]').click();
  document.querySelector('[data-f="'+(output||'steps')+'"]').click();
  location.hash=output?'example':'start';
  el(output?'example':'start').scrollIntoView();
});
el('export').onclick=()=>{
  const type=format==='code'?'py':'json';
  const url=URL.createObjectURL(new Blob([entry()[format]],{type:type==='py'?'text/plain;charset=utf-8':'application/json'}));
  const a=document.createElement('a');
  a.href=url;a.download=entry().layer+'_'+method+'.'+type;
  document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),4000);
};
el('extraCopy').onclick=async()=>{
  const btn=el('extraCopy');
  try{await navigator.clipboard.writeText(entry().path);btn.textContent='Copied'}
  catch{const r=document.createRange();r.selectNodeContents(el('extra'));const sel=window.getSelection();sel.removeAllRanges();sel.addRange(r);btn.textContent='Selected · Copy now'}
  setTimeout(()=>btn.textContent='Copy path script',2600);
};
if('IntersectionObserver' in window){
  const spy=new IntersectionObserver(items=>{
    for(const item of items)if(item.isIntersecting){
      all('.contents a').forEach(link=>{if(link.hash==='#'+item.target.id)link.setAttribute('aria-current','location');else link.removeAttribute('aria-current')});
    }
  },{rootMargin:'-10% 0px -72% 0px'});
  chapters.forEach(ch=>spy.observe(ch));
}
let printOpen=[];
window.addEventListener('beforeprint',()=>{printOpen=topics.map(d=>d.open);topics.forEach(d=>d.open=true)});
window.addEventListener('afterprint',()=>{topics.forEach((d,i)=>d.open=Boolean(printOpen[i]))});
visitAnchor();
