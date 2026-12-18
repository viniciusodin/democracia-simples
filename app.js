"use strict";
/* Democracia Simples: interface. Sem bibliotecas externas. */

/* ---------- constantes ---------- */
// Ordem convencional do espectro (esquerda -> direita), só para organizar o desenho.
const ORDEM=["PSOL","PT","PCDOB","PV","REDE","PSB","PDT","MDB","PSD","PSDB","CIDADANIA","PODE","AVANTE","SOLIDARIEDADE","UNIÃO","PP","REPUBLICANOS","PRD","PL","NOVO"];
const COR={PSOL:"#e08a00",PT:"#c8102e",PCDOB:"#7a0019",PV:"#0b5d1e",REDE:"#2e8b57",PSB:"#dd5f1e",PDT:"#d9534f",MDB:"#4c9a6a",PSD:"#a8b400",PSDB:"#1565c0",CIDADANIA:"#c2185b",PODE:"#6a9a4a",AVANTE:"#00897b",SOLIDARIEDADE:"#f57c00",UNIÃO:"#3a95b5",PP:"#26b5b5",REPUBLICANOS:"#3b5a85",PRD:"#00a79d",PL:"#2b2a74",NOVO:"#527a7a",MISSÃO:"#5f6b7a",DC:"#7a6a4f"};
const PK=s=>String(s||"").toUpperCase();            // a API escreve "PCdoB"; comparamos sem diferenciar maiúsculas
const cor=p=>COR[PK(p)]||"#8d8d93";
const ord=p=>{const i=ORDEM.indexOf(PK(p));return i<0?99:i};
const VN={S:"Sim",N:"Não",A:"Abstenção",O:"Obstrução",P:"Presidente"};
const VC={S:"#2e9e4f",N:"#d33a3a",A:"#e0a100",O:"#7b6bb5",P:"#555"};
const OC={"Sim":"S","Não":"N","Abstenção":"A","Obstrução":"O"};
const HOSTS_FOTO=["www.camara.leg.br","www.senado.leg.br"];
const NS="http://www.w3.org/2000/svg";
const TEMAS=["Meio ambiente","Mulheres","Segurança","Fome e assistência social","Outro"];
// palavras-chave só para SUGERIR votações de cada tema; quem decide é quem usa ("Usar no BI")
const KW={"Meio ambiente":/ambient|floresta|clima|desmat|queimad|agrotox|poluic|saneamento|biodivers|indigena|licenciamento|carbono|residuos|mineracao|garimpo|hidric/,
"Mulheres":/mulher|feminic|maria da penha|violencia domestica|igualdade salarial|gestante|misoginia/,
"Segurança":/seguranca publica|policia|armas?\b|penal|crime|prisao|organizacao criminosa|facc|violencia/,
"Fome e assistência social":/fome|alimenta|bolsa familia|assistencia social|renda|cesta basica|merenda|pobreza|cadunico|moradia|beneficio/};

/* ---------- utilidades ---------- */
const $=id=>document.getElementById(id);
const ESC={"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"};
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>ESC[c]);
const cut=(s,n)=>{s=s||"";return s.length>n?s.slice(0,n-1)+"…":s};
const fdata=d=>d?new Date(d.slice(0,10)+"T12:00").toLocaleDateString("pt-BR"):"";
const norm=s=>(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const soId=s=>/^[\w-]+$/.test(String(s))?String(s):"";
function fotoSegura(u){try{const x=new URL(String(u||"").replace(/^http:\/\//i,"https://"));return x.protocol==="https:"&&HOSTS_FOTO.includes(x.hostname)?x.href:""}catch(e){return""}}
// voto salvo como "S|PARTIDO|UF" (formato novo) ou só "S" (formato antigo)
const parseVoto=x=>{if(x==null)return null;const [k,p,u]=String(x).split("|");return{k,p:p||"",u:u||""}};
function acessivel(el,fn){el.tabIndex=0;el.setAttribute("role","button");el.onclick=fn;el.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();fn()}}}
function mk(tag,at,parent){const e=document.createElementNS(NS,tag);for(const k in at)e.setAttribute(k,at[k]);parent&&parent.appendChild(e);return e}
const ordenados=l=>[...l].sort((a,b)=>ord(a.partido)-ord(b.partido)||(a.partido||"").localeCompare(b.partido||"")||(a.nome||"").localeCompare(b.nome||""));

/* ---------- estado ---------- */
let D={C:[],S:[]},VOT=[],VT={},PA=[],PR={},NOMES={},DEP=new Map(),casa="C",pontos=[],nominais=0,LIM=150,CTX=null;

/* ---------- hemiciclo ---------- */
// fill(p)->cor, tip(p)->texto, click(p)
function hemi(svg,list,fill,tip,click,titulo,tid){
  const n=list.length,R=480,r0=R*.38,rows=Math.max(3,Math.round(Math.sqrt(n/3.2))),cx=500,cy=500;
  const radii=Array.from({length:rows},(_,i)=>r0+i*(R-r0)/(rows-1)),soma=radii.reduce((a,b)=>a+b,0);
  const cnt=radii.map(r=>Math.round(n*r/soma));cnt[rows-1]+=n-cnt.reduce((a,b)=>a+b,0);
  const seats=[];
  radii.forEach((r,i)=>{for(let j=0;j<cnt[i];j++){const a=Math.PI-Math.PI*j/(cnt[i]-1);seats.push({a,r,x:cx+r*Math.cos(a),y:cy-r*Math.sin(a)})}});
  seats.sort((p,q)=>q.a-p.a||p.r-q.r);
  const rad=Math.min((R-r0)/(rows-1),Math.PI*r0/(cnt[0]-1))*.42;
  svg.innerHTML="";svg.setAttribute("role","img");svg.setAttribute("aria-label",titulo+": "+n+" lugares");
  const pts=list.map((p,i)=>{const s=seats[i];
    const c=mk("circle",{cx:s.x.toFixed(1),cy:s.y.toFixed(1),r:rad.toFixed(1),fill:fill(p)},svg);
    c.onclick=()=>click(p);c.onmouseenter=()=>click(p);
    mk("title",{},c).textContent=tip(p);return{p,c}});
  const t=mk("text",{x:500,y:470,"text-anchor":"middle","font-size":64,"font-weight":700,fill:"currentColor",id:tid},svg);t.textContent=n;
  mk("text",{x:500,y:500,"text-anchor":"middle","font-size":22,fill:"#888"},svg).textContent=titulo;
  return pts;
}

/* ---------- inicialização ---------- */
async function init(){
  const j=n=>fetch("dados/"+n+".json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).catch(()=>null);
  const [d,s,m,vo,vt,pa,pr,nm]=await Promise.all(["deputados","senadores","meta","votacoes","votos","pauta","proposicoes","votantes"].map(j));
  if(!d||!s||!m){$("err").hidden=false;$("meta").textContent="";return}
  D.C=d;D.S=s;VOT=vo||[];VT=vt||{};PA=pa||[];PR=pr||{};NOMES=nm||{};
  DEP=new Map(D.C.map(p=>[String(p.id),p]));
  nominais=VOT.filter(v=>v.nominal).length;
  await carregaBI();
  cabecalho(m);
  repoLink();
  document.querySelectorAll(".tabs button").forEach(b=>b.onclick=()=>ativaAba(b.dataset.t));
  [["bC","C"],["bS","S"]].forEach(([id,c])=>$(id).onclick=()=>{casa=c;$("bC").classList.toggle("on",c=="C");$("bS").classList.toggle("on",c=="S");montar()});
  ["q","fp","fu"].forEach(id=>$(id).oninput=filtrar);
  ["vq","vf","vt"].forEach(id=>$(id).oninput=()=>{LIM=150;listaVot()});
  montar();listaVot();renderPauta();
  window.addEventListener("hashchange",irParaHash);irParaHash();
}

function ativaAba(t){
  document.querySelectorAll(".tabs button").forEach(x=>{const on=x.dataset.t==t;x.classList.toggle("on",on);x.setAttribute("aria-selected",on)});
  ["parl","vot","pauta","bi","sobre"].forEach(s=>$("t-"+s).hidden=s!=t);
  if(t=="bi")renderBI();
}
function irParaHash(){
  const m=/^#v=([\w-]+)$/.exec(location.hash);
  if(m&&VOT.some(v=>String(v.id)==m[1])){ativaAba("vot");selecionaVot(m[1],true)}
}
function recesso(d){const m=d.getMonth()+1,x=d.getDate();return(m==12&&x>=23)||m==1||(m==2&&x<=1)||(m==7&&x>=18)}
function cabecalho(m){
  const at=m.atualizado_em?new Date(m.atualizado_em):null,ok=at&&!isNaN(at);
  const ult=VOT.reduce((a,v)=>v.data&&v.data>a?v.data:a,"");
  $("meta").textContent=`Dados oficiais da Câmara e do Senado · atualizados em ${ok?at.toLocaleString("pt-BR",{dateStyle:"short",timeStyle:"short"}):"data desconhecida"} · última votação carregada: ${fdata(ult)||"nenhuma"} · ${nominais} nominais e ${VOT.length-nominais} simbólicas`;
  const msgs=[],hoje=new Date();
  if(ok){const dias=Math.floor((hoje-at)/864e5);if(dias>=3)msgs.push(`Os dados foram atualizados pela última vez há ${dias} dias (${at.toLocaleDateString("pt-BR")}) e podem estar defasados.`)}
  if(recesso(hoje))msgs.push("O Congresso está em recesso parlamentar: é normal não haver votações novas.");
  $("aviso").innerHTML=msgs.map(t=>`<p>${esc(t)}</p>`).join("");$("aviso").hidden=!msgs.length;
}
function repoLink(){
  const h=location.hostname,m=/^([a-z0-9-]+)\.github\.io$/i.exec(h),repo=location.pathname.split("/")[1];
  if(m&&repo){const a=document.createElement("a");a.href=`https://github.com/${m[1]}/${repo}`;a.textContent="Abrir o repositório.";a.rel="noopener noreferrer";a.target="_blank";$("repo").appendChild(a)}
}

/* ---------- Parlamentares ---------- */
function montar(){
  const lista=ordenados(D[casa]);
  const ps=[...new Set(lista.map(p=>p.partido))].sort(),us=[...new Set(lista.map(p=>p.uf))].sort();
  $("fp").innerHTML='<option value="">Todos os partidos</option>'+ps.map(p=>`<option>${esc(p)}</option>`).join("");
  $("fu").innerHTML='<option value="">Todos os estados</option>'+us.map(u=>`<option>${esc(u)}</option>`).join("");
  const c={};lista.forEach(p=>c[p.partido]=(c[p.partido]||0)+1);
  $("legend").innerHTML=Object.keys(c).sort((a,b)=>c[b]-c[a]).map(p=>`<span data-p="${esc(p)}"><i style="background:${cor(p)}"></i>${esc(p)} <b>${c[p]}</b></span>`).join("");
  $("legend").querySelectorAll("span").forEach(s=>acessivel(s,()=>{$("fp").value=$("fp").value==s.dataset.p?"":s.dataset.p;filtrar()}));
  pontos=hemi($("svg"),lista,p=>cor(p.partido),p=>`${p.nome} (${p.partido}-${p.uf})`,detalhe,casa=="C"?"Deputados":"Senadores","tot");
  filtrar();
}
function filtrar(){
  const q=norm($("q").value.trim()),fp=$("fp").value,fu=$("fu").value,ok=[];
  pontos.forEach(({p,c})=>{
    const m=(!q||norm(p.nome).includes(q)||norm(p.nome_completo).includes(q))&&(!fp||p.partido==fp)&&(!fu||p.uf==fu);
    c.style.opacity=m?1:.1;if(m)ok.push(p)});
  $("tot").textContent=ok.length;
  $("cnt").textContent=ok.length+" de "+pontos.length+" parlamentares"+(ok.length>60?" · refine a busca para ver a lista":"");
  $("lista").innerHTML=(ok.length<=60?ok:[]).map((p,i)=>`<div data-i="${i}"><b>${esc(p.nome)}</b><br><span class="mut">${esc(p.partido)} · ${esc(p.uf)}</span></div>`).join("");
  $("lista").querySelectorAll("div").forEach(d=>acessivel(d,()=>detalhe(ok[d.dataset.i])));
}
function detalhe(p){
  const foto=fotoSegura(p.foto);
  let h=`${foto?`<img src="${esc(foto)}" alt="Foto de ${esc(p.nome)}">`:""}<h2>${esc(p.nome)}</h2><p>Partido: <b style="color:${cor(p.partido)}">${esc(p.partido)}</b> · ${esc(p.uf)} · ${esc(p.casa)}</p>`;
  if(p.casa=="Câmara"){
    if(/^\d+$/.test(String(p.id)))h+=`<p><a href="https://www.camara.leg.br/deputados/${p.id}" target="_blank" rel="noopener noreferrer">Perfil oficial na Câmara</a></p>`;
    const meus=VOT.filter(v=>VT[v.id]&&VT[v.id][p.id]!=null);
    if(nominais){h+=`<h3>Votações nominais</h3><p>Votou em ${meus.length} de ${nominais}. Toque numa votação para abrir.</p><div class="hist">`+
      meus.slice(0,12).map(v=>{const k=parseVoto(VT[v.id][p.id]).k;return `<div data-vid="${esc(soId(v.id))}"><span class="v" style="background:${VC[k]||"#888"}" title="${esc(VN[k]||k)}">${esc(k)}</span>${fdata(v.data)} · ${esc(cut(v.proposicao||v.descricao,70))}</div>`}).join("")+"</div>"}
    const pr=PR[p.id];
    if(pr){h+=`<h3>Projetos (${pr.length})</h3><div class="hist">`+pr.slice(0,8).map(x=>`<div><b>${esc(x.tipo)} ${esc(x.numero)}/${esc(x.ano)}</b> · ${esc(cut(x.ementa,100))}</div>`).join("")+(pr.length>8?`<div class="mut">+${pr.length-8} outros</div>`:"")+"</div>"}
  } else h+=`<p class="mut">Votos e projetos do Senado: em breve.</p>`;
  $("det").innerHTML=h;
  $("det").querySelectorAll("[data-vid]").forEach(e=>acessivel(e,()=>abrirVotacao(e.dataset.vid)));
}
function abrirVotacao(id){ativaAba("vot");selecionaVot(id,true)}

/* ---------- Votações ---------- */
function listaVot(){
  const q=norm($("vq").value.trim()),f=$("vf").value,kw=KW[$("vt").value];
  if(!VOT.length){$("vlist").innerHTML='<p class="mut">Ainda não há votações carregadas.</p>';$("vcount").textContent="";return}
  const l=VOT.filter(v=>{const tx=norm([v.descricao,v.proposicao,v.ementa].filter(Boolean).join(" "));
    return(!q||tx.includes(q))&&(!kw||kw.test(tx))&&(f===""||(f=="n"?v.nominal:v.aprovacao==+f))});
  $("vcount").textContent=l.length+" votações encontradas"+(l.length>LIM?` · mostrando as ${LIM} mais recentes, use a busca para achar as outras`:"")+(f=="n"?" · só as nominais (com voto de cada um)":"");
  $("vlist").innerHTML=l.slice(0,LIM).map(v=>{
    const t=v.totais||{},tot=(t.S||0)+(t.N||0)+(t.A||0)+(t.O||0);
    const bdg=v.aprovacao==1?'<span class="bdg ok">Aprovada</span>':v.aprovacao===0?'<span class="bdg no">Rejeitada</span>':'<span class="bdg nr">Sem resultado</span>';
    const bar=tot?`<div class="bar2">${["S","N","A","O"].map(k=>`<div style="width:${(t[k]||0)/tot*100}%;background:${VC[k]}"></div>`).join("")}</div>`:"";
    return `<div class="vi" data-id="${esc(soId(v.id))}"><b>${esc(cut(v.proposicao||v.descricao,80))}</b>${bdg}<span class="mut">${fdata(v.data)} · ${esc(cut(v.ementa||v.descricao,140))}</span>${tot?`<span class="mut">Sim ${t.S||0} · Não ${t.N||0}</span>`:'<span class="mut">votação simbólica (sem votos individuais)</span>'}${bar}</div>`}).join("")||'<p class="mut">Nada encontrado.</p>';
  $("vlist").querySelectorAll(".vi").forEach(e=>acessivel(e,()=>selecionaVot(e.dataset.id,false,true)));
}
function selecionaVot(id,rolarLista,rolarDetalhe){
  const acha=()=>[...$("vlist").children].find(e=>e.dataset&&e.dataset.id==id);
  let el=acha();
  if(!el){LIM=1e9;$("vf").value="";$("vq").value="";$("vt").value="";listaVot();el=acha()}
  $("vlist").querySelectorAll(".vi").forEach(x=>x.classList.toggle("sel",x==el));
  const v=VOT.find(x=>String(x.id)==String(id));if(!v)return;
  mostraVot(v);
  if(location.hash!=="#v="+id)history.replaceState(null,"","#v="+id);
  if(rolarLista&&el&&el.scrollIntoView)el.scrollIntoView({block:"nearest"});
  if(rolarDetalhe&&window.matchMedia&&matchMedia("(max-width:800px)").matches)$("vdet").scrollIntoView({behavior:"smooth",block:"start"});
}
function votosDe(v){
  const bruto=VT[v.id]||{},lista=[];
  for(const id in bruto){const x=parseVoto(bruto[id]),d=DEP.get(id);
    lista.push({id,k:x.k,nome:NOMES[id]||(d&&d.nome)||"Deputado(a) nº "+id,partido:x.p||(d&&d.partido)||"(partido não informado)",uf:x.u||(d&&d.uf)||"?"})}
  return lista;
}
function orientacaoDe(v,p){
  const o=v.orientacoes||{};
  if(o[p])return{t:o[p],via:""};
  const P=PK(p);
  for(const k in o){if(/^Fdr /i.test(k)&&o[k]&&k.slice(4).split("-").some(x=>PK(x.trim())==P))return{t:o[k],via:k}}
  return null;
}
function mostraVot(v){
  const t=v.totais||{},prop=/(\d+)$/.exec(v.uriProposicao||"");
  const resultado=v.aprovacao==1?"Aprovada":v.aprovacao===0?"Rejeitada":"Sem resultado registrado";
  let h=`<h2>${esc(v.proposicao||"Votação")}</h2><p>${fdata(v.data)} · ${esc(v.descricao||"")}</p><p><b>Resultado:</b> ${resultado}</p>${v.ementa?`<p><b>Ementa:</b> ${esc(v.ementa)}</p>`:""}
  <p><button id="vcopia" class="peq">Copiar link desta votação</button> ${prop?`<a href="https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao=${prop[1]}" target="_blank" rel="noopener noreferrer">Proposição na Câmara</a> · `:""}<a href="https://dadosabertos.camara.leg.br/api/v2/votacoes/${encodeURIComponent(v.id)}" target="_blank" rel="noopener noreferrer">Dado oficial desta votação</a></p>`;
  CTX=null;
  if(!v.nominal){$("vdet").innerHTML=h+'<p><b>Votação simbólica:</b> só o resultado foi registrado, sem voto individual.</p>';ligaCopia(v);return}
  const lista=votosDe(v);
  if(!lista.length){$("vdet").innerHTML=h+'<p>Os votos individuais desta votação ainda não foram carregados.</p>';ligaCopia(v);return}
  const partidos=[...new Set(lista.map(p=>p.partido))].sort((a,b)=>ord(a)-ord(b)||a.localeCompare(b)),ufs=[...new Set(lista.map(p=>p.uf))].sort();
  h+=`<div class="filtro"><b>Filtrar:</b><select id="vdp" aria-label="Filtrar por partido"><option value="">Todos os partidos</option>${partidos.map(p=>`<option>${esc(p)}</option>`).join("")}</select><select id="vdu" aria-label="Filtrar por estado"><option value="">Todos os estados</option>${ufs.map(u=>`<option>${esc(u)}</option>`).join("")}</select></div><div id="vfiltro" class="mut" role="status"></div>
  <svg id="svg2" viewBox="0 0 1000 520"></svg><div class="leg">`+Object.keys(VN).filter(k=>t[k]).map(k=>`<span><i style="background:${VC[k]}"></i>${VN[k]} <b>${t[k]}</b></span>`).join("")+`<span><i style="background:#bbb"></i>Sem voto registrado</span></div><p id="vtip" class="mut">Passe o mouse ou toque numa bolinha.</p>`;
  const porp=v.por_partido||{};
  const rows=Object.entries(porp).sort((a,b)=>Object.values(b[1]).reduce((x,y)=>x+y,0)-Object.values(a[1]).reduce((x,y)=>x+y,0)).map(([p,c])=>{
    const o=orientacaoDe(v,p),ok=o?OC[o.t]:null,tot=Object.values(c).reduce((x,y)=>x+y,0),div=ok?tot-(c[ok]||0):null;
    return `<tr><td style="color:${cor(p)}"><b>${esc(p)}</b></td><td>${c.S||0}</td><td>${c.N||0}</td><td>${(c.A||0)+(c.O||0)}</td><td>${o?esc(o.t)+(o.via?` <span class="mut">(${esc(o.via)})</span>`:""):"—"}</td><td>${div?`⚠ ${div} fora da orientação`:""}</td></tr>`}).join("");
  h+=`<h3>Por partido</h3><div class="rolagem"><table><tr><th>Partido</th><th>Sim</th><th>Não</th><th>Abst./Obstr.</th><th>Orientação</th><th></th></tr>${rows}</table></div>`;
  const outras=Object.entries(v.orientacoes||{}).filter(([k,o])=>o&&!(k in porp));
  if(outras.length)h+=`<p class="mut"><b>Orientações registradas (governo, bloco, federação):</b> ${outras.map(([k,o])=>`${esc(k)}: ${esc(o)}`).join(" · ")}</p>`;
  const uf={};lista.forEach(p=>{const o=uf[p.uf]||(uf[p.uf]={S:0,N:0,X:0});if(p.k=="S")o.S++;else if(p.k=="N")o.N++;else o.X++});
  h+=`<h3>Por estado</h3><div class="rolagem"><table><tr><th>Estado</th><th>Sim</th><th>Não</th><th>Abst./Obstr./Pres.</th></tr>${Object.keys(uf).sort().map(u=>`<tr data-uf="${esc(u)}"><td><b>${esc(u)}</b></td><td>${uf[u].S}</td><td>${uf[u].N}</td><td>${uf[u].X}</td></tr>`).join("")}</table></div><p class="mut">Toque num estado para destacá-lo no desenho.</p>`;
  $("vdet").innerHTML=h;marcaUI(v);ligaCopia(v);
  const total=Math.max(D.C.length,lista.length);
  const vazios=Array.from({length:total-lista.length},()=>({vazio:true,nome:"Sem voto registrado",partido:"",uf:"",k:null}));
  const pts=hemi($("svg2"),[...ordenados(lista),...vazios],p=>p.vazio?"#bbb":(VC[p.k]||"#888"),
    p=>p.vazio?p.nome:`${p.nome} (${p.partido}-${p.uf}): ${VN[p.k]||p.k}`,
    p=>{$("vtip").innerHTML=p.vazio?"Cadeira sem voto registrado (ausência, licença ou vaga).":`<b>${esc(p.nome)}</b> (${esc(p.partido)}-${esc(p.uf)}): ${esc(VN[p.k]||p.k)}`},
    "votaram","tot2");
  $("tot2").textContent=lista.length;
  CTX={pts};
  $("vdp").onchange=$("vdu").onchange=aplicaFiltro;
  $("vdet").querySelectorAll("tr[data-uf]").forEach(r=>acessivel(r,()=>{$("vdu").value=r.dataset.uf;aplicaFiltro()}));
}
function aplicaFiltro(){
  if(!CTX)return;
  const fp=$("vdp").value,fu=$("vdu").value,filtrando=fp||fu,cont={};
  CTX.pts.forEach(({p,c})=>{const ok=!filtrando||(!p.vazio&&(!fp||PK(p.partido)==PK(fp))&&(!fu||p.uf==fu));
    c.style.opacity=ok?1:.12;if(filtrando&&ok)cont[p.k]=(cont[p.k]||0)+1});
  const ks=Object.keys(VN).filter(k=>cont[k]);
  $("vfiltro").innerHTML=filtrando?`<b>${esc([fp,fu].filter(Boolean).join(" · "))}</b>: ${ks.length?ks.map(k=>`${VN[k]} <b>${cont[k]}</b>`).join(" · "):"nenhum voto registrado"} <span class="mut">(conta só quem registrou voto)</span>`:"";
}
function ligaCopia(v){
  const b=$("vcopia");if(!b)return;
  b.onclick=async()=>{const url=location.href.split("#")[0]+"#v="+soId(v.id);
    try{await navigator.clipboard.writeText(url);b.textContent="Link copiado"}catch(e){b.textContent="Copie o endereço do navegador"}};
}

/* ---------- Pauta ---------- */
function renderPauta(){
  const hoje=new Date();hoje.setHours(0,0,0,0);
  const futuras=PA.filter(s=>!s.inicio||new Date(s.inicio)>=hoje);
  if(!futuras.length){$("pauta").innerHTML='<p class="mut">Nenhuma sessão do plenário agendada nos dados mais recentes.</p>';return}
  $("pauta").innerHTML=futuras.map(s=>`<div class="box ses"><h3>${s.inicio?new Date(s.inicio).toLocaleString("pt-BR",{dateStyle:"short",timeStyle:"short"}):""} · ${esc(s.situacao||"")}</h3><p>${esc(cut(s.descricao,220))}</p>`+
    (s.itens&&s.itens.length?s.itens.map(i=>`<div class="it"><b>${esc(i.proposicao||i.titulo||"Item")}</b>${i.regime?` <span class="mut">(${esc(i.regime)})</span>`:""}<br><span class="mut">${esc(cut(i.ementa,260))}${i.relator?" · Relator: "+esc(i.relator):""}</span></div>`).join(""):'<p class="mut">Sem itens detalhados na pauta.</p>')+"</div>").join("");
}

/* ---------- BI (beta) ---------- */
const UFCOD={11:"RO",12:"AC",13:"AM",14:"RR",15:"PA",16:"AP",17:"TO",21:"MA",22:"PI",23:"CE",24:"RN",25:"PB",26:"PE",27:"AL",28:"SE",29:"BA",31:"MG",32:"ES",33:"RJ",35:"SP",41:"PR",42:"SC",43:"RS",50:"MS",51:"MT",52:"GO",53:"DF"};
let GEO=null,IND=[],MARC=Object.create(null),BI_T=TEMAS[0],BI_I="";
// marcações vêm do navegador ou de arquivo importado: só entra o que tem o formato esperado
function validaMarcas(o){
  const r=Object.create(null);
  if(!o||typeof o!=="object"||Array.isArray(o))return r;
  for(const id of Object.keys(o)){
    if(!/^[\w-]{1,40}$/.test(id)||id==="__proto__")continue;
    const m=o[id];
    if(m&&TEMAS.includes(m.tema)&&(m.favor==="S"||m.favor==="N"))r[id]={tema:m.tema,favor:m.favor}}
  return r;
}
try{MARC=validaMarcas(JSON.parse(localStorage.getItem("ds_marcas")||"{}"))}catch(e){}
const salvaMarcas=()=>{try{localStorage.setItem("ds_marcas",JSON.stringify(MARC))}catch(e){}};

async function carregaBI(){
  try{const r=await fetch("dados/brasil_uf.geojson");if(r.ok)GEO=await r.json()}catch(e){}
  try{const r=await fetch("dados/indicadores.csv");if(r.ok){
    const t=(await r.text()).replace(/^\uFEFF/,"").trim().split(/\r?\n/),h=t.shift().split(";").map(x=>x.trim());
    IND=t.map(l=>{const c=l.split(";"),o={};h.forEach((k,i)=>o[k]=(c[i]||"").trim());o.valor=parseFloat((o.valor||"").replace(",","."));return o}).filter(o=>o.uf&&!isNaN(o.valor))}}catch(e){}
}

// marcar uma votação como parte de um tema (aba Votações)
function marcaUI(v){
  const id=soId(v.id),m=MARC[id]||{},el=document.createElement("div");el.className="mark";
  el.innerHTML=`<b>Usar no BI (beta):</b> <select id="mt" aria-label="Tema"><option value="">— tema —</option>${TEMAS.map(t=>`<option${m.tema==t?" selected":""}>${esc(t)}</option>`).join("")}</select> <select id="mf" aria-label="Efeito do voto Sim"><option value="S"${m.favor!="N"?" selected":""}>Sim favorece o tema</option><option value="N"${m.favor=="N"?" selected":""}>Não favorece o tema</option></select> <button id="ms">Salvar</button>${m.tema?' <button id="mr">Remover</button>':""}<br><span class="mut">A marcação é sua e fica só neste navegador.</span>`;
  $("vdet").prepend(el);
  $("ms").onclick=()=>{const t=$("mt").value;if(!t||!id)return;MARC[id]={tema:t,favor:$("mf").value};salvaMarcas();mostraVot(v)};
  if($("mr"))$("mr").onclick=()=>{delete MARC[id];salvaMarcas();mostraVot(v)};
}

function placar(tema){
  const L=Object.entries(MARC).filter(([id,m])=>m.tema==tema).map(([id,m])=>({id,favor:m.favor,v:VOT.find(x=>String(x.id)==id)}));
  const dep=Object.create(null),uf=Object.create(null),par=Object.create(null);
  L.filter(x=>VT[x.id]).forEach(x=>{
    for(const did in VT[x.id]){
      const r=parseVoto(VT[x.id][did]);if(r.k!="S"&&r.k!="N")continue;
      const d=DEP.get(did),partido=r.p||(d&&d.partido)||"(partido não informado)",u=r.u||(d&&d.uf)||"?",nome=NOMES[did]||(d&&d.nome)||"Deputado(a) nº "+did,fav=r.k==x.favor?1:0;
      const o=dep[did]||(dep[did]={f:0,n:0,nome,partido,uf:u});o.n++;o.f+=fav;o.partido=partido;o.uf=u;
      const a=uf[u]||(uf[u]={f:0,n:0,deps:[]});a.n++;a.f+=fav;
      const b=par[partido]||(par[partido]={f:0,n:0});b.n++;b.f+=fav}});
  for(const did in dep){const o=dep[did];(uf[o.uf]||(uf[o.uf]={f:0,n:0,deps:[]})).deps.push(o)}
  return{L,dep,uf,par};
}

function mapaSVG(fill,tip){
  if(!GEO)return '<p class="mut">Mapa não encontrado nos dados.</p>';
  const P=c=>c.map(([lo,la])=>((lo+74.2)*10).toFixed(1)+","+((5.4-la)*10).toFixed(1)).join("L");
  let s='<svg viewBox="0 0 410 400" role="img" aria-label="Mapa do Brasil por estado">';
  GEO.features.forEach(f=>{const u=f.properties.uf||UFCOD[+f.properties.codarea];if(!u)return;
    const g=f.geometry,polys=g.type=="Polygon"?[g.coordinates]:g.coordinates,
    d=polys.map(pl=>pl.map(r=>"M"+P(r)+"Z").join("")).join("");
    s+=`<path data-uf="${esc(u)}" d="${d}" fill="${fill(u)}" fill-rule="evenodd" stroke="#fff" stroke-width=".8"><title>${esc(tip(u))}</title></path>`});
  return s+"</svg>";
}

function renderBI(){
  const root=$("bi"),inds=[...new Set(IND.map(o=>o.indicador))];
  if(!BI_I||!inds.includes(BI_I))BI_I=inds[0]||"";
  const {L,uf,par}=placar(BI_T);
  const pct=o=>o&&o.n?o.f/o.n*100:null;
  const iv={};let un0="",fonte0="",ano0="";
  IND.filter(o=>o.indicador==BI_I).sort((a,b)=>(a.ano||"").localeCompare(b.ano||"")).forEach(o=>{iv[o.uf]=o.valor;un0=o.unidade||"";fonte0=o.fonte||"";ano0=o.ano||""});
  const vals=Object.values(iv),mn=Math.min(...vals),mx=Math.max(...vals);
  const ufs=Object.keys(iv).filter(u=>pct(uf[u])!=null);
  let r=null;
  if(ufs.length>=5){const x=ufs.map(u=>iv[u]),y=ufs.map(u=>pct(uf[u])),mX=x.reduce((a,b)=>a+b)/x.length,mY=y.reduce((a,b)=>a+b)/y.length;
    let sxy=0,sxx=0,syy=0;x.forEach((v,i)=>{sxy+=(v-mX)*(y[i]-mY);sxx+=(v-mX)**2;syy+=(y[i]-mY)**2});r=sxx&&syy?sxy/Math.sqrt(sxx*syy):null}
  const nomin=L.filter(x=>VT[x.id]).length;
  const m1=inds.length?mapaSVG(u=>iv[u]==null?"#ccc":`hsl(30,85%,${(94-58*(mx>mn?(iv[u]-mn)/(mx-mn):.5)).toFixed(0)}%)`,u=>`${u}: ${iv[u]==null?"sem dado":iv[u].toLocaleString("pt-BR")+" "+un0}`):'<p class="mut">Nenhum indicador preenchido em dados/indicadores.csv.</p>';
  const m2=mapaSVG(u=>pct(uf[u])==null?"#ccc":`hsl(210,70%,${(92-58*pct(uf[u])/100).toFixed(0)}%)`,u=>`${u}: ${pct(uf[u])==null?"sem votos marcados":pct(uf[u]).toFixed(0)+"% dos votos favoráveis ao tema"}`);
  const parRows=Object.entries(par).sort((a,b)=>pct(b[1])-pct(a[1])).map(([k,o])=>`<tr><td style="color:${cor(k)}"><b>${esc(k)}</b></td><td><b>${pct(o).toFixed(0)}%</b></td><td>${o.n}</td></tr>`).join("");
  const marcRows=L.map(x=>`<div class="it"><b>${esc(cut(x.v?(x.v.proposicao||x.v.descricao):x.id,70))}</b> <span class="mut">${x.v?fdata(x.v.data):""} · ${x.favor=="S"?"Sim favorece":"Não favorece"}${VT[x.id]?"":" · simbólica, não conta"}</span></div>`).join("");
  root.innerHTML=`<p class="mut"><b>Versão beta.</b> Aqui só entram as votações que <b>você</b> marcou na aba Votações como ligadas a um tema. As marcações ficam só no seu navegador, e o portal não define quais votações “favorecem” cada tema.</p>
    <div class="bar"><select id="bt" aria-label="Tema">${TEMAS.map(t=>`<option${t==BI_T?" selected":""}>${esc(t)}</option>`).join("")}</select>
    <select id="bi_i" aria-label="Indicador">${inds.map(i=>`<option${i==BI_I?" selected":""}>${esc(i)}</option>`).join("")||"<option>(sem indicadores)</option>"}</select>
    <button id="bx">Exportar marcações</button><button id="bm">Importar</button><input type="file" id="bf" accept="application/json" hidden><span id="bimsg" class="mut" role="status"></span></div>
    <p class="mut">${L.length} votações marcadas neste tema (${nomin} com voto nominal). ${r!=null?`Correlação entre o indicador e o % de votos favoráveis, entre ${ufs.length} estados: <b>r = ${r.toFixed(2)}</b>. Correlação não prova causa e depende de quais votações foram marcadas.`:"Marque votações na aba Votações e preencha o indicador para ver a correlação."}</p>
    <div class="two"><div class="box"><h3>${esc(BI_I||"Indicador")}${un0?" ("+esc(un0)+")":""}</h3>${m1}<p class="mut">Mais escuro = valor maior.${fonte0?` Fonte: ${esc(fonte0)}${ano0?", "+esc(ano0):""}.`:""}</p></div>
    <div class="box"><h3>% de votos favoráveis ao tema: ${esc(BI_T)}</h3>${m2}<p class="mut">Azul mais escuro = mais votos favoráveis. Clique num estado.</p></div></div>
    <div class="box" id="bsel"><p class="mut">Clique num estado para ver os deputados que votaram por ele, do menos ao mais favorável ao tema.</p></div>
    <div class="two"><div class="box"><h3>Por partido (no momento do voto)</h3>${parRows?`<div class="rolagem"><table><tr><th>Partido</th><th>% favorável</th><th>Votos contados</th></tr>${parRows}</table></div>`:'<p class="mut">Sem dados.</p>'}</div>
    <div class="box"><h3>Votações marcadas</h3>${marcRows||'<p class="mut">Nenhuma. Na aba Votações, abra uma votação e use “Usar no BI”.</p>'}</div></div>`;
  const show=u=>{
    const o=uf[u],ds=(o?o.deps:[]).sort((a,b)=>a.f/a.n-b.f/b.n);
    $("bsel").innerHTML=`<h3>${esc(u)}</h3><p class="mut">${iv[u]!=null?esc(BI_I)+": <b>"+iv[u].toLocaleString("pt-BR")+"</b> "+esc(un0)+" · ":""}% favorável ao tema: <b>${pct(o)!=null?pct(o).toFixed(0)+"%":"—"}</b></p>`+
      (ds.length?`<div class="rolagem"><table><tr><th>Deputado</th><th>Partido</th><th>% favorável</th><th>Votos contados</th></tr>`+ds.slice(0,30).map(d=>`<tr><td>${esc(d.nome)}</td><td>${esc(d.partido)}</td><td><b>${(d.f/d.n*100).toFixed(0)}%</b></td><td>${d.n}</td></tr>`).join("")+"</table></div>":'<p class="mut">Sem votos marcados para este tema.</p>');
    $("bsel").scrollIntoView({behavior:"smooth",block:"nearest"})};
  root.querySelectorAll("path").forEach(pa=>pa.onclick=()=>show(pa.dataset.uf));
  $("bt").onchange=e=>{BI_T=e.target.value;renderBI()};
  $("bi_i").onchange=e=>{BI_I=e.target.value;renderBI()};
  $("bx").onclick=()=>{const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(MARC,null,1)],{type:"application/json"}));a.download="marcacoes_bi.json";a.click()};
  $("bm").onclick=()=>$("bf").click();
  $("bf").onchange=async e=>{
    try{const v=validaMarcas(JSON.parse(await e.target.files[0].text()));const n=Object.keys(v).length;
      if(!n){$("bimsg").textContent="Nenhuma marcação válida nesse arquivo.";return}
      Object.assign(MARC,v);salvaMarcas();renderBI();$("bimsg").textContent=n+" marcações importadas."}
    catch(x){$("bimsg").textContent="Arquivo inválido."}};
}

init();
