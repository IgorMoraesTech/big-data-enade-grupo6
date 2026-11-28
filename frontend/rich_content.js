/* Renderização local de conteúdo acadêmico: sem HTML arbitrário ou scripts externos.
 * Markdown (parágrafos, listas, tabelas), LaTeX básico e Mermaid flowchart LR/TD.
 * Para sintaxes fora do subconjunto suportado, mostra o código original.
 */
(function(){
"use strict";
const esc=x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const MATH=/(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$[^$\n]+\$)/g;
function inline(s){
 return String(s).split(MATH).map((part,i)=>{
  if(i%2){
   const d=part.startsWith("$$")||part.startsWith("\\[");
   const latex=part.slice(d||part.startsWith("\\(")?2:1,d||part.startsWith("\\(")?-2:-1);
   return '<span class="math-source" data-latex="'+esc(latex)+'" data-display="'+d+'">'+esc(part)+'</span>';
  }
  return esc(part).replace(/\x60([^\x60]+)\x60/g,"<code>$1</code>")
   .replace(/\*\*([^*]+)\*\*/g,"<strong>$1</strong>")
   .replace(/\*([^*\n]+)\*/g,"<em>$1</em>").replace(/\n/g,"<br>");
 }).join("");
}
function cells(s){return s.trim().replace(/^\|/,"").replace(/\|$/,"").split("|").map(x=>x.trim());}
function render(value){
 const lines=String(value??"").replace(/\r\n?/g,"\n").split("\n");
 let html="",paragraph=[],bullets=[],fence=null,code=[];
 function flush(){if(paragraph.length){html+="<p>"+inline(paragraph.join("\n"))+"</p>";paragraph=[];}
  if(bullets.length){html+="<ul>"+bullets.map(x=>"<li>"+inline(x)+"</li>").join("")+"</ul>";bullets=[];}}
 for(let i=0;i<lines.length;i++){
  const s=lines[i],m=s.match(/^\s*\x60\x60\x60([\w-]*)\s*$/);
  if(fence!==null){
   if(m){const raw=code.join("\n");html+=fence==="mermaid"?
    '<div class="mermaid-source" data-diagram="'+esc(raw)+'"><pre>'+esc(raw)+"</pre></div>":
    "<pre><code>"+esc(raw)+"</code></pre>";fence=null;code=[];}
   else code.push(s);
   continue;
  }
  if(m){flush();fence=(m[1]||"text").toLowerCase();continue;}
  if(!s.trim()){flush();continue;}
  if(i+1<lines.length&&s.includes("|")&&lines[i+1].includes("|")){
   const header=cells(s),sep=cells(lines[i+1]);
   if(header.length>=2&&sep.length===header.length&&sep.every(x=>/^:?-{3,}:?$/.test(x))){
    flush();i+=2;const rows=[];
    while(i<lines.length&&lines[i].includes("|")){rows.push(cells(lines[i]));i++;}
    html+='<div class="rich-table"><table><thead><tr>'+header.map(x=>"<th scope=col>"+inline(x)+"</th>").join("")+
     "</tr></thead><tbody>"+rows.map(row=>"<tr>"+header.map((_,j)=>"<td>"+inline(row[j]||"")+"</td>").join("")+"</tr>").join("")+
     "</tbody></table></div>";i--;continue;
   }
  }
  const heading=s.match(/^(#{1,3})\s+(.+)$/);
  if(heading){flush();const n=heading[1].length+3;html+="<h"+n+">"+inline(heading[2])+"</h"+n+">";continue;}
  const bullet=s.match(/^\s*[-*]\s+(.+)$/);
  if(bullet){if(paragraph.length)flush();bullets.push(bullet[1]);continue;}
  if(bullets.length)flush();
  paragraph.push(s);
 }
 if(fence!==null)html+="<pre><code>"+esc("fenced code:\n"+code.join("\n"))+"</code></pre>";
 flush();return html||'<span class="muted">não informado</span>';
}
const names={alpha:"α",beta:"β",gamma:"γ",delta:"δ",theta:"θ",lambda:"λ",pi:"π",sigma:"σ",omega:"ω",Delta:"Δ",Sigma:"Σ",times:"×",cdot:"·",pm:"±",leq:"≤",geq:"≥",neq:"≠",infty:"∞",rightarrow:"→",to:"→",sum:"∑"};
function mathML(source){
 const s=String(source).trim();if(s.length>2000)throw Error("fórmula excessiva");
 let i=0;const tag=(n,c)=>"<"+n+">"+c+"</"+n+">";
 function atom(){
  if(i>=s.length)return "";
  const ch=s[i++];
  if(ch==="{"){const body=expr("}");if(s[i]!=="}")throw Error("chave");i++;return tag("mrow",body);}
  if(ch==="\\"){
   const m=s.slice(i).match(/^([A-Za-z]+|.)/);if(!m)return tag("mo","\\");
   i+=m[0].length;const cmd=m[0];
   if(cmd==="frac"){if(s[i]!=="{")throw Error("fração");const a=atom();if(s[i]!=="{")throw Error("fração");return tag("mfrac",a+atom());}
   if(cmd==="sqrt"){if(s[i]!=="{")throw Error("raiz");return tag("msqrt",atom());}
   if(names[cmd])return tag("mo",names[cmd]);
   if(cmd==="left"||cmd==="right")return "";
   return tag("mtext",esc("\\"+cmd));
  }
  if(/\s/.test(ch))return '<mspace width="0.2em"/>';
  return tag(/[0-9]/.test(ch)?"mn":/[A-Za-zÀ-ÿ]/.test(ch)?"mi":"mo",esc(ch));
 }
 function expr(stop){
  let output="";
  while(i<s.length&&(!stop||s[i]!==stop)){
   const b=atom();if(!b)continue;
   let sup="",sub="";
   while(s[i]==="^"||s[i]==="_"){const op=s[i++],v=atom();if(op==="^")sup=v;else sub=v;}
   output+=sup&&sub?tag("msubsup",b+sub+sup):sup?tag("msup",b+sup):sub?tag("msub",b+sub):b;
  }
  return output;
 }
 return '<math xmlns="http://www.w3.org/1998/Math/MathML">'+tag("mrow",expr())+"</math>";
}
function diagram(el){
 const source=el.dataset.diagram||"";
 if(source.length>3000)return;
 const rows=source.split("\n").map(x=>x.trim()).filter(x=>x&&!x.startsWith("%%"));
 const head=(rows.shift()||"").match(/^(?:graph|flowchart)\s+(TD|TB|LR)\s*;?$/i);
 if(!head)return;
 const horizontal=head[1].toUpperCase()==="LR",nodes=new Map(),edges=[];
 const pattern=/^([A-Za-z][\w-]*)(?:\[([^\]]{1,100})\]|\(([^)]{1,100})\))?$/;
 for(const row of rows){
  const parts=row.replace(/;$/,"").split(/\s*-->\s*/);
  if(parts.length!==2)return;
  const a=parts[0].match(pattern),b=parts[1].match(pattern);if(!a||!b)return;
  for(const m of [a,b])if(!nodes.has(m[1]))nodes.set(m[1],m[2]||m[3]||m[1]);
  edges.push([a[1],b[1]]);
 }
 if(!edges.length||nodes.size>12)return;
 const ids=[...nodes.keys()],width=horizontal?ids.length*174:360,height=horizontal?95:ids.length*85;
 const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");
 svg.setAttribute("viewBox","0 0 "+width+" "+height);
 svg.setAttribute("role","img");svg.setAttribute("aria-label","fluxograma: "+ids.map(id=>nodes.get(id)).join(", "));
 svg.style.cssText="display:block;width:100%;height:auto";
 function draw(type,attrs){const obj=document.createElementNS(ns,type);for(const k in attrs)obj.setAttribute(k,attrs[k]);svg.appendChild(obj);return obj;}
 function pos(id){const i=ids.indexOf(id);return horizontal?{x:i*174+87,y:47}:{x:width/2,y:i*85+43};}
 for(const [a,b] of edges){const p=pos(a),q=pos(b);draw("line",{x1:p.x,y1:p.y,x2:q.x,y2:q.y,stroke:"#1265a7","stroke-width":2});}
 for(const id of ids){const p=pos(id);draw("rect",{x:p.x-67,y:p.y-20,width:134,height:40,rx:7,fill:"#e7f2fb",stroke:"#1265a7"});
  const t=draw("text",{x:p.x,y:p.y+4,"text-anchor":"middle","font-size":12,fill:"#14263a"});const label=nodes.get(id);t.textContent=label.length>21?label.slice(0,20)+"…":label;
 }
 el.replaceChildren(svg);
}
function hydrate(root){
 root.querySelectorAll(".math-source").forEach(el=>{try{el.innerHTML=mathML(el.dataset.latex||"");if(el.dataset.display==="true")el.classList.add("math-display");}catch(_){/* texto original permanece */}});
 root.querySelectorAll(".mermaid-source").forEach(diagram);
}
window.EnadeRich={render,hydrate,mathML};
})();