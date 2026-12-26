const {useState,useEffect,useCallback}=React, html=htm.bind(React.createElement);
const rs=n=>'₹'+n, STEPS=['Pending','Preparing','Ready','Completed'];
async function api(url,method='GET',body){
  let r; try{r=await fetch(url,{method,headers:{'Content-Type':'application/json'},body:body&&JSON.stringify(body)})}
  catch{throw new Error('No connection. Check your internet and try again.')}
  const d=await r.json().catch(()=>({}));
  if(!r.ok){const e=new Error(d.error||'Something went wrong. Try again.');e.status=r.status;throw e}
  return d;
}
function usePoll(fn,ms){useEffect(()=>{fn();const t=setInterval(()=>document.hidden||fn(),ms);return()=>clearInterval(t)},[fn,ms])}
const read=(k,d)=>{try{return JSON.parse(localStorage.getItem(k))??d}catch{return d}};
const save=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch{}};
const Pic=({m})=>m.image?html`<img class="pic" src=${m.image} alt=${m.name}/>`:html`<div class="pic" aria-hidden="true">${m.emoji}</div>`;
const Lines=({items})=>items.map(i=>html`<div class="row" key=${i.name}><span>${i.qty} × ${i.name}</span><span>${rs(i.qty*i.price)}</span></div>`);
const payLabel=o=>o.method==='demo'?'Paid (Demo Payment)':o.paid?'Paid (cash)':'Unpaid';

function Student(){
  const [menu,setMenu]=useState(null),[cart,setCart]=useState({}),[view,setView]=useState('menu');
  const [token,setToken]=useState(read('s2o',null)),[order,setOrder]=useState(null),[err,setErr]=useState(''),[busy,setBusy]=useState(false);
  const [name,setName]=useState(''),[table,setTable]=useState(''),[method,setMethod]=useState('counter');
  const load=useCallback(()=>{
    api('/api/menu').then(setMenu).catch(e=>setErr(e.message));
    if(token)api('/api/track/'+token).then(setOrder).catch(e=>{if(e.status===404){setToken(null);save('s2o',null)}});
  },[token]);
  usePoll(load,8000);
  if(!menu)return html`<main>${err||'Loading menu…'}</main>`;
  const lines=menu.items.filter(m=>m.available&&cart[m.id]).map(m=>({...m,qty:cart[m.id]}));
  const total=lines.reduce((s,m)=>s+m.price*m.qty,0);
  const add=(id,n)=>setCart(c=>({...c,[id]:Math.max(0,Math.min(20,(c[id]||0)+n))}));
  const go=v=>{setErr('');setView(v);scrollTo(0,0)};
  async function place(){
    setBusy(true);setErr('');
    try{const o=await api('/api/orders','POST',{name,table,method,cart:lines.map(m=>({id:m.id,qty:m.qty}))});
      setOrder(o);setToken(o.token);save('s2o',o.token);setCart({});go('track')}
    catch(e){setErr(e.message);load()}
    setBusy(false);
  }
  const qty=m=>html`<div class="row"><button class="alt" aria-label=${'Remove one '+m.name} onClick=${()=>add(m.id,-1)}>−</button><b>${cart[m.id]||0}</b><button aria-label=${'Add one '+m.name} onClick=${()=>add(m.id,1)}>+</button></div>`;
  return html`<div><header><h1>${menu.shop}</h1><div>Order from your seat</div></header><main>
  ${view==='menu'&&html`<div>
    ${token&&order&&html`<button class="alt" onClick=${()=>go('track')}>Track order ${order.code}: ${order.status}</button>`}
    ${!menu.items.length&&html`<p>No items on the menu yet.</p>`}
    ${menu.items.map(m=>html`<div class="card row" key=${m.id}><${Pic} m=${m}/><div class="grow"><h3>${m.name}</h3><div>${rs(m.price)}</div><small>${m.available?'Available':'Sold out'}</small></div>${m.available?qty(m):null}</div>`)}
    ${total>0&&html`<div class="bar"><button onClick=${()=>go('cart')}>View cart (${rs(total)})</button></div>`}</div>`}
  ${view==='cart'&&html`<div><h2>Your cart</h2>
    ${lines.map(m=>html`<div class="card row" key=${m.id}><span class="grow">${m.name}<br/><b>${rs(m.price*m.qty)}</b></span>${qty(m)}</div>`)}
    <div class="card row"><h3>Total</h3><h3>${rs(total)}</h3></div>
    <div class="row"><button class="alt" onClick=${()=>go('menu')}>Add more</button><button disabled=${!total} onClick=${()=>go('checkout')}>Go to checkout</button></div></div>`}
  ${view==='checkout'&&html`<div><h2>Checkout</h2><div class="card"><${Lines} items=${lines}/><h3>Total ${rs(total)}</h3></div>
    <div class="card"><label>Your name<input value=${name} maxLength="40" onInput=${e=>setName(e.target.value)}/></label>
    <label>Table number (optional)<input value=${table} maxLength="6" onInput=${e=>setTable(e.target.value)}/></label>
    <label>Payment<select value=${method} onChange=${e=>setMethod(e.target.value)}><option value="counter">Pay at counter</option>${menu.demo&&html`<option value="demo">Demo Payment (simulated)</option>`}</select></label>
    ${method==='demo'&&html`<p><b>Demo Payment:</b> no real money is charged or received.</p>`}
    <p class="err" role="alert">${err}</p>
    <div class="row"><button class="alt" onClick=${()=>go('cart')}>Back</button><button disabled=${busy||!total} onClick=${place}>${busy?'Placing order…':method==='demo'?'Make Demo Payment of '+rs(total):'Place order'}</button></div></div></div>`}
  ${view==='track'&&order&&html`<div><div class="card ticket"><div>Order confirmed</div><div class="big">${order.code}</div><div>${order.name}${order.table_no&&', table '+order.table_no}</div></div>
    <div class="card" aria-live="polite">${STEPS.map((s,i)=>html`<p key=${s}>${i<=STEPS.indexOf(order.status)?'✅':'⬜'} ${s===order.status?html`<b>${s}</b>`:s}</p>`)}</div>
    <div class="card"><${Lines} items=${order.items}/><h3>Total ${rs(order.total)}</h3><div>${payLabel(order)}</div></div>
    <button onClick=${()=>go('menu')}>Back to menu</button></div>`}
  </main></div>`;
}

const blank={name:'',price:'',emoji:'',image:'',available:true};
function Owner(){
  const [auth,setAuth]=useState(true),[pw,setPw]=useState(''),[data,setData]=useState(null),[menu,setMenu]=useState([]);
  const [tab,setTab]=useState('orders'),[err,setErr]=useState(''),[form,setForm]=useState(blank),[url,setUrl]=useState(''),[confirmId,setConfirm]=useState(null);
  const fail=e=>{if(e.status===401)setAuth(false);setErr(e.status===401?"":e.message)};
  const load=useCallback(()=>{if(!auth)return;
    api('/api/owner/orders').then(d=>{setData(d);setErr(e=>e.startsWith('No connection')?'':e);
      const n=d.orders.filter(o=>o.status==='Pending').length;document.title=(n?`(${n} new) `:'')+'Owner – Scan2Order'}).catch(fail);
    api('/api/menu').then(d=>setMenu(d.items)).catch(fail)},[auth]);
  usePoll(load,5000);
  const act=async(...a)=>{setErr('');try{await api(...a);load();return true}catch(e){fail(e);return false}};
  async function login(){setErr('');try{await api('/api/owner/login','POST',{password:pw});setPw('');setAuth(true)}catch(e){setErr(e.message)}}
  if(!auth)return html`<main><div class="card"><h2>Owner login</h2><label>Password<input type="password" value=${pw} onInput=${e=>setPw(e.target.value)} onKeyDown=${e=>e.key==='Enter'&&login()}/></label><p class="err">${err}</p><button onClick=${login}>Log in</button></div></main>`;
  if(!data)return html`<main>${err||'Loading…'}</main>`;
  const set=k=>e=>setForm({...form,[k]:e.target.value});
  async function saveItem(){const ok=await act('/api/owner/menu'+(form.id?'/'+form.id:''),form.id?'PUT':'POST',{...form,price:Number(form.price)});if(ok)setForm(blank)}
  const s=data.stats;
  return html`<div><header><div class="row"><h1>Kitchen counter</h1><button class="alt" onClick=${()=>act('/api/owner/logout','POST').then(()=>{setAuth(false);setData(null);setErr('')})}>Log out</button></div></header><main>
  <div class="grid">${[['Orders today',s.count],['Cash received',rs(s.cash)],['Unpaid today',rs(s.unpaid)],['Demo (no money)',rs(s.demo)]].map(([k,v])=>html`<div class="card" key=${k}>${k}<div class="big">${v}</div></div>`)}</div>
  <p class="row">${[['orders','Orders'],['menu','Menu'],['qr','QR code']].map(([k,l])=>html`<button key=${k} class=${tab===k?'':'alt'} onClick=${()=>{setTab(k);if(k==='qr')api('/api/owner/qr-url').then(d=>setUrl(d.url)).catch(fail)}}>${l}</button>`)}</p>
  <p class="err" role="alert">${err}</p>
  ${tab==='orders'&&(data.orders.length?data.orders.map(o=>html`<div key=${o.id} class=${'card '+(o.status==='Pending'?'new-order ':'')+(o.paid?'':'unpaid')}>
    <div class="row"><h3>${o.code} ${o.name}</h3>${o.status==='Pending'&&html`<span class="tag new">New</span>`}<span class=${'tag '+(o.paid?'':'un')}>${payLabel(o)}</span></div>
    <small>${o.created.slice(0,10)} at ${o.created.slice(11,16)}${o.table_no&&', table '+o.table_no}</small><${Lines} items=${o.items}/><h3>${rs(o.total)}</h3>
    <label>Order status<select value=${o.status} onChange=${e=>act('/api/owner/orders/'+o.id,'PATCH',{status:e.target.value})}>${STEPS.map(x=>html`<option key=${x}>${x}</option>`)}</select></label>
    ${!o.paid&&(confirmId==='p'+o.id?html`<button class="red" onClick=${()=>act('/api/owner/orders/'+o.id,'PATCH',{cash_received:true})}>Yes, I received ${rs(o.total)}</button>`:html`<button onClick=${()=>setConfirm('p'+o.id)}>Mark cash received</button>`)}</div>`):html`<p>No orders yet. New orders appear here on their own.</p>`)}
  ${tab==='menu'&&html`<div><div class="card"><h3>${form.id?'Edit item':'Add item'}</h3>
    <label>Name<input value=${form.name} onInput=${set('name')}/></label><label>Price (₹)<input type="number" min="1" value=${form.price} onInput=${set('price')}/></label>
    <label>Emoji (used if there is no photo)<input value=${form.emoji} onInput=${set('emoji')}/></label><label>Photo link (https, optional)<input value=${form.image} onInput=${set('image')}/></label>
    <div class="row"><button onClick=${saveItem}>Save item</button>${form.id&&html`<button class="alt" onClick=${()=>setForm(blank)}>Cancel</button>`}</div></div>
    ${[[1,'Available'],[0,'Unavailable']].map(([a,title])=>html`<div key=${title}><h2>${title}</h2>${menu.filter(m=>!!m.available===!!a).map(m=>html`<div class="card row" key=${m.id}><${Pic} m=${m}/><span class="grow">${m.name}<br/>${rs(m.price)}</span>
      <button class="alt" onClick=${()=>act('/api/owner/menu/'+m.id,'PUT',{...m,available:!m.available})}>${m.available?'Mark sold out':'Mark available'}</button>
      <button class="alt" onClick=${()=>{setForm(m);scrollTo(0,0)}}>Edit</button>
      <button class="red" onClick=${()=>confirmId===m.id?act('/api/owner/menu/'+m.id,'DELETE'):setConfirm(m.id)}>${confirmId===m.id?'Confirm delete':'Delete'}</button></div>`)}</div>`)}</div>`}
  ${tab==='qr'&&html`<div class="card ticket"><h2>Scan to order</h2><img src="/api/owner/qr.png" alt="QR code for the ordering page" style=${{width:'100%',maxWidth:300}}/><p style=${{wordBreak:'break-all'}}>${url}</p><a class="btn" href="/api/owner/qr.png?download=1">Download QR code</a></div>`}
  </main></div>`;
}
ReactDOM.createRoot(document.getElementById('root')).render(location.pathname.startsWith('/owner')?html`<${Owner}/>`:html`<${Student}/>`);
