let picked='',live=null,reading=false
function size(v,rate=false){
 if(v==null)return '—'
 let i=0;while(v>=1024&&i<4){v/=1024;i++}
 return v.toFixed(i?2:0)+' '+['B','KiB','MiB','GiB','TiB'][i]+(rate?'/s':'')
}
function plot(a){
 const h=a?.history||[],cap=Math.max(1024,...h.flatMap(v=>v||[]))
 $('ceiling').textContent=size(cap,true)
 for(const [i,id] of ['rx','tx'].entries()){
  let d='',join=false
  h.forEach((v,j)=>{if(!v){join=false;return}
   d+=(join?'L':'M')+((60-h.length+j)*600/59).toFixed(1)+' '+(139-v[i]/cap*138).toFixed(1)+' ';join=true})
  $(id+'Line').setAttribute('d',d)
  $(id).textContent=size(h.at(-1)?.[i],true)
  $(id+'Total').textContent='累计 '+size(a?.[id])
 }
}
function pair(parent,tag,left,right,cls=''){
 const row=document.createElement(tag),key=document.createElement(tag==='li'?'span':'dt'),value=document.createElement(tag==='li'?'b':'dd')
 key.textContent=left;value.textContent=right;value.className=cls;row.append(key,value);$(parent).append(row)
}
function paint(){
 if(!state||!live)return
 const s=state,card=s.adapter||{},rows=live.rows,active=rows.find(x=>x.up&&x.name===card.name)
  ||rows.find(x=>x.up&&card.ip&&x.ip.includes(card.ip))
  ||rows.find(x=>x.up&&x.ip.length&&x.rx!=null&&!/virtual|vmware|loopback|vpn|hyper-v|wsl/i.test(x.name))
  ||rows.find(x=>x.up&&x.rx!=null)
 const context=[card.name,card.ip,card.gateway,s.ssid].join('|')
 if($('extended').dataset.network!==context){$('extended').replaceChildren();$('extended').dataset.network=context}
 const fresh=Date.now()/1000-live.stamp<4
 const chosen=rows.find(x=>x.name===picked)||active
 const v=fresh&&active?.up?active.history.at(-1):null
 $('miniRx').textContent='↓ '+size(v?.[0],true);$('miniTx').textContent='↑ '+size(v?.[1],true)
 $('miniName').textContent=active?.name||'暂无活动网卡'
 renderInsights(live)
 if(page!=='monitor')return
 $('source').textContent=chosen?.name||'暂无活动网卡'
 $('sampleTime').textContent=fresh?'每秒采样 · '+new Date(live.stamp*1000).toLocaleTimeString():'流量采样不可用'
 $('repairNow').disabled=s.busy
 $('repairNow').textContent=s.busy?'正在检查…':'自查与修复'
 plot(fresh?chosen:null)
 $('facts').replaceChildren()
 const fact=(k,v)=>pair('facts','div',k,v??'—')
 fact('连接状态',chosen?(chosen.up?'已连接':'已断开'):'未选中')
 fact('链路速率',chosen?.speed?chosen.speed+' Mbps':'—')
 fact('IPv4',chosen?.ip.join(' / ')||'—');fact('IPv6',chosen?.ipv6[0])
 fact('MTU',chosen?.mtu);fact('错误 / 丢弃',[chosen?.errors??'—',chosen?.drops??'—'].join(' / '))
 if(chosen&&chosen===active&&(active.name===card.name||active.ip.includes(card.ip))){
  fact('地址来源',card.dhcp==null?'—':card.dhcp?'DHCP':'静态配置')
  fact('网关',card.gateway||'未配置');fact('DNS 服务器',card.dns?.join(' / ')||'—')
  if(s.ssid&&!s.wired)fact('Wi-Fi',s.ssid)
 }
 $('checks').replaceChildren()
 const check=(k,v,ok)=>pair('checks','li',k,s.online==null?'待检测':v,s.online==null||ok==null?'muted':ok?'up':'warn')
 check('活动网卡',active?.name||'未连接',active?.up===true)
 const valid=!!card.ip&&!card.ip.startsWith('169.254.')
 check('IPv4 地址',valid?'已获取':'未获取有效地址',valid)
 check('网关响应',s.gateway_ok?s.latency||'可达':card.gateway?'无响应':'缺少网关',s.gateway_ok)
 check('DNS 解析',s.dns_ok?'正常':'失败',s.dns_ok)
 check('外网探测',s.online?'通过':'未通过',s.online)
 check('认证跳转',s.portal?'需要登录':'未发现',s.portal?false:null)
 $('assessment').textContent=s.updated+' · '+s.status+' '+(s.advice||'')+(!s.gateway_ok&&s.online?'。网关可能不响应 ping。':'')
 const list=$('interfaces')
 if(!$('followLink')){
  const follow=document.createElement('button')
  follow.id='followLink';follow.className='button';follow.textContent='跟随活动网卡'
  follow.onclick=()=>{picked='';paint()}
  list.before(follow)
 }
 $('followLink').hidden=!picked
 const order=rows.slice().sort((a,b)=>Number(b===active)-Number(a===active)||Number(b.up)-Number(a.up))
 const signature=JSON.stringify(order.map(a=>[a.name,a.up]))
 if(signature!==list.dataset.key){
  list.dataset.key=signature;list.replaceChildren()
  for(const a of order){
   const btn=document.createElement('button'),name=document.createElement('span'),status=document.createElement('b')
   name.textContent=btn.title=a.name;status.textContent=a.up?'● 已连接':'○ 断开';status.className=a.up?'up':'muted'
   btn.append(name,status);btn.onclick=()=>{picked=a.name;paint();$('monitor').scrollTop=0};list.append(btn)
  }
 }
 for(const b of list.children)b.setAttribute('aria-pressed',b.title===chosen?.name)
}
async function readTraffic(){
 if(reading)return
 reading=true
 try{live=await window.pywebview.api.metrics();paint()}catch{live=null;$('sampleTime').textContent='流量采样中断，正在重试';$('miniRx').textContent='↓ —';$('miniTx').textContent='↑ —';plot(null)}finally{reading=false}
}
window.addEventListener('pywebviewready',()=>{readTraffic();setInterval(readTraffic,1000)})
async function deepTest(){
 const b=$('deepBtn'),before=state.adapter?.ip
 b.disabled=true;b.textContent='正在检测…';$('extended').replaceChildren()
 try{
  const r=await ask('deep')
  if(!r.ok)throw Error(r.message)
  if(before!==state.adapter?.ip)throw Error('网络已切换，请重新检测')
  for(const [k,v] of Object.entries(r.checks))pair('extended','div',k,v)
 }catch(e){$('extended').textContent=e.message}
 finally{b.disabled=false;b.textContent='重新检测'}
}
function rankToggle(){
 $('rankBtn').disabled=true
 send(live?.ranking?.status==='采集中'?'rankStop':'rank')
}
function renderInsights(data){
 const h=data.health,r=data.ranking
 $('score').textContent=h.score??'—'
 $('dial').style.setProperty('--pct',(h.score??0)+'%')
 $('dial').style.setProperty('--ink',h.score==null?'#829aad':h.score>=85?'#138675':h.score>=60?'#c58528':'#c84a45')
 $('scoreWhy').textContent=h.reason
 $('widgetBtn').textContent=data.floating?'隐藏网速悬浮窗':'显示网速悬浮窗'
 $('delay').textContent=h.delay==null?'—':h.delay+' ms'
 $('jitter').textContent=h.jitter==null?'—':h.jitter+' ms'
 $('loss').textContent=h.loss==null?'—':h.loss+'%'
 const a=h.values,cap=Math.max(5,...a.filter(x=>x!=null))
 let path='',drops='',join=false
 a.forEach((v,i)=>{const x=(30-a.length+i)*20+10
 if(v==null){drops+='M'+x+' 48v10';join=false}
 else{path+=(join?'L':'M')+x+' '+(55-v/cap*48);join=true}})
 const j=a.map((v,i)=>v==null||a[i-1]==null?null:Math.abs(v-a[i-1]))
 const l=a.map((v,i)=>{const block=a.slice(Math.max(0,i-4),i+1);return block.filter(x=>x==null).length/block.length})
 for(const [id,series,max] of [['jTrend',j,Math.max(5,...j)],['lTrend',l,1]]){
  let points=''
  series.forEach((v,i)=>{if(v!=null)points+=(series[i-1]==null?'M':'L')+(3+(30-series.length+i)*6)+' '+(27-v*24/max)})
  $(id).setAttribute('d',points)
 }
 $('delayLine').setAttribute('d',path);$('missLine').setAttribute('d',drops)
 $('samples').textContent=a.length+' / 30 次 · 峰值 '+(h.delay==null?'—':Math.max(...a)+' ms')
 $('guide').textContent=state?.repair||'等待下一轮自查'
 $('rankState').textContent=r.status==='采集中'&&!r.rows.length?'正在采样，暂无活动进程':r.status
 $('rankBtn').disabled=r.status==='启动中'
 $('rankBtn').textContent=r.status==='采集中'?'停止统计':r.status==='启动中'?'启动中…':'开启统计'
 if(page!=='ranking')return
 $('rankBody').replaceChildren()
 for(const [name,pid,rx,tx] of r.rows){
  const row=document.createElement('div');row.className='rankrow'
  for(const t of [name,pid,size(rx,true),size(tx,true)]){
   const cell=document.createElement('span');cell.textContent=t;cell.title=t;row.append(cell)}
  const bar=document.createElement('i')
  bar.style.width=100*(rx+tx)/Math.max(1,r.rows[0][2]+r.rows[0][3])+'%'
  row.firstChild.append(bar);$('rankBody').append(row)
 }
}
