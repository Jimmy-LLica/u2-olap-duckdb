const money = cents => new Intl.NumberFormat('es-PE', {style:'currency',currency:'PEN'}).format(cents / 100);
const number = value => new Intl.NumberFormat('es-PE').format(value);
const el = (tag, text, cls) => { const node = document.createElement(tag); if (text !== undefined) node.textContent = text; if(cls) node.className=cls; return node; };
const sum = (rows,key) => rows.reduce((total,row)=>total+Number(row[key]),0);
function table(target, rows, columns) {
  target.replaceChildren(); const t=el('table'),head=el('thead'),tr=el('tr');
  for(const [key,label] of columns) tr.append(el('th',label));
  head.append(tr);t.append(head);const body=el('tbody');
  for(const row of rows) { const line=el('tr'); for(const [key] of columns) {
    let value=row[key]; if(key==='revenue_cents') value=money(value); else if(key==='growth_pct') value=value===null?'—':`${value}%`;
    line.append(el('td',value===null?'TOTAL':String(value)));
  } body.append(line); } t.append(body);target.append(t);
}
async function init(){
  const response = await fetch('data.json'); if(!response.ok) throw new Error(`HTTP ${response.status}`);
  const data=await response.json(), olap=Array.isArray(data.cube);
  const source=olap?data.cube.filter(row=>row.grouping_level===0):data.groups;
  const region=document.querySelector('#region'),category=document.querySelector('#category');
  for(const [select,key] of [[region,'region'],[category,'category']]){
    for(const value of [...new Set(source.map(row=>row[key]))].sort()){
      const option=el('option',value);option.value=value;select.append(option);
    }
  }
  document.querySelector('#updated').textContent=`Generado: ${new Date(data.generated_at).toLocaleString('es-PE')} · Dataset sintético de 2025`;
  if(!olap){
    document.querySelector('#quality').textContent=`${data.valid_rows} válidos · ${data.rejected_rows} rechazados · ${data.input_rows} recibidos · snapshot ${data.snapshot}`;
    const details=document.querySelector('#rejections');
    details.textContent=data.rejected.length?JSON.stringify(data.rejected,null,2):'No se rechazaron registros en este lote.';
  }else{
    table(document.querySelector('#growth-table'),data.growth,[['month','Mes'],['revenue_cents','Ventas'],['growth_pct','Variación mensual']]);
    table(document.querySelector('#ranking-table'),data.ranking,[['region','Región'],['category','Categoría'],['category_rank','Posición'],['revenue_cents','Ventas']]);
    const level=document.querySelector('#level');
    const renderCube=()=>table(document.querySelector('#cube-table'),data.cube.filter(row=>row.grouping_level===Number(level.value)),[['month','Mes'],['region','Región'],['category','Categoría'],['orders','Pedidos'],['revenue_cents','Ventas']]);
    level.addEventListener('change',renderCube);renderCube();
  }
  function render(){
    const rows=source.filter(row=>(!region.value||row.region===region.value)&&(!category.value||row.category===category.value));
    const orders=sum(rows,'orders');document.querySelector('#orders').textContent=number(orders);
    document.querySelector('#revenue').textContent=money(sum(rows,'revenue_cents'));
    document.querySelector('#units').textContent=number(sum(rows,'units'));
    document.querySelector('#ticket').textContent=orders?money(sum(rows,'revenue_cents')/orders):'—';
    const months=new Map();for(const row of rows) months.set(row.month,(months.get(row.month)||0)+row.revenue_cents);
    const maximum=Math.max(1,...months.values()); const chart=document.querySelector('#chart');chart.replaceChildren();
    for(const [month,value] of [...months.entries()].sort()){
      const line=el('div',undefined,'chart-row'),track=el('div'),bar=el('div',undefined,'bar');
      bar.style.width=`${value/maximum*100}%`;track.append(bar);line.append(el('span',month),track,el('span',money(value)));chart.append(line);
    }
    table(document.querySelector('#detail-table'),rows,[['month','Mes'],['region','Región'],['category','Categoría'],['orders','Pedidos'],['units','Unidades'],['revenue_cents','Ventas']]);
    document.querySelector('#result-count').textContent=`${rows.length} combinaciones · los filtros se aplican a los indicadores, al gráfico y al detalle.`;
  }
  region.addEventListener('change',render);category.addEventListener('change',render);render();
}
init().catch(error=>{const box=document.querySelector('#error');box.style.display='block';box.textContent=`No se pudieron cargar los resultados: ${error.message}. Ejecuta python main.py y sirve dist mediante HTTP.`;});
