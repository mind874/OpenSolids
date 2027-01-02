  // Browse by alloy. A numerical display is only created after choosing a condition.
  const G=data.gallery, engine=conditionEngine(G), gallery=engine.conditions;
  const shortNumber=(n,d)=>Number(n.toPrecision(d?.source.identifier==="lt-weiss"?3:6)).toString();
  const inScale=(t,scale)=>engine.display(t,scale);
  const primaryKeys=G.defaultProperties;
  const colors=["#006c65","#bf4812","#2a589b","#7d3981"];
  const keyName=k=>G.units[k]?.[0]||title(k);
  const clean=s=>s.toLowerCase().replace(/[^\p{L}\p{N}]+/gu,"");
  const labelText=s=>s.replaceAll("_"," ").replace(/\bhip\b/g,"HIP");
  const bySlug=new Map(gallery.map(p=>[p.slug,p]));
  const branchLabels={AM:"Additive",conventional:"Conventional",all:"All routes"};
  const shelfFields={q:"profileSearch",family:"shelfFamily",property:"shelfProperty",
    process:"shelfProcess",state:"shelfState",min:"shelfMin",max:"shelfMax"};
  let restricted=null;
  const allKeys=G.keys.filter(k=>Object.hasOwn(G.units,k)).filter(k=>gallery.some(p=>p.properties.includes(k)));
  const shelfAnalysis=()=>{
    const name=textValue("shelfProperty");
    return name.startsWith("analysis:")?G.analyses[name.slice(9)]:null;
  };
  const shelfKey=()=>shelfAnalysis()?.[0]||textValue("shelfProperty").replace(/^nominal:/,"");
  const nominalFilter=()=>textValue("shelfProperty").startsWith("nominal:");
  const choice=p=>p.info.alloy+" · "+p.info.route+" · "+labelText(p.info.treatment)+" · "+p.id;
  const fmtRange=({intervals_K,points_K})=>[
    ...intervals_K.map(([a,b])=>a+"–"+b+" K"),points_K.length?points_K.join(", ")+" K":""
  ].filter(Boolean).join(" / ");
  const allGrades=G.grades.map(a=>option(a,a)).join("");
  const textValue=id=>el(id).value.trim();
  const validNumber=text=>text!==""&&Number.isFinite(Number(text))&&decimalKey(text)===decimalKey(String(Number(text)));
  const windowOf=(a,b)=>{
    const x=textValue(a),y=textValue(b);
    return validNumber(x)&&validNumber(y)&&Number(x)>=0&&Number(y)>=Number(x)?[+x,+y]:null;
  };
  let branch="AM", grade="",basket=[],view=[],prop="",currentK=null,lastEntry=null;
  let savedScroll=0,lastReport=null,extraKeys=false;
  const fieldOptions=(values,label,render=v=>labelText(v))=>
    option("",label)+uniq(values).sort((a,b)=>render(a).localeCompare(render(b))).map(v=>option(v,render(v))).join("");
  function swatchStyle(idx){
    if(idx>=12){
      const n=idx-12;
      return `--texture:var(--finishes);--size:300% 200%;--ratio:1;--left:${(n%3)*50}%;--top:${Math.floor(n/3)*100}%`;
    }
    return `--left:${(idx%4)*100/3}%;--top:${Math.floor(idx/4)*50}%`;
  }
  function setLocation(target,replace=false){
    if(location.hash!=="#"+target)history[replace?"replaceState":"pushState"](null,"","#"+target);
  }
  function shelfLocation(){
    const args=new URLSearchParams();
    if(grade)args.set("alloy",grade);
    if(restricted)args.set("ids",[...restricted].join(","));
    for(const [k,id] of Object.entries(shelfFields))if(textValue(id))args.set(k,textValue(id));
    return branch+(args.size?"?"+args:"");
  }
  function clearFilters(){
    restricted=null;
    for(const control of Object.values(shelfFields))el(control).value="";
  }
  function showGallery(detail){
    for(const name of ["gallery","matrix","lookup"]){
      el(name+"View").hidden=name!=="gallery";
      el(name+"Tab").setAttribute("aria-pressed",String(name==="gallery"));
    }
    el("profileDetail").hidden=!detail;
    el("shelf").hidden=detail;
  }
  function showShelf(update=true,restore=false){
    showGallery(false);
    renderShelf();
    if(update)setLocation(shelfLocation());
    window.scrollTo(0,restore?savedScroll:0);
    if(restore&&lastEntry){
      const button=Array.from(document.querySelectorAll("[data-open]")).find(n=>n.dataset.open===lastEntry);
      button?.focus({preventScroll:true});
    }
  }
  function searchScope(input){
    const q=input.toLowerCase().replace(/[-_‐‑–\s]+/gu,"");
    if(!q)return null;
    const idx=G.search;
    const get=(index,k)=>Object.hasOwn(index,k)?index[k]:null;
    const exact=get(idx.families,q)||get(idx.exact,q);
    if(exact)return new Set(exact);
    const scoped=(a,r,s)=>new Set(gallery.filter(p=>
      (!a||p.info.alloy===a)&&(!r||idx.processes[r].includes(p.id))&&
      (!s||idx.treatments[s].includes(p.id))).map(p=>p.id));
    for(const word of Object.keys(idx.grades).sort((a,b)=>b.length-a.length)){
      const a=idx.grades[word];
      if(q===word)return scoped(a);
      if(q.startsWith(word)){
        const state=get(idx.states,q.slice(word.length));
        if(state)return scoped(a,null,state);
      }
      for(const [token,route] of Object.entries(idx.routes)){
        for(const pattern of [word+token,token+word]){
          if(q===pattern)return scoped(a,route);
          if(q.startsWith(pattern)){
            const state=get(idx.states,q.slice(pattern.length));
            if(state)return scoped(a,route,state);
          }
        }
      }
    }
    const state=get(idx.states,q);
    return state?scoped(null,null,state):null;
  }
  function filtered(){
    const input=textValue("profileSearch"),q=clean(input);
    const exact=searchScope(input);
    const family=textValue("shelfFamily"),key=shelfKey(),state=textValue("shelfState");
    const process=textValue("shelfProcess"),test=Object.hasOwn(testKinds,key),required=shelfAnalysis();
    const range=textValue("shelfMin")||textValue("shelfMax")?windowOf("shelfMin","shelfMax"):undefined;
    if(range===null)return null;
    return gallery.filter(p=>{
      const c=p.info;
      if(restricted&&!restricted.has(p.slug))return false;
      if((branch!=="all"&&branch!==c.process)||(grade&&grade!==c.alloy)||(family&&family!==c.family)||
          (key&&!test&&!(nominalFilter()?c.nominal_properties:c.properties).includes(key))||(state&&state!==c.treatment)||(process&&process!==c.route)||
          (test?!hasTest(p,key,range):range&&(nominalFilter()||!engine.supports(p,key,range))))return false;
      if(required&&(range?!required.every(k=>engine.supports(p,k,range)):!engine.shared(p,required).length))return false;
      if(!q)return true;
      if(exact)return exact.has(p.id);
      return [p.id,c.name,c.state,c.temper,c.form,c.surface,c.manufacturer,c.orientation,
        ...G.aliases[c.alloy],...c.aliases,...c.sources,c.route,c.treatment,c.alloy+c.temper,
        c.alloy+c.route+c.treatment,c.alloy+c.process].some(v=>v&&clean(v).includes(q));
    });
  }
  function openGrade(a){
    if(!a)restricted=null;
    grade=a;
    showShelf();
    el("shelfHeading").focus({preventScroll:true});
  }
  const rangeTestWarning=()=>Object.hasOwn(testKinds,textValue("shelfProperty"))&&textValue("shelfMin")&&textValue("shelfMax");
  function renderShelf(){
    for(const b of el("branches").children)b.setAttribute("aria-pressed",String(branch===b.dataset.branch));
    const results=filtered();
    el("shelfHeading").textContent=grade||"Materials field guide";
    el("backGrades").hidden=!grade;
    el("shelfCaption").textContent=grade?"Choose one condition or select up to four to compare.":
      "Choose a metal, then select a treatment to see its properties.";
    el("shelfChange").textContent=results===null?"Enter both endpoints in kelvin, from low to high.":
      results.length?"":"No matching conditions. Try all routes or clear a filter.";
    el("cardCount").textContent=results?count(results.length)+" conditions":"";
    if(rangeTestWarning()&&results&&!results.length)el("shelfChange").textContent="Mechanical tests are discrete. Clear the range or enter the same temperature twice for an exact point.";
    if(nominalFilter()&&(textValue("shelfMin")||textValue("shelfMax")))el("shelfChange").textContent="Nominal reports have no test temperature. Clear both range fields to see them.";
    const required=shelfAnalysis(),span=windowOf("shelfMin","shelfMax");
    if(required&&results?.length){
      el("shelfChange").textContent=required.join(" + ")+" on one condition "+
        (span?"across "+span.join("–")+" K.":"at a shared temperature. Add a range for continuous coverage.");
    }
    const group=results||[];
    const cards=el("metalCards"),list=el("conditionList");
    cards.hidden=!!grade;list.hidden=!grade;
    cards.replaceChildren();list.replaceChildren();
    if(!grade){
      for(const alloy of G.grades){
        const rows=group.filter(p=>p.info.alloy===alloy);
        if(!rows.length)continue;
        const first=rows.find(p=>p.process==="AM")||rows[0];
        const numeric=rows.filter(p=>p.properties.length).length;
        const keys=required||(nominalFilter()?[shelfKey()]:allKeys.filter(k=>rows.some(p=>p.properties.includes(k))));
        const card=document.createElement("div");
        card.className="metal-case";card.dataset.process=first.process;
        card.innerHTML=`<button type="button" class="metal-card" data-alloy="${escape(alloy)}">
          <span class="swatch" style="${swatchStyle(G.textures[first.id])}" aria-hidden="true"></span>
          <span class="card-main"><span class="card-top">${escape(alloy)}<span aria-hidden="true">↗</span></span>
          <span class="card-bottom"><span class="card-family">${escape(first.info.family)}</span>
            ${rows.length} condition${rows.length!==1?"s":""} · ${numeric} with temperature data</span>
          <span class="card-reading">${keys.length?keys.slice(0,6).map(k=>`<code>${escape(k)}</code>`).join("")+(keys.length>6?" +"+(keys.length-6):""):"Source records only"}</span>
          </span></button>`;
        card.firstElementChild.onclick=()=>openGrade(alloy);
        cards.append(card);
      }
    }else{
      const sort=(a,b)=>Number(!a.properties.length)-Number(!b.properties.length)||
        Number(!a.properties.includes("k"))-Number(!b.properties.includes("k"))||
        a.info.route.localeCompare(b.info.route)||a.info.treatment.localeCompare(b.info.treatment)||a.id.localeCompare(b.id);
      for(const p of group.sort(sort)){
        const c=p.info, active=basket.includes(p);
        const filter=shelfKey();
        const code=Object.hasOwn(testKinds,filter)?"":filter||(p.properties.includes("k")?"k":p.properties[0]);
        const d=nominalFilter()?specific(p,filter).find(d=>d.method==="nominal"):null;
        const value=d?shortNumber(d.values[0]*G.factors[d.key][d.unit]*G.scale[filter],d)+" "+G.units[filter][2]:"";
        const support=d?"Nominal · "+(digitized(d)?"≈ ":"")+value:p.series.filter(d=>d.selection_keys.includes(code)&&d.temperatures.length).map(d=>d.support).join(" / ");
        const domain=required?engine.shared(p,required):[];
        const joint=span?[span]:domain;
        const summary=required?required.join(" + ")+" · "+joint.slice(0,3).map(([a,b])=>(a===b?a:a+"–"+b)+" K").join(" / ")+
          (joint.length>3?" +"+(joint.length-3):"")+
          (!span&&p.series.some(d=>required.includes(d.key)&&d.breakpoints_K.length)?" · check jumps":""):"";
        const item=document.createElement("div");
        item.className="record-item panel";
        const descriptor=uniq([clean(c.state)===clean(c.treatment)?"":c.state,c.orientation,c.surface,c.form].filter(v=>v&&v!=="unknown")).join(" · ");
        item.innerHTML=`<button type="button" class="row-open" data-open="${escape(p.id)}">
          <span><strong>${escape(c.route)} · ${escape(labelText(c.treatment))}</strong>
          <span class="description">${escape(descriptor)}</span><code>${escape(p.id)}</code></span>
          <span class="row-domains"><strong>${escape(required?summary:code?code+" · "+support:(testSummary(p)||(c.nominal_properties.length?"Nominal values":"Evidence only")))}</strong>
          <span class="subtle">${escape((nominalFilter()?c.nominal_properties:p.properties).join(" · ")||c.nominal_properties.join(" · "))}</span>
          <span class="subtle">${escape(c.sources.join(", "))} · ${escape(c.kind)}${p.series.some(d=>d.method==="handbook")?" · theoretical density":""}${c.held?" · "+c.held+" held":""}</span></span></button>
          <button type="button" class="border" data-add="${escape(p.id)}" aria-pressed="${active}" aria-label="Compare ${escape(p.id)}">${active?"✓ Selected":"+ Compare"}</button>`;
        item.querySelector("[data-open]").onclick=()=>openRecords([p],code,required?joint[0][0]:null);
        item.querySelector("[data-add]").onclick=()=>toggleCompare(p);
        list.append(item);
      }
    }
    if(results&&!results.length){
      const reset=document.createElement("button");
      reset.textContent="Clear filters and show all routes";reset.type="button";reset.className="link";
      reset.onclick=()=>{branch="all";clearFilters();showShelf();};
      el("shelfChange").append(" ",reset);
    }
    renderBasket();
  }
  function toggleCompare(p){
    basket=basket.includes(p)?basket.filter(v=>v!==p):basket.length<4?[...basket,p]:basket;
    renderBasket();
  }
  function renderBasket(){
    el("compareTray").hidden=basket.length===0;
    el("chosenNames").innerHTML=basket.map(p=>`<button type="button" data-remove="${escape(p.id)}" aria-label="Remove ${escape(p.id)}">${escape(p.id)} ×</button>`).join("");
    el("chosenNames").querySelectorAll("button").forEach(n=>n.onclick=()=>toggleCompare(engine.byId.get(n.dataset.remove)));
    el("compareNow").disabled=basket.length<2;
    el("compareNow").textContent="Compare ("+basket.length+"/4)";
    el("conditionList").querySelectorAll("[data-add]").forEach(n=>{
      const active=basket.includes(engine.byId.get(n.dataset.add));
      n.setAttribute("aria-pressed",String(active));
      n.textContent=active?"✓ Selected":"+ Compare";
      n.disabled=!active&&basket.length>=4;
    });
  }
  function fine(visible){
    el("fineFilters").hidden=!visible;
    el("refine").setAttribute("aria-expanded",String(visible));
  }
  function restoreShelf(target,args){
    grade=args.get("alloy")||"";
    if(!G.grades.includes(grade))grade="";
    branch=target==="stock"?"conventional":Object.hasOwn(branchLabels,target)?target:"AM";
    clearFilters();
    if(args.has("ids"))restricted=new Set(args.get("ids").split(","));
    let invalid=false;
    for(const [k,id] of Object.entries(shelfFields)){
      el(id).value=(args.get(k)||"").slice(0,128);
      if(el(id).selectedIndex===-1){el(id).selectedIndex=0;invalid=true;}
    }
    fine(["min","max","state","process"].some(k=>args.has(k)));
    showShelf(false);
    if(invalid)el("shelfChange").textContent="A saved filter is unavailable in this version. Check the remaining filters.";
  }
  function resetShelf(){
    grade="";branch="AM";basket=[];clearFilters();fine(false);showShelf();
  }
  function setDetailLocation(replace=true){
    const args=new URLSearchParams();
    if(prop)args.set("property",prop);
    if(currentK!==null)args.set("K",String(currentK));
    if(el("profileScale").value!=="K")args.set("scale",el("profileScale").value);
    if(el("unitScale").value==="si")args.set("units","si");
    if(!el("rateSection").hidden){
      for(const k of ["rateTemp","rateKey","rateProbe"])args.set(k,textValue(k));
    }
    view.slice(1).forEach(p=>args.append("with",p.slug));
    view.forEach((p,i)=>{
      if(curves(p).length>1&&selectedSpecimens.has(p.id))args.set("s"+i,selectedSpecimens.get(p.id));
    });
    setLocation("material/"+view[0].slug+(args.size?"?"+args:""),replace);
  }
  const specific=(p,k)=>p.series.filter(d=>d.selection_keys.includes(k));
  const activeKeys=()=>G.keys.filter(k=>Object.hasOwn(G.units,k)).filter(k=>view.some(p=>specific(p,k).length));
  const spanLabel=p=>uniq([p.info.route,labelText(p.info.treatment),p.info.kind]).join(" · ");
  const pinned=p=>`<span class="pin" style="--series:${colors[view.indexOf(p)]}">${escape(p.id)}</span>`;
  const xScale=()=>el("profileScale").value;
  const knots=()=>uniq(view.flatMap(p=>specific(p,prop).flatMap(d=>[...d.temperatures,...d.breakpoints_K]))).sort((a,b)=>a-b);
  const chooseTemperature=()=>{
    const candidates=uniq([298.15,77,293,500,...knots()]);
    let best=0,t=null;
    for(const x of candidates){
      const score=view.filter(p=>engine.read(p,prop,x)).length;
      if(score>best){best=score;t=x;}
      if(score===view.length)break;
    }
    return t;
  };
  function formatT(t){
    const record=view.map(p=>engine.read(p,prop,t)).find(Boolean);
    return String(engine.display(t,xScale(),record?.d));
  }
  const symbols=key=>el("unitScale").value==="si"?unit(G.si[key]):G.units[key][2];
  const shown=(key,y)=>el("unitScale").value==="si"?y:y*G.scale[key];
  const digitized=d=>d.input_basis.some(b=>["digitized","digitized_derived","chart_estimate","digitized_fit"].includes(b));
  function readingText(key,r){
    if(!r)return "—";
    return (digitized(r.d)?"≈ ":"")+shortNumber(shown(key,r.si),r.d)+" "+symbols(key);
  }
  function selectProperty(k,temperature,reset=false){
    prop=k;
    el("smallProperty").value=k;
    const ts=knots();
    currentK=ts.length?(temperature??chooseTemperature()):null;
    for(const id of ["sampleT","profileScale","showPoints"])el(id).closest("label").hidden=!ts.length;
    el("scalarPanel").classList.toggle("no-thermal-axis",!ts.length);
    el("knots").innerHTML=ts.map(t=>option(formatT(t),t+" K")).join("");
    el("sampleT").disabled=!ts.length;
    el("sampleT").value=currentK===null?"":formatT(currentK);
    el("previewChange").textContent="";
    el("saveCSV").disabled=!k;
    if(k){
      el("showUncertainty").disabled=!view.some(p=>specific(p,k).some(d=>d.relative_uncertainty!=null||d.lower_95_model||d.evidence.flat().some(e=>e.uncertainty_SI!=null)));
      el("showPoints").disabled=!view.some(p=>specific(p,k).some(d=>d.values.length&&d.temperatures.length));
    }
    if(reset)setDetailLocation();
    drawReadings();drawGraph();renderEvidence();
  }
  function openRecords(items,key,temperature=null,restore=false){
    if(!items.length||items.length>4||items.some(p=>!p)||new Set(items).size!==items.length)
      return unavailable("Choose one to four distinct material conditions.");
    if(!el("shelf").hidden){savedScroll=window.scrollY;lastEntry=items[0].id;}
    if(!restore&&!view.some(p=>ratesFor(p).length)){
      el("rateTemp").value="hot";el("rateKey").value="sigma_y_02";el("rateProbe").value="0.000083";
    }
    view=items;
    const p=items[0],c=p.info;
    showGallery(true);
    const multiple=view.length>1;
    el("chosenTexture").style.cssText=swatchStyle(G.textures[p.id]);
    el("branchName").textContent=multiple?view.length+" selections":c.family+" / "+c.alloy;
    el("profileLabel").textContent=multiple?"Condition comparison":spanLabel(p);
    el("profileName").textContent=multiple?uniq(items.map(r=>r.info.alloy)).join(" / "):c.name;
    el("profileSummary").textContent=multiple?"Each series keeps its own process, temperature range and source.":c.state;
    el("comparisonList").innerHTML=view.map(x=>`<div>${pinned(x)}${multiple?`<button type="button" class="link" data-drop="${escape(x.id)}" aria-label="Remove ${escape(x.id)}">×</button>`:""}</div>`).join("");
    el("comparisonList").querySelectorAll("[data-drop]").forEach(b=>{
      b.onclick=()=>openRecords(view.filter(v=>v.id!==b.dataset.drop),prop,currentK);
    });
    el("relatedLabel").hidden=items.length===4;
    el("relatedProfile").innerHTML=option("","Add a condition…")+
      [true,false].map(same=>{
        const group=gallery.filter(g=>(g.info.alloy===c.alloy)===same&&!items.includes(g));
        if(!group.length)return "";
        group.sort((a,b)=>Number(!a.properties.includes(key))-Number(!b.properties.includes(key))||
          Number(!a.properties.length)-Number(!b.properties.length)||a.id.localeCompare(b.id));
        return `<optgroup label="${same?escape(c.alloy):"Other alloys"}">${group.map(v=>option(v.id,choice(v))).join("")}</optgroup>`;
      }).join("");
    const keys=activeKeys();
    el("smallProperty").innerHTML=keys.length?keys.map(k=>option(k,keyName(k))).join(""):option("","Evidence only");
    el("smallProperty").disabled=!keys.length;
    const eligible=keys.filter(k=>view.some(p=>p.properties.includes(k)));
    const preferred=eligible.find(k=>view.every(p=>p.properties.includes(k)))||eligible[0]||keys[0]||"";
    const selected=keys.includes(key)?key:preferred;
    prepareTests();
    selectProperty(selected,temperature);
    if(!restore)setDetailLocation(false);
    el("checkCondition").textContent=multiple?"Check first condition":"Check coverage";
    el("railHelp").textContent=multiple?"Values in this column refer to the first condition. Select a property to compare.":
      "A dash marks an unsupported temperature. Nominal results have no assigned temperature.";
    window.scrollTo(0,0);el("profileName").focus({preventScroll:true});
  }
  function currentReading(p,k){
    return currentK===null?null:engine.read(p,k,currentK);
  }
  function drawReadings(){
    const first=view[0];
    el("railTemp").textContent=currentK===null?"":shortNumber(currentK)+" K";
    const host=el("propertyChoices");
    host.innerHTML=activeKeys().map(k=>{
      const r=currentReading(first,k);
      const text=first.info.nominal_properties.includes(k)&&!first.properties.includes(k)?"Nominal":readingText(k,r);
      return `<button type="button" data-prop="${k}" aria-pressed="${prop===k}"><span class="prop-title">${escape(keyName(k))}</span>
        <span class="property-reading"><code>${k}</code><strong>${escape(text)}</strong></span></button>`;
    }).join("")||'<p class="note">There is no temperature table for this condition. See the source records.</p>';
    host.querySelectorAll("button").forEach(button=>{
      button.onclick=()=>{
        selectProperty(button.dataset.prop,currentK,true);
        host.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
      };
    });
    const traces=view.map(p=>currentReading(p,prop));
    const label=r=>({linear:"Linear interpolation",point:"Source point",secant:"Mean expansion model",equation:"Source equation",
      polynomial:"Published fit",ln_polynomial:"Published fit",rebased_power:"Rebased expansion fit",handbook:"Handbook fit"})[r.method]||r.method;
    el("propertyHeading").innerHTML=view.map((p,i)=>{
      const r=traces[i],ds=specific(p,prop);
      const nominal=ds.find(d=>!d.temperatures.length);
      const only=nominal&&!ds.some(d=>d.temperatures.length);
      const nominalValue=only?{d:nominal,si:nominal.values[0]*G.factors[nominal.key][nominal.unit]}:null;
      const why=only?"Nominal · no temperature":!ds.length?"No numerical table":currentK===null?"No probe":"Outside support";
      const spread=r&&r.d.relative_uncertainty!=null?
        {uncertainty_SI:Math.abs(r.si)*r.d.relative_uncertainty,uncertainty_kind:r.d.relative_uncertainty_kind}:
        r&&r.index>=0?r.d.evidence[r.index]?.find(e=>e.uncertainty_SI!=null):only?nominal.evidence[0]?.[0]:null;
      const basis=r&&r.d.origin==="survey_model"?"Survey model":r&&r.d.origin.endsWith("model")?"Simulation input":r?uniq(r.d.input_basis.map(labelText)).join(" / "):"";
      const caption=only?[why,nominal.source.identifier,spread?.n?"n = "+spread.n:""].filter(Boolean).join(" · "):r?uniq([...(basis.toLowerCase()===label(r).toLowerCase()?[]:[basis]),label(r),r.d.source.identifier].filter(Boolean)).join(" · "):why;
      const value=readingText(prop,r||nominalValue);
      return `<div class="probe-reading" style="--series:${colors[i]}">
        ${view.length>1?`<strong class="probe-label">${i+1} · ${escape(p.info.alloy+" · "+labelText(p.info.treatment))}</strong>`:""}<div class="big-value">${escape(value)}</div><div class="subtle">${escape(caption)}</div>
        ${nominal&&!only?`<p>Also reported without a temperature · ${escape(readingText(prop,{d:nominal,si:nominal.values[0]*G.factors[nominal.key][nominal.unit]}))}</p>`:""}
        ${r?.lower95!=null?`<p>95% lower fit limit · ${escape(shortNumber(shown(prop,r.lower95)))} ${escape(symbols(prop))}${r.lower95<0?" · nonphysical":""}</p>`:""}
        ${spread?.uncertainty_SI!=null?`<p>± ${escape(shortNumber(shown(prop,spread.uncertainty_SI)))} ${escape(symbols(prop))} · ${escape(spread.uncertainty_kind)}</p>`:""}
        ${view.length>1?`<code>${escape(p.id)}</code>`:""}</div>`;
    }).join("");
    const snippets=["import opensolids as osl"];
    for(const [i,p] of view.entries()){
      const name=view.length>1?"m"+(i+1):"m";
      snippets.push(`${name} = osl.get("${p.id}")`);
      if(traces[i]){
        const units=el("unitScale").value==="si"?"":`, units="${G.units[prop][1]}"`;
        snippets.push(`print(${name}.estimate("${prop}", ${currentK}${units}))`);
      }else if(p.info.nominal_properties.includes(prop)&&!p.properties.includes(prop)){
        const units=el("unitScale").value==="si"?"":`, units="${G.units[prop][1]}"`;
        snippets.push(`print(${name}.nominal("${prop}"${units}))`);
      }
      else snippets.push(prop&&currentK!==null?`print(${name}.at(${currentK}))`:`print(${name}.describe())`);
      if(G.tensors[p.id]&&/^C\d+_dynamic$/.test(prop))snippets.push(`print(${name}.dynamic_stiffness(units="${el("unitScale").value==="si"?"Pa":"GPa"}").matrix)`);
      if(p.info.nominal_properties.includes(prop)&&p.properties.includes(prop)){
        const units=el("unitScale").value==="si"?"":`, units="${G.units[prop][1]}"`;
        snippets.push(`print(${name}.nominal("${prop}"${units}))`);
      }
    }
    el("quickSnippet").textContent=snippets.join("\n");
  }
  function observeTemperature(){
    const text=textValue("sampleT"),n=Number(text),scale=xScale();
    const valid=validNumber(text)&&n>=({K:0,degC:-273.15,degF:-459.67})[scale];
    el("previewChange").textContent=valid?"":"Use a finite temperature at or above absolute zero. Keep the scale separate.";
    if(valid){
      const source=view.map(p=>engine.read(p,prop,n,scale)).find(Boolean);
      currentK=source?.t??engine.kelvin(n,scale,specific(view[0],prop)[0]);
      if(!Number.isFinite(currentK))currentK=null;
    }else currentK=null;
    drawReadings();drawGraph();if(valid)setDetailLocation();
  }
  function renderEvidence(){
    const host=el("datasets");
    host.innerHTML=view.map(p=>{
      const c=p.info;
      const steps=c.steps.map(s=>[s.operation,s.temperature_K!=null?s.temperature_K+" K":"",
        s.duration_s!=null?s.duration_s+" s":"",s.cooling,s.details].filter(Boolean).join(" · "));
      const reports=c.observations.map(id=>`<button type="button" class="link" data-observation="${escape(id)}">Specimens · ${escape(id)} →</button>`);
      const refs=c.references.map(id=>`<button type="button" class="link" data-reference="${escape(id)}">Exact record · ${escape(id)} →</button>`);
      const sections=specific(p,prop).map(d=>{
        const s=d.source;
        const basis=uniq(d.input_basis).join(", ");
        const extent=d.method==="nominal"?readingText(prop,{d,si:d.values[0]*G.factors[d.key][d.unit]})+" · No assigned temperature":d.support;
        const trace=d.evidence.flat();
        const uncertainty=uniq([d.relative_uncertainty_kind,d.lower_95_model?.kind,...trace.map(e=>e.uncertainty_kind)].filter(Boolean));
        const definition=uniq(trace.map(e=>e.yield_definition).filter(Boolean));
        const notes=uniq(trace.flatMap(e=>[e.notes,e.reading_allowance]).filter(Boolean));
        return `<div class="dataset-entry"><h3>${external(s.url,s.identifier)}</h3>
          <p>${escape(extent)} · ${escape(d.method)} · ${escape(basis)}</p>
          ${d.breakpoints_K.length?`<p>Separate branches at ${d.breakpoints_K.join(", ")} K</p>`:""}
          ${d.reference_K!==null?`<p>${d.key==="enthalpy"?"Enthalpy reference":"Reference length"} at ${d.reference_K} K</p>`:""}
          <p>${escape(s.locator)}</p>
          ${definition.map(v=>paragraph("Definition",v)).join("")}
          ${uncertainty.map(v=>paragraph("Reported spread",v)).join("")}
          <details><summary>Evidence and terms</summary>
          ${paragraph("Publication",d.citation)}${paragraph("Method",s.test_method)}
          ${paragraph("Source note",s.notes)}
          ${d.method==="nominal"?nominalEvidence(trace):""}
          ${notes.map(v=>paragraph("Notes",v)).join("")}
          ${paragraph("Original unit",d.unit)}${paragraph("DOI",d.doi)}
          ${paragraph("Data terms",d.rights)}${d.rights_url?external(d.rights_url,"Source terms and context"):""}
          ${paragraph("Source hash",d.source_sha256)}${paragraph("Digest scope",d.source_hash_basis)}
          ${paragraph("Numerical hash",d.numerical_hash)}${paragraph("Dataset hash",d.dataset_hash)}
          </details></div>`;
      });
      return `<article class="panel history-block"><div class="line"><h2>${escape(c.alloy)} · ${escape(c.route)}</h2>
        <button type="button" class="link" data-check="${escape(p.id)}">Check range →</button></div>
        ${pinned(p)}<p>${escape(c.state)}</p>
        ${c.held?`<p class="caution">${c.held} held results excluded from calculations</p>`:""}
        ${tensorPanel(p,prop)}${sections.join("")||(p.tests||ratesFor(p).length?"":'<p>No numerical dataset for this selection. See the source records.</p>')}
        <details><summary>Process, orientation and compatibility</summary>
        <dl>${[["Treatment",labelText(c.treatment)],["Temper",c.temper],["Product form",c.form],["Process variant",c.variant],
          ["Build direction",c.build_direction],["Specimen orientation",c.orientation],["Grain orientation",c.grain_orientation],
          ["Manufacturer",c.manufacturer],["Reported designation",c.reported_designation],["Composition",c.composition],["Surface",c.surface],
          ["Prior exposure",c.prior_exposure],["Working history",c.work_history],["Relative density",c.relative_density],
          ["Porosity",c.porosity],...Object.entries(c.parameters),...steps.map((s,i)=>["Step "+(i+1),s]),
          ["Compatibility",c.compatibility],["Details",c.details],["Revision",p.revision]].map(([k,v])=>kv(k,v)).join("")}</dl>
        </details>
        ${c.transitions.map(t=>paragraph(t.event,t.minimum_K+"–"+t.maximum_K+" K · "+t.details+" · "+t.locator)).join("")}
        ${c.limits.length?`<details><summary>Supplier specification limits</summary>${c.limits.map(s=>paragraph(s.property,s.side+" "+s.value+" "+s.unit+" · "+s.scope+" · "+s.locator)).join("")}</details>`:""}
        ${c.evidence_properties.length?paragraph(ratesFor(p).length?"Rate-dependent fields":"Observed fields",c.evidence_properties.join(", ")):""}
        <div class="source-links">${refs.concat(reports).join("")}</div></article>`;
    }).join("");
    host.querySelectorAll("[data-reference]").forEach(n=>n.onclick=()=>browse({term:n.dataset.reference,kind:"reference"}));
    host.querySelectorAll("[data-observation]").forEach(n=>n.onclick=()=>browse({term:n.dataset.observation,kind:"observation"}));
    host.querySelectorAll("[data-check]").forEach(n=>n.onclick=()=>openCoverage(engine.byId.get(n.dataset.check)));
  }

  function lineSegments(d){
    if(!d.temperatures.length||d.method==="point")return [];
    if(d.method==="linear")return [d.temperatures];
    const cuts=[d.temperatures[0],...d.breakpoints_K,d.temperatures.at(-1)];
    const pieces=[];
    for(let j=1;j<cuts.length;j++){
      const a=(j>1&&d.method==="handbook")?neighbor(cuts[j-1],true):cuts[j-1];
      const b=(j<cuts.length-1&&d.method!=="handbook")?neighbor(cuts[j],false):cuts[j];
      // New path for each branch. Never interpolate screen samples for a probe.
      const grid=Array.from({length:399},(_,i)=>a+(b-a)*(i+1)/400);
      pieces.push([a,...grid,b]);
    }
    return pieces;
  }
  function drawGraph(){
    if(el("profileDetail").hidden||el("galleryView").hidden)return;
    const host=el("graph"),foot=el("graphKey"),scale=xScale();
    const points=[],groups=[],markers=[],variable=new Set();
    let hasBand=false;
    const showSpread=el("showUncertainty").checked;
    for(const [index,p] of view.entries()){
      for(const d of specific(p,prop)){
        if(!d.temperatures.length)continue;
        const color=colors[index];
        const lines=lineSegments(d).map(ts=>ts.map(t=>[t,shown(prop,engine.value(d,t).si)]));
        points.push(...lines.flat());
        if(showSpread&&d.relative_uncertainty!=null){
          for(const [t,v] of lines.flat())points.push([t,v*(1-d.relative_uncertainty)],[t,v*(1+d.relative_uncertainty)]);
        }
        const lower=showSpread&&d.lower_95_model?
          lines.map(line=>line.map(([t])=>[t,shown(prop,engine.value(d,t).lower95)])):[];
        points.push(...lower.flat());
        const tested=d.values.length?d.temperatures.map((t,i)=>{
          const r=engine.value(d,t),v=shown(prop,r.si);
          const evidence=d.evidence[i]||[],e=evidence.length===1?evidence[0]:null;
          const spread=e?.uncertainty_SI!=null?shown(prop,e.uncertainty_SI):null;
          if(showSpread&&spread!==null){
            points.push([t,v+spread],[t,v-spread]);
            variable.add(e.uncertainty_kind||"Undefined spread");
          }
          points.push([t,v]);
          return {t,v,spread,kind:e?.uncertainty_kind};
        }):[];
        markers.push(...tested.map(pt=>pt.t));
        groups.push({lines,lower,tested,d,color,p,index});
      }
    }
    if(!points.length){
      drawNominal(host,foot,showSpread);return;
    }
    const label=keyName(prop)+(symbols(prop)?" · "+symbols(prop):"");
    const {svg,X,Y,width,left,right,top,bottom,inverse}=plotGrid(host,points,scale,t=>inScale(t,scale),label);
    const coords=points=>points.map(([x,y])=>X(x).toFixed(3)+","+Y(y).toFixed(3)).join(" ");
    const paint=[];
    for(const {lines,lower,tested,d,color,p,index} of groups){
      for(const limit of lower)svg.push(`<polyline data-lower-limit="${p.slug}" points="${coords(limit)}" fill="none" stroke="${color}" stroke-width="1.5" opacity=".85" stroke-dasharray="4 4"><title>${escape(d.lower_95_model.kind)}</title></polyline>`);
      // Each fit segment carries a separate reported method uncertainty.
      if(showSpread&&d.relative_uncertainty!=null)for(const line of lines){
        const area=[...line.map(([t,v])=>[t,v*(1+d.relative_uncertainty)]),
          ...line.map(([t,v])=>[t,v*(1-d.relative_uncertainty)]).reverse()];
        svg.push(`<polygon data-band="${p.slug}" points="${coords(area)}" fill="${color}" opacity=".14"><title>${escape(d.relative_uncertainty_kind)}</title></polygon>`);
        hasBand=true;
      }
      // Tabulated bands are permitted only for a documented relative method limit
      // on every knot of a linear table. All other ± values stay at knots.
      if(showSpread&&d.method==="linear"&&tested.length>1&&tested.every(item=>{
        const limit=/^(\d+(?:\.\d+)?)% method limit/.exec(item.kind||"");
        return limit&&item.kind===tested[0].kind&&item.spread!==null&&
          Math.abs(item.spread-item.v*Number(limit[1])/100)<=Math.abs(item.v)*1e-9;
      })){
        const area=[...tested.map(m=>[m.t,m.v+m.spread]),...tested.map(m=>[m.t,m.v-m.spread]).reverse()];
        svg.push(`<polygon data-band="${p.slug}" points="${coords(area)}" fill="${color}" opacity=".14"/>`);
        hasBand=true;
      }
      for(const line of lines)svg.push(`<polyline data-curve="${p.slug}" points="${coords(line)}" fill="none" stroke="${color}" stroke-width="2.6" stroke-dasharray="${["none","9 3","3 3","13 4 2 4"][index]}" stroke-linejoin="round"/>`);
      for(const {t,v,spread,kind} of tested){
        const x=X(t),y=Y(v),show=el("showPoints").checked||d.method==="point";
        if(showSpread&&spread!==null){
          const lo=Y(v-spread),hi=Y(v+spread);
          paint.push(`<path data-spread="${t}" d="M${x} ${lo}V${hi}m-4 0h8M${x-4} ${lo}h8" stroke="${color}" stroke-width="1.3"><title>${escape(kind)}</title></path>`);
        }
        if(show){
          const tooltip=p.id+" · "+t+" K · "+shortNumber(v,d)+" "+symbols(prop)+(spread==null?"":" ± "+shortNumber(spread)+" · "+kind);
          const shape=index%2?'<rect x="-3.6" y="-3.6" width="7.2" height="7.2"/>':'<circle r="3.7"/>';
          paint.push(`<g data-k="${t}" transform="translate(${x} ${y})" fill="${digitized(d)?color:"#fffefa"}" stroke="${color}" stroke-width="1.9"><title>${escape(tooltip)}</title>${shape}</g>`);
        }
      }
    }
    svg.push(...paint);
    if(currentK!==null&&X(currentK)>=left&&X(currentK)<=right){
      svg.push(`<path pointer-events="none" stroke="#25455c" stroke-dasharray="3 3" d="M${X(currentK)} ${top}V${bottom}"/>`);
      for(const [i,p] of view.entries()){
        const r=currentReading(p,prop);
        if(r)svg.push(`<circle pointer-events="none" cx="${X(currentK)}" cy="${Y(shown(prop,r.si))}" r="5.4" fill="${colors[i]}" stroke="white" stroke-width="1.8"/>`);
      }
    }
    svg.push("</svg>");
    host.innerHTML=`<div class="plot-label">${escape(label)}</div>`+svg.join("");
    foot.textContent="Click the plot to probe. "+(groups.some(g=>g.d.method==="point")?"Isolated markers have no support between tests. ":"")+
      (groups.some(g=>digitized(g.d))?"Filled points are approximate chart readings. ":"")+
      (groups.some(g=>g.lower.length)?"Fine dashed lines show one-sided 95% lower regression limits. These are statistical bounds only. ":"")+
      (hasBand?"Bands show the reported method uncertainty. ":"")+
      (variable.size?"Error bars at knots · "+[...variable].join(" / "):"");
    host.onclick=event=>{
      const chart=host.querySelector("svg"),bounds=chart.getBoundingClientRect();
      if(!chart.contains(event.target))return;
      const x=(event.clientX-bounds.left)*width/bounds.width;
      if(x<left-2||x>right+2)return;
      const snap=event.target.closest("[data-k]")?.dataset.k;
      const closest=markers.reduce((prev,t)=>Math.abs(X(t)-x)<Math.abs(X(prev)-x)?t:prev,markers[0]??0);
      const selected=snap!=null?+snap:markers.length&&Math.abs(X(closest)-x)<4?closest:null;
      el("sampleT").value=selected!==null?formatT(selected):String(Number(inverse(x).toPrecision(9)));
      observeTemperature();
    };
  }
  function download(filename,content,type){
    const a=document.createElement("a");
    const url=URL.createObjectURL(new Blob([content],{type:type+";charset=utf-8"}));
    a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  function csvDownload(filename,rows){
    if(!rows.length)return;
    const encode=v=>{
      let s=String(v??"");
      if(typeof v==="string"&&/^[\s]*[=+@-]/.test(s)&&!Number.isFinite(Number(s)))s="'"+s;
      return '"'+s.replaceAll('"','""')+'"';
    };
    const header=Object.keys(rows[0]);
    const contents=[header,...rows.map(r=>header.map(k=>r[k]))].map(r=>r.map(encode).join(",")).join("\r\n");
    download(filename,contents+"\r\n","text/csv");
  }
  function saveSnapshots(){
    const snapshots=view.map(p=>G.snapshots[p.index]);
    download((view.length>1?"comparison":view[0].slug)+".json",view.length===1?snapshots[0]:"["+snapshots.join(",")+"]","application/json");
  }
  function saveProperty(){
    const rows=[];
    let segment=0;
    for(const p of view)for(const d of specific(p,prop)){
      const samples=d.values.length?[d.temperatures.length?d.temperatures:[null]]:lineSegments(d);
      for(const grid of samples)for(const [i,t] of grid.entries()){
        if(i===0||d.method==="point")segment++;
        const e=d.evidence[i]||[];
        const v=t===null?d.values[0]*G.factors[d.key][d.unit]:engine.value(d,t).si;
        rows.push({condition_id:p.id,property:prop,temperature_K:t,value_SI:v,unit_SI:G.si[prop],
          native_value:d.values[i],native_unit:d.unit,origin:d.origin,basis:d.input_basis[i]||d.input_basis[0],
          method:d.method,segment,coordinate:!d.values.length?"sampled_fit":t===null?"nominal":"knot",
          reference_K:d.reference_K,row_ids:(d.row_ids[i]||[]).join("|"),
          lower_95_SI:d.lower_95_model?engine.value(d,t).lower95:null,
          lower_95_kind:d.lower_95_model?.kind||"",
          uncertainty_SI:d.relative_uncertainty!=null?Math.abs(v)*d.relative_uncertainty:(e.length===1||t===null)?e[0]?.uncertainty_SI??null:null,
          uncertainty_kind:d.relative_uncertainty_kind||((e.length===1||t===null)?e[0]?.uncertainty_kind??"":""),
          count:e.length===1||t===null?e[0]?.n:null,source_sha256:d.source_sha256,source_hash_basis:d.source_hash_basis,
          source:d.source.identifier,locator:d.source.locator,url:d.source.url,terms:d.rights,
          condition_revision:p.revision,dataset_hash:d.dataset_hash,numerical_hash:d.numerical_hash,version:data.version});
      }
    }
    csvDownload(prop+"-conditions.csv",rows);
  }

  const analyses={steady_thermal:"Steady conduction",transient_thermal:"Transient conduction",
    linear_elastic:"Linear elasticity",thermoelastic:"Thermoelastic stress",yield:"Yield strength",yield_02:"0.2% proof strength",
    elastoplastic:"Elastoplastic",fatigue:"Fatigue",creep:"Creep",rupture:"Stress rupture",creep_fatigue:"Creep–fatigue"};
  function fillConditions(a,id=null){
    const candidates=gallery.filter(p=>p.info.alloy===a);
    el("checkMaterial").innerHTML=option("","Choose a condition…")+candidates.map(p=>option(p.id,choice(p))).join("");
    el("checkMaterial").value=id||(candidates.length===1?candidates[0].id:"");
  }
  function renderChecks(keys){
    el("checkKeys").innerHTML=G.keys.map(k=>`<label title="${escape(keyName(k))}" ${extraKeys||primaryKeys.includes(k)||keys.includes(k)?"":"hidden"}>
      <input type="checkbox" value="${k}" ${keys.includes(k)?"checked":""}>${escape(k)}</label>`).join("");
    el("moreKeys").textContent=extraKeys?"Fewer properties":"More properties";
    el("moreKeys").setAttribute("aria-expanded",String(extraKeys));
  }
  const checkedKeys=()=>[...el("checkKeys").querySelectorAll(":checked")].map(n=>n.value);
  const gapsText=item=>item.missing_K.map(g=>(g.include_min?"[":"(")+g.min_K+", "+g.max_K+(g.include_max?"]":")")).join(" · ");
  const statusTag=item=>`<span class="support-tag ${item.status}">${item.status}</span>`;
  function checkRange(update=true){
    const p=engine.byId.get(el("checkMaterial").value),span=windowOf("rangeMin","rangeMax"),keys=checkedKeys();
    const continuous=el("checkContinuous").checked;
    const host=el("coverageOutput");
    lastReport=null;
    el("openChecked").disabled=!p;
    el("coverageDownloads").hidden=true;
    if(update&&!el("matrixView").hidden){
      const args=new URLSearchParams({alloy:el("checkGrade").value,id:p?.id||"",min:textValue("rangeMin"),max:textValue("rangeMax"),
        properties:keys.join(","),continuous:continuous?"1":"0"});
      setLocation("coverage?"+args,true);
    }
    if(!p||!span||!keys.length){
      host.textContent=!p?"Select a condition to check its numerical support.":!span?
        "Enter two finite temperatures in kelvin, from low to high.":"Select at least one property.";
      return;
    }
    const report=engine.coverage(p,span,keys,continuous);
    lastReport=report;
    el("coverageDownloads").hidden=false;
    const joint=report.common;
    const kvRow=(name,r)=>`<tr><th scope="row">${escape(name)}</th>
      <td>${statusTag(r)}${!continuous&&r.endpoints_supported&&!r.continuous?" · both endpoints":""}</td>
      <td>${escape(fmtRange(r)||"—")}</td>
      <td>${escape(gapsText(r)||"—")}${r.discontinuities_K.length?" · discontinuity at "+r.discontinuities_K.join(", ")+" K":""}</td>
      <td>${escape(r.sources?.join(", ")||"—")}${r.basis?.length?`<span class="subtle">${escape(r.simulation_input?"Simulation input":r.basis.map(labelText).join(" · "))}</span>`:""}${r.reasons?.length?`<span class="subtle">${escape(r.reasons.map(labelText).join(" · "))}</span>`:""}</td></tr>`;
    const message=report.continuous?"All requested inputs cover this range":
      !continuous&&report.supported?"Both endpoints are supported. The interval is incomplete.":
      "The selected inputs do not cover this range";
    host.innerHTML=`<section class="panel report">
      <div class="panel-head"><div><h2>${message}</h2><code>${escape(p.id)}</code></div>${statusTag(joint)}</div>
      ${joint.model_inputs.length?`<p class="note"><strong>Simulation inputs</strong> · ${escape(joint.model_inputs.join(", "))}. Check the model assumptions before use.</p>`:""}
      ${report.phase_events.map(t=>`<p class="note phase-event"><strong>${t.range_relation==="above"?"Range above":"Range meets"} ${escape(t.event)}</strong> · ${escape(t.minimum_K===t.maximum_K?t.minimum_K:t.minimum_K+"–"+t.maximum_K)} K. ${escape(t.details)} ${escape(t.source)} · ${escape(t.locator)}</p>`).join("")}
      <div class="scroll" tabindex="0" aria-label="Coverage results">
      <table><thead><tr><th>Property</th><th>Range status</th><th>Supported (K)</th><th>Missing (K)</th><th>Source and limits</th></tr></thead>
        <tbody>${keys.map(k=>kvRow(k,report.properties[k])).join("")}${kvRow("Common",joint)}</tbody></table></div>
      <p class="note">Brackets include an endpoint. Parentheses exclude it. An isolated temperature supports only that point.</p>
      <h3>Analysis inputs · ${continuous?"full interval":"endpoints only"}</h3><div class="analysis-list">
      ${Object.entries(report.analyses).map(([k,r])=>`<div><strong>${escape(analyses[k]||labelText(k))}</strong>
        <span class="support-tag ${r.supported?"full":"unavailable"}">${r.supported?"Inputs available":"Incomplete"}</span>
        <p>${r.missing_properties.length?"Needs "+escape(r.missing_properties.join(", ")):escape(r.required.join(", "))}</p>${r.model_inputs.length?`<p>Model inputs · ${escape(r.model_inputs.join(", "))}</p>`:""}</div>`).join("")}</div>
      <p class="note">${escape(report.compatibility)} ${escape(report.limitations[0])}</p></section>`;
  }
  function openCoverage(p){
    switchTab(true);
    el("checkGrade").value=p.info.alloy;
    fillConditions(p.info.alloy,p.id);
    const required=shelfAnalysis();
    const span=windowOf("shelfMin","shelfMax");
    el("checkContinuous").checked=true;
    if(required){
      const rows=engine.shared(p,required);
      const chosen=span||rows[0];
      if(chosen){
        el("rangeMin").value=chosen[0];el("rangeMax").value=chosen[1];
      }
    }
    renderChecks(required||uniq([...primaryKeys,...(prop?[prop]:[])]));
    checkRange();
  }
  function restoreCoverage(args){
    switchTab(true,true);
    const a=args.get("alloy")||G.grades[0];
    el("checkGrade").value=a;
    fillConditions(a,args.get("id"));
    el("rangeMin").value=args.get("min")??"80";el("rangeMax").value=args.get("max")??"900";
    el("checkContinuous").checked=args.get("continuous")!=="0";
    const requested=args.has("properties")?args.get("properties").split(",").filter(Boolean):primaryKeys;
    const bad=requested.some(k=>!G.keys.includes(k))||uniq(requested).length!==requested.length||
      (args.get("id")&&el("checkMaterial").value!==args.get("id"));
    renderChecks(bad?[]:requested);checkRange(false);
    if(bad)el("coverageOutput").textContent="A saved condition or property is unavailable. Choose the inputs again.";
  }
  function saveRangeCSV(){
    if(!lastReport)return;
    csvDownload("coverage.csv",Object.entries(lastReport.properties).map(([key,r])=>({
      condition_id:lastReport.condition_id,property:key,unit:r.units,requested_min_K:lastReport.temperature_range_K[0],
      requested_max_K:lastReport.temperature_range_K[1],status:r.status,scope:lastReport.scope,supported:r.supported,
      basis:r.basis.join("|"),simulation_input:r.simulation_input,continuous:r.continuous,intervals_K:JSON.stringify(r.intervals_K),points_K:JSON.stringify(r.points_K),
      missing_K:JSON.stringify(r.missing_K),internal_gaps_K:JSON.stringify(r.internal_gaps_K),
      discontinuities_K:JSON.stringify(r.discontinuities_K),reasons:r.reasons.join("|"),sources:r.sources.join("|"),
      phase_events:JSON.stringify(lastReport.phase_events),revision:lastReport.revision,version:data.version})));
  }
  function unavailable(message){
    clearFilters();branch="all";grade="";showShelf(false);
    el("shelfChange").textContent=message;
  }
  function galleryRoute(){
    const [target,...parts]=location.hash.slice(1).split("?"),args=new URLSearchParams(parts.join("?"));
    if(target==="data"){
      if(uniq([...args.keys()]).length!==args.size){switchTab(false,true);missingLink();}
      else browse(Object.fromEntries(args),true);
      return;
    }
    if(target==="coverage"){restoreCoverage(args);return;}
    if(target.startsWith("material/")){
      const slug=target.slice(9);
      const items=[slug,...args.getAll("with")].map(s=>bySlug.get(s));
      if(items.some(p=>!p)){
        const old=Object.hasOwn(G.legacy,slug)?G.legacy[slug]:null;
        return unavailable(old?"Historical profile “"+old+"”. Select a condition or use osl.migration() for its original sources.":
          "This saved condition is unavailable in this catalog version.");
      }
      const key=args.get("property"),k=args.get("K");
      const selectors=items.map((p,i)=>"s"+i);
      selectedSpecimens.clear();
      for(const [i,id] of selectors.entries()){
        if(!args.has(id))continue;
        const r=curves(items[i]).find(t=>t.specimen_id===args.get(id));
        if(!r)return unavailable("The saved test is unavailable for this material.");
        selectedSpecimens.set(items[i].id,r.specimen_id);
      }
      const rateArgs=items.some(p=>ratesFor(p).length)?["rateTemp","rateKey","rateProbe"]:[];
      if(rateArgs.length){
        el("rateTemp").value=args.get("rateTemp")??"hot";
        el("rateKey").value=args.get("rateKey")??"sigma_y_02";
        el("rateProbe").value=args.get("rateProbe")??"0.000083";
        if(!textValue("rateTemp")||!textValue("rateKey")||!validNumber(textValue("rateProbe")))
          return unavailable("The saved strain rate or test is invalid.");
      }
      if((key!==null&&!items.some(p=>specific(p,key).length))||(k!==null&&(!validNumber(k)||+k<0))||
        [...args.keys()].some(k=>!["property","K","scale","units","with",...selectors,...rateArgs].includes(k)||(k!=="with"&&args.getAll(k).length>1)))
        return unavailable("The saved property or temperature is unavailable. Choose a condition again.");
      if(!lastEntry){grade=items[0].info.alloy;branch="all";}
      el("profileScale").value=["K","degC","degF"].includes(args.get("scale"))?args.get("scale"):"K";
      el("unitScale").value=args.get("units")==="si"?"si":"readable";
      openRecords(items,key,k===null?null:+k,true);
      return;
    }
    restoreShelf(target,args);
  }
  function startGallery(){
    el("shelfFamily").innerHTML=fieldOptions(gallery.map(p=>p.info.family),"All families");
    const unlocated=G.keys.filter(k=>Object.hasOwn(G.units,k)&&gallery.some(p=>p.info.nominal_properties.includes(k)));
    const options=keys=>keys.slice().sort((a,b)=>keyName(a).localeCompare(keyName(b)));
    const supportedAnalyses=Object.keys(analyses).filter(k=>G.analyses[k].every(v=>Object.hasOwn(G.si,v)));
    el("shelfProperty").innerHTML=option("","All properties")+
      '<optgroup label="Analysis inputs">'+supportedAnalyses.map(k=>option("analysis:"+k,analyses[k])).join("")+"</optgroup>"+
      '<optgroup label="At a temperature">'+options(allKeys).map(k=>option(k,keyName(k))).join("")+"</optgroup>"+
      '<optgroup label="No assigned temperature">'+options(unlocated).map(k=>option("nominal:"+k,"Nominal · "+keyName(k))).join("")+"</optgroup>"+
      '<optgroup label="Mechanical tests">'+Object.entries(testKinds).map(([k,v])=>option(k,v)).join("")+"</optgroup>";
    el("shelfProcess").innerHTML=fieldOptions(gallery.map(p=>p.info.route),"All processes");
    el("shelfState").innerHTML=fieldOptions(gallery.map(p=>p.info.treatment),"All treatments");
    el("branches").onclick=e=>{
      const b=e.target.closest("[data-branch]");if(!b)return;
      branch=b.dataset.branch;el("shelfProcess").value="";renderShelf();setLocation(shelfLocation());
    };
    for(const id of Object.values(shelfFields)){
      const input=el(id);
      input.addEventListener(input.tagName==="SELECT"?"change":"input",()=>{
        if(id==="profileSearch"&&input.value&&grade&&G.grades.some(a=>a!==grade&&clean(a)===clean(input.value)))grade="";
        renderShelf();setLocation(shelfLocation(),true);
      });
    }
    el("home").onclick=resetShelf;
    el("galleryTab").onclick=()=>showShelf();
    el("backGrades").onclick=()=>openGrade("");
    el("refine").onclick=()=>fine(el("fineFilters").hidden);
    el("clearShelf").onclick=()=>{clearFilters();renderShelf();setLocation(shelfLocation(),true);};
    el("backShelf").onclick=()=>showShelf(true,true);
    el("compareClear").onclick=()=>{basket=[];renderBasket();};
    el("compareNow").onclick=()=>openRecords([...basket],shelfKey());
    el("exactBrowse").onclick=()=>browse({});
    el("relatedProfile").onchange=()=>{if(textValue("relatedProfile"))openRecords([...view,engine.byId.get(textValue("relatedProfile"))],prop,currentK);};
    el("smallProperty").onchange=()=>selectProperty(textValue("smallProperty"),currentK,true);
    el("sampleT").oninput=observeTemperature;
    el("profileScale").onchange=()=>{
      const keep=currentK;selectProperty(prop,keep,true);
    };
    el("unitScale").onchange=()=>{drawReadings();drawGraph();renderEvidence();setDetailLocation();};
    for(const id of ["showPoints","showUncertainty"])el(id).onchange=drawGraph;
    el("copyQuick").onclick=()=>copyCode(el("quickSnippet"));
    el("saveCSV").onclick=saveProperty;
    el("saveSnapshot").onclick=saveSnapshots;
    el("saveStress").onclick=exportStress;
    el("copyRate").onclick=()=>copyCode(el("rateSnippet"));
    el("rateCSV").onclick=exportRates;
    for(const id of ["rateProbe","rateKey","rateTemp"])el(id).oninput=()=>{drawRates();setDetailLocation();};
    el("copyStress").onclick=()=>copyCode(el("stressSnippet"));
    el("checkGrade").innerHTML=allGrades;
    fillConditions(G.grades[0]);
    renderChecks(primaryKeys);checkRange(false);
    el("checkGrade").onchange=()=>{fillConditions(textValue("checkGrade"));checkRange();};
    el("checkMaterial").onchange=()=>checkRange();
    el("checkCondition").onclick=()=>openCoverage(view[0]);
    el("openChecked").onclick=()=>openRecords([engine.byId.get(textValue("checkMaterial"))],checkedKeys()[0]);
    el("checkKeys").onchange=()=>checkRange();
    el("moreKeys").onclick=()=>{extraKeys=!extraKeys;renderChecks(checkedKeys());};
    el("checkContinuous").onchange=()=>checkRange();
    el("rangeMin").oninput=el("rangeMax").oninput=()=>checkRange();
    el("saveCoverage").onclick=()=>{if(lastReport)download("coverage.json",JSON.stringify(lastReport,null,2),"application/json");};
    el("coverageCSV").onclick=saveRangeCSV;
    document.addEventListener("keydown",event=>{
      if(event.key==="/"&&!event.ctrlKey&&!event.metaKey&&!event.altKey&&!el("credits").open&&
          !event.target.closest("input,select,textarea")){
        event.preventDefault();
        if(el("shelf").hidden||el("galleryView").hidden)showShelf();
        el("profileSearch").focus();el("profileSearch").select();
      }
    });
    window.addEventListener("popstate",galleryRoute);
    new ResizeObserver(drawGraph).observe(el("graph"));
    new ResizeObserver(drawRates).observe(el("ratePlot"));
    new ResizeObserver(drawStress).observe(el("stressPlot"));
    galleryRoute();
  }
