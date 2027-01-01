// Material profiles. Values and source choices are computed by the Python library.
  const gallery = data.gallery.profiles;
  const profileUnits = data.gallery.units;
  const profileNames = new Map(gallery.map(p => [p.name,p]));
  // Keep the stored values for calculation. Additional interpolation digits
  // would imply more precision than the CryoMaK chart coordinates support.
  const shortNumber = (n,s) => s?.source.identifier==="lt-weiss"&&n!==0
    ? "≈ "+Number(Number(n).toPrecision(3))
    : Number(Number(n).toPrecision(6)).toString();
  const fmt = (v, k, s) => shortNumber(v,s) + (profileUnits[k][2] ? " " + profileUnits[k][2] : "");
  const routeNames={AM:"Additive", stock:"Conventional", all:"All metals"};
  const cleanQuery = text => text.toLowerCase().replace(/[\s_\-\u2010-\u2015]+/g,"");
  let branch = "AM", metal, propertyKey, sampleK, lastCard, scrollShelf=0;
  let compareK=data.gallery.default_K;
  function swatchStyle(idx) {
    if(idx>=12) {
      const n=idx-12;
      return `--texture:var(--finishes);--size:300% 200%;--ratio:1;--left:${(n%3)*50}%;--top:${Math.floor(n/3)*100}%`;
    }
    return `--left:${(idx%4)*100/3}%;--top:${Math.floor(idx/4)*50}%`;
  }
  function setLocation(target) {
    if (location.hash !== "#"+target) history.pushState(null,"","#"+target);
  }
  function shelfLocation() {
    const args=new URLSearchParams();
    if(el("profileSearch").value) args.set("q",el("profileSearch").value);
    if(el("shelfProperty").value) {
      args.set("property",el("shelfProperty").value);
      if(compareK!==data.gallery.default_K) args.set("K",compareK);
    }
    return branch+(args.size?"?"+args:"");
  }
  function galleryRoute() {
    const [target,...parts]=location.hash.slice(1).split("?");
    const query=parts.join("?");
    if (target==="coverage") { switchTab(true); return; }
    if (target==="data") {
      const args=new URLSearchParams(query);
      if(uniq([...args.keys()]).length!==args.size) {
        switchTab(false,true);
        missingLink();
      } else browse(Object.fromEntries(args),true);
      return;
    }
    const pick=gallery.find(p=>"material/"+p.slug===target);
    if (pick) {
      if(!lastCard) branch=pick.variant_of?"all":pick.process;
      const args=new URLSearchParams(query);
      if(!args.has("scale")) args.set("scale","degC");
      showMetal(pick,args);
      return;
    }
    branch=Object.hasOwn(routeNames,target)?target:"AM";
    const args=new URLSearchParams(query);
    el("profileSearch").value=(args.get("q")||"").slice(0,128);
    const key=args.get("property");
    el("shelfProperty").value=Object.hasOwn(profileUnits,key)?key:"";
    const chosen=key&&args.get("K");
    const targetK=data.gallery.comparison_K.find(t=>String(t)===chosen);
    compareK=targetK??data.gallery.default_K;
    showShelf(false);
    if (target.startsWith("material/")) {
      el("shelfChange").textContent="This profile is unavailable in this version. Choose another material or search by grade.";
    } else if(key&&!el("shelfProperty").value) {
      el("shelfChange").textContent="That property is unavailable in this version. Showing all properties.";
    } else if(key&&args.has("K")&&targetK===undefined) {
      el("shelfChange").textContent="That comparison temperature is unavailable. Showing "+comparisonLabel(compareK)+".";
    }
  }
  function resetShelf() {
    branch="AM";lastCard=null;
    compareK=data.gallery.default_K;
    el("profileSearch").value="";
    el("shelfProperty").value="";
    showShelf(true);
  }
  function startGallery() {
    el("home").onclick=resetShelf;
    el("galleryTab").onclick=()=>showShelf(true);
    el("backShelf").onclick=()=>showShelf(true);
    el("exactBrowse").onclick=()=>browse({});
    const labels=Object.entries(profileUnits).sort((a,b)=>a[1][0].localeCompare(b[1][0]));
    el("shelfProperty").innerHTML=option("","All properties")+
      labels.map(([k,[name]])=>option(k,name)).join("");
    el("shelfProperty").onchange=()=>{
      if(!el("shelfProperty").value) compareK=data.gallery.default_K;
      setLocation(shelfLocation());renderCards();
    };
    el("shelfTemperature").onchange=()=>compareAt(Number(el("shelfTemperature").value));
    el("profileSearch").oninput=()=>{
      if(el("profileSearch").value.trim()) branch="all";
      history.replaceState(null,"","#"+shelfLocation());
      renderCards();
    };
    el("profileSearch").onkeydown=event=>{
      if(event.key!=="Enter"||event.isComposing) return;
      const results=document.querySelectorAll(".metal-card,[data-reference]");
      if(results.length===1) results[0].click();
      else if(results.length) results[0].focus();
    };
    document.addEventListener("keydown",event=>{
      if(event.key!=="/"||event.ctrlKey||event.altKey||event.metaKey||event.defaultPrevented||
         event.target.closest("input,select,textarea,dialog,[contenteditable]")||el("credits").open) return;
      event.preventDefault();
      if(el("galleryView").hidden||el("shelf").hidden) showShelf(true);
      el("profileSearch").select();
    });
    el("branches").onclick=event=>{
      const button=event.target.closest("[data-branch]");
      if(!button) return;
      branch=button.dataset.branch;
      el("profileSearch").value="";
      setLocation(shelfLocation());renderCards();
    };
    el("metalCards").onclick=event=>{
      const link=event.target.closest("[data-profile]");
      if(!link||event.metaKey||event.ctrlKey||event.altKey||event.shiftKey) return;
      event.preventDefault();
      lastCard=link.dataset.profile;scrollShelf=window.scrollY;
      showMetal(profileNames.get(lastCard),comparisonQuery());
    };
    el("relatedProfile").onchange=event=>showMetal(profileNames.get(event.target.value),previewQuery());
    el("smallProperty").onchange=event=>selectProperty(event.target.value);
    el("profileScale").onchange=()=>{ temperatures(); renderPreview(); };
    el("sampleT").onchange=()=>selectSample(el("sampleT").value);
    el("familyBrowser").onclick=()=>browse({family:metal.family});
    el("copyQuick").onclick=()=>copyCode(el("quickSnippet"));
    window.addEventListener("popstate",galleryRoute);
    new ResizeObserver(()=>{if (metal&&!el("galleryView").hidden&&!el("profileDetail").hidden) drawGraph();}).observe(el("graph"));
    galleryRoute();
  }
  function showGallery(detail) {
    for(const name of ["gallery","lookup","matrix"]) {
      el(name+"View").hidden=name!=="gallery";
      el(name+"Tab").setAttribute("aria-pressed",String(name==="gallery"));
    }
    el("profileDetail").hidden=!detail;
    el("shelf").hidden=detail;
  }
  function showShelf(push) {
    const wasDetail=!el("profileDetail").hidden;
    el("feedback").textContent="";
    showGallery(false);
    if(push) setLocation(shelfLocation());
    renderCards();
    const last=[...el("metalCards").querySelectorAll("[data-profile]")].find(b=>b.dataset.profile===lastCard);
    if(wasDetail&&last) {
      last.focus({preventScroll:true});
      window.scrollTo(0,scrollShelf);
    } else window.scrollTo(0,0);
  }
  const processWords=new Map(Object.entries(data.gallery.process_aliases)
    .flatMap(([key,words])=>words.map(w=>[cleanQuery(w),key])));
  function matchesProfile(p,term) {
    if(!term) return true;
    if(processWords.has(term)) return processWords.get(term)===p.process;
    const classes=p.family.startsWith("Al")?["aluminum","aluminium"]:
      p.family.startsWith("IN")?["nickel"]:p.family.startsWith("SS")?["stainless steel"]:["copper"];
    return [p.name,p.family,...p.aliases,...classes].some(alias=>{
      const name=cleanQuery(alias);
      return name.includes(term) || data.gallery.process_aliases[p.process].some(process=>{
        const key=cleanQuery(process);
        return (key+name).includes(term)||(name+key).includes(term);
      });
    });
  }
  const exactScopes=new Map(Object.entries(data.search_scopes).map(([name,scope])=>[cleanQuery(name),scope]));
  function referenceOptions(term,key) {
    const label=value=>cleanQuery(value).replaceAll(",","");
    const word=label(term);
    // Only fall back to partial matches when this is not an exact RRR qualifier.
    const scopeKey=/^rrr\d+$/.test(word)?"ofhc"+word:word;
    const exact=exactScopes.get(scopeKey);
    const links=[];
    for (const {family,records} of data.gallery.reference_only) {
      const hits=records.filter(r=>{
        const process=isAM(r.route)?"AM":r.route==="wrought"?"stock":null;
        if(branch!=="all" && process!==branch) return false;
        if(key&&!r.properties.includes(key)) return false;
        if(!word) return true;
        if(exact?.family===family) return !exact.id || exact.id===r.id;
        if(processWords.has(word)) return processWords.get(word)===process;
        const names=[family,r.grade,r.id,...r.aliases].filter(Boolean).map(label);
        const routes=[r.route,r.process_variant,...(data.gallery.process_aliases[process]||[])].filter(Boolean).map(label);
        return names.some(n=>n.includes(word)||routes.some(q=>(q+n).includes(word)||(n+q).includes(word)));
      });
      if(!hits.length) continue;
      const routes=uniq(hits.map(r=>r.process_variant||r.route));
      const scope={family,kind:"reference"};
      if(key) scope.property=key;
      if(hits.length===1) scope.term=hits[0].id;
      else if(hits.every(r=>isAM(r.route))) scope.route="AM";
      else if(hits.every(r=>r.route==="wrought")) scope.route="wrought";
      else if(hits.length<records.length && hits.every(r=>r.id.includes("-rrr"))) {
        const rrr=word.match(/rrr\d*/);
        if(rrr) scope.term=rrr[0];
      }
      links.push({family,routes,scope});
    }
    return links;
  }
  function renderReferenceLinks(term,key) {
    const links=referenceOptions(term,key);
    const box=el("moreMetals"), list=el("referenceLinks");
    box.hidden=!links.length;
    box.open=!!term;
    list.replaceChildren();
    if(!links.length) return 0;
    box.querySelector("summary").textContent=links.length+" "+(term?"":"more ")+(links.length===1?"metal":"metals")+" with exact records";
    for(const {family,routes,scope} of links) {
      const button=document.createElement("button");
      button.type="button";
      button.dataset.reference=family;
      button.innerHTML=`<strong>${escape(family)} →</strong><span>${escape(routes.join(" · "))}</span>`;
      button.onclick=()=>browse(scope);
      list.append(button);
    }
    return links.length;
  }

  function shelfProfiles() {
    const key=el("shelfProperty").value, term=cleanQuery(el("profileSearch").value);
    // Unfiltered process shelves group treatments. For comparisons each treatment
    // gets its own card so that two recipes never share a reading.
    return gallery.filter(p=>
      (branch==="all" || (p.process===branch && (!p.variant_of || key))) &&
      (!key||p.properties.includes(key)) && matchesProfile(p,term));
  }
  const comparisonLabel=t=>inScale(t,"degC")+" °C";
  function comparisonQuery() {
    const key=el("shelfProperty").value;
    return key?new URLSearchParams({property:key,K:String(compareK),scale:"degC"}):null;
  }
  function compareAt(t) {
    compareK=t;
    setLocation(shelfLocation());
    renderCards();
  }
  function comparisonControls(shown,key) {
    el("comparisonPicker").hidden=el("comparisonNote").hidden=!key||!shown.length;
    if(!key||!shown.length) return;
    // Use the temperatures that Python tried for every profile. Missing samples
    // elsewhere may simply be absent from another profile's specific grid.
    const choices=data.gallery.comparison_K.filter(t=>shown.some(p=>p.samples[t]?.[key]));
    el("shelfTemperature").innerHTML=uniq([...choices,compareK]).sort((a,b)=>a-b)
      .map(t=>option(t,comparisonLabel(t)+" · "+t+" K")).join("");
    el("shelfTemperature").value=String(compareK);
    const count=shown.filter(p=>p.samples[compareK]?.[key]).length;
    el("comparisonCount").textContent=`${count} of ${shown.length} with an estimate at ${comparisonLabel(compareK)}.`;
    const jump=el("nearestComparison");
    jump.hidden=count>0||!choices.length;
    if(!jump.hidden) {
      const t=closest(choices,compareK);
      jump.textContent="Try "+comparisonLabel(t)+" →";
      jump.onclick=()=>{compareAt(t);el("shelfTemperature").focus();};
    }
  }
  function shelfReading(p,key) {
    const row=p.samples[compareK]?.[key];
    if(!row) return '<span class="card-reading gap">No estimate at '+comparisonLabel(compareK)+'</span>';
    return `<span class="card-reading"><strong>${fmt(row[0],key,p.series[row[1]])}</strong>${labelFor(row,p)}</span>`;
  }
  function card(p,key) {
    const sources=uniq(p.series.map(s=>s.source.url)).length;
    const family=p.name.startsWith("A6061-")?"Modified Al":p.family.startsWith("Al")?"Aluminum":
      p.family.startsWith("IN")?"Nickel":p.family.startsWith("SS")?"Stainless":"Copper";
    const arrow='<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" aria-hidden="true"><path d="M4 20 20 4M5 4h15v15"/></svg>';
    const href="#material/"+p.slug+(key?"?"+escape(comparisonQuery()):"");
    const count=p.properties.length;
    const text=`${count} ${count===1?"property":"properties"} · ${sources} source${sources===1?"":"s"}`;
    const treatments=branch==="all"||key?[]:gallery.filter(v=>v.variant_of===p.name);
    const links=treatments.map(v=>{
      const label=v.name.replace(p.name.replace(/ AM$/,"")+" ","");
      return `<a href="#material/${v.slug}" data-profile="${escape(v.name)}" aria-label="${escape(v.name)}">${escape(label)}</a>`;
    });
    return `<article class="metal-case" data-process="${p.process}">
      <a class="metal-card" data-profile="${escape(p.name)}" href="${href}">
        <span class="swatch" style="${swatchStyle(p.surface)}" aria-hidden="true"></span>
        <span class="card-main">
          <span class="card-top">${escape(p.name)}${arrow}</span>
          <span class="card-bottom"><span>${text}</span>
            <span class="card-family">${branch==="all"?routeNames[p.process]:family}</span>
          </span>
          ${key?shelfReading(p,key):""}
        </span>
      </a>
      ${links.length?`<div class="treatments">${links.join("")}</div>`:""}
    </article>`;
  }
  function renderCards() {
    el("shelfChange").textContent="";
    const term=cleanQuery(el("profileSearch").value), key=el("shelfProperty").value;
    const extra=renderReferenceLinks(term,key);
    const shown=shelfProfiles();
    document.querySelectorAll("[data-branch]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.branch===branch)));
    const variants=key?0:gallery.filter(p=>p.process===branch&&p.variant_of).length;
    const caption=`${shown.length} ${branch==="all"||key?"profile":"material"}${shown.length===1?"":"s"}`;
    el("cardCount").textContent=caption+(variants?" · "+variants+" variants":"");
    comparisonControls(shown,key);
    if((term||!shown.length) && extra) {
      const exact=extra+" "+(extra===1?"metal":"metals")+" with exact records";
      el("cardCount").textContent=shown.length?caption+" · "+exact:exact;
      if(!shown.length) { el("metalCards").replaceChildren();el("moreMetals").open=true;return; }
    }
    const host=el("metalCards");
    host.innerHTML=shown.map(p=>card(p,key)).join("");
    if(!shown.length) {
      host.innerHTML='<div class="panel empty">No materials match these filters. Try another grade or property.<br><button class="link" type="button">Reset filters</button></div>';
      host.querySelector("button").onclick=()=>{resetShelf();el("profileSearch").focus();};
    }
  }
  function profileSteps(p) {
    const matches=shelfProfiles(), index=matches.indexOf(p);
    el("profileSteps").hidden=index<0||matches.length<2;
    if(el("profileSteps").hidden) return;
    el("profilePosition").textContent=(index+1)+" / "+matches.length;
    for(const [id,step] of [["prevProfile",-1],["nextProfile",1]]) {
      const button=el(id), next=matches[(index+step+matches.length)%matches.length];
      button.title=next.name;
      button.setAttribute("aria-label",(step<0?"Previous":"Next")+" material, "+next.name);
      button.onclick=()=>{
        // Keep the shelf comparison even after inspecting another sample.
        showMetal(next,comparisonQuery()||previewQuery());
        button.focus({preventScroll:true});
      };
    }
  }
  function previewQuery() {
    return new URLSearchParams({property:propertyKey,K:String(sampleK),scale:tempScale()});
  }
  function showMetal(p,query) {
    if(!p) return;
    metal=p;sampleK=p.initial_K;propertyKey=p.display_order[0];
    const changes=[];
    if(query) {
      if(["K","degC","degF"].includes(query.get("scale"))) el("profileScale").value=query.get("scale");
      else if(query.has("scale")) {
        el("profileScale").value="degC";
        changes.push("Unrecognized scale. Showing °C.");
      }
      const key=query.get("property"), t=Number(query.get("K"));
      if(p.properties.includes(key)) propertyKey=key;
      else if(key) {
        const label=Object.hasOwn(profileUnits,key)?profileUnits[key][0]:"Requested property";
        changes.push(label+" is unavailable for this profile. Showing "+profileUnits[propertyKey][0].toLowerCase()+".");
      }
      if(query.has("K")) {
        const valid=Number.isFinite(t)&&decimalKey(query.get("K"))===decimalKey(String(t));
        // Python tried every shared temperature, even when it returned no
        // properties at all. Keep that gap when following a comparison link.
        const tried=Object.hasOwn(p.samples,t)||
          (p.properties.includes(key)&&data.gallery.comparison_K.includes(t));
        if(valid && tried) sampleK=t;
        else {
          const label=valid&&t>0&&t<1e6?degrees(t):"the requested temperature";
          changes.push("No preview at "+label+". Showing "+degrees(sampleK)+".");
        }
      }
    }
    if(!query||!location.hash.startsWith("#material/"+p.slug+"?")) setLocation("material/"+p.slug);
    showGallery(true);
    profileSteps(p);
    el("branchName").textContent=routeNames[p.process];
    el("profileName").textContent=p.name;
    el("profileSummary").textContent=p.description;
    el("chosenTexture").style.cssText=swatchStyle(p.surface);
    el("relatedLabel").hidden=!p.related.length;
    el("relatedProfile").innerHTML=[p.name,...p.related].map(n=>option(n,n)).join("");
    el("familyBrowser").hidden=!families.includes(p.family);
    el("smallProperty").innerHTML=p.display_order.map(k=>option(k,profileUnits[k][0])).join("");
    el("smallProperty").value=propertyKey;
    temperatures();renderPreview();
    el("previewChange").textContent=changes.join(" ");
    el("profileName").focus({preventScroll:true});
    window.scrollTo(0,0);
  }
  const tempScale=()=>el("profileScale").value;
  function inScale(t,scale) {
    if(scale==="K") return t;
    return Number((scale==="degC"?t-273.15:(t-273.15)*1.8+32).toFixed(6));
  }
  const scaled=t=>inScale(t,tempScale());
  const degrees = t => String(scaled(t))+" "+unit(tempScale());
  const sampleKeys = () => Object.keys(metal.samples).map(Number).sort((x,y)=>x-y);
  function temperatures() {
    const choices=sampleKeys();
    if(!choices.includes(sampleK)) choices.push(sampleK);
    el("sampleT").innerHTML=choices.sort((a,b)=>a-b).map(t=>option(t,degrees(t))).join("");
    el("sampleT").value=String(sampleK);
  }
  function selectSample(t) {
    sampleK=Number(t);
    el("sampleT").value=String(sampleK);
    renderPreview();
  }
  function selectProperty(key) {
    propertyKey=key;
    el("smallProperty").value=key;
    renderPreview();
  }
  function labelFor(row,profile=metal) {
    if(!row) return "";
    const s=profile.series[row[1]];
    if(s.proxy) return '<span class="pill proxy">Proxy</span>';
    if(row[2]==="ambient" || row[2]==="nominal") return '<span class="pill nominal">Room estimate</span>';
    if(s.origin==="chart_estimate") return '<span class="pill nominal">Chart estimate</span>';
    if(s.input_basis.includes("digitized_fit")) return '<span class="pill nominal">Digitized fit</span>';
    if(s.source.identifier==="lt-weiss"&&s.key==="eps_th"&&row[2]==="point"&&row[3][0]===s.reference_K) return '<span class="pill">Reference zero</span>';
    if(row[2]==="linear" && s.input_basis.includes("digitized")) return '<span class="pill nominal">Chart interpolation</span>';
    if(row[2]==="point" && s.input_basis.includes("digitized")) return '<span class="pill nominal">Chart reading</span>';
    if(s.origin==="observation_mean" && row[2]==="point") return '<span class="pill">Mean of inputs</span>';
    if(s.origin.endsWith("model")) return '<span class="pill nominal">Model input</span>';
    const name={point:"Profile input",linear:"Interpolated",secant:"From mean expansion",equation:"Equation",handbook:"Handbook fit",polynomial:"Fitted model"}[row[2]];
    return `<span class="pill">${name}</span>`;
  }
  function renderPreview() {
    el("previewChange").textContent="";
    const key=propertyKey, sample=metal.samples[sampleK]||{}, row=sample[key];
    const [name,u,symbol]=profileUnits[key];
    const custom=key!==metal.display_order[0] || sampleK!==metal.initial_K || tempScale()!=="degC";
    const hash="#material/"+metal.slug+(custom?"?"+previewQuery():"");
    if(location.hash!==hash) history.replaceState(null,"",hash);
    el("railTemp").textContent=degrees(sampleK);
    el("propertyChoices").innerHTML=metal.display_order.map(k=>{
      const r=sample[k];
      return `<button type="button" aria-pressed="${key===k}" data-prop="${k}">
        <span class="property-reading"><span class="prop-title">${profileUnits[k][0]}</span><span class="notation">${k}</span></span>
        <span class="property-reading small"><span>${r?fmt(r[0],k,metal.series[r[1]]):"—"}</span>${labelFor(r)}</span></button>`;
    }).join("");
    el("propertyChoices").querySelectorAll("button").forEach(b=>b.onclick=()=>{
      selectProperty(b.dataset.prop);
      el("propertyChoices").querySelector('[aria-pressed="true"]').focus({preventScroll:true});
    });
    el("propertyHeading").innerHTML=`<div><h2>${name}</h2><p>${escape(key)}${symbol?" · "+symbol:""}</p></div>
        <div><div class="big-value">${row?shortNumber(row[0],metal.series[row[1]])+" <span>"+symbol+"</span>":"No estimate"}</div>
        <div class="profile-subtitle">${degrees(sampleK)} ${labelFor(row)}</div></div>`;
    drawGraph();trace(row);compareProfiles();datasets(row);
    const line=row?`result = metal.estimate("${key}", ${sampleK}, units="${u}")\nprint(result)\nprint(result.source)`:`print(metal.at(${sampleK}))`;
    el("quickSnippet").textContent=`import opensolids as osl\n\nmetal = osl.get(${JSON.stringify(metal.name)})\n${line}`;
  }

  // Plot each input independently. A source change must never create a connecting line.
  const activeSeries=()=>metal.series.filter(s=>s.key===propertyKey);
  const sourceLabel=s=>"S"+String(s.number+1).padStart(2,"0");
  const closest=(values,t)=>values.reduce((a,b)=>Math.abs(b-t)<Math.abs(a-t)?b:a);
  function revealDataset(index) {
    const selectedSource=el("source-"+index);
    selectedSource.open=true;
    selectedSource.querySelector("summary").focus({preventScroll:true});
    selectedSource.scrollIntoView({block:"start"});
  }
  function drawGraph() {
    const host=el("graph"), records=activeSeries().filter(s=>s.points.length);
    const colors=records.map((s,i)=>s.proxy?["#b35313","#824683","#a23b24"][i%3]:["#087769","#4567ab","#594a88"][i%3]);
    el("graphKey").innerHTML=records.map((s,i)=>
      `<button type="button" class="legend-line${s.proxy?" borrowed":""}" data-graph-source="${s.number}" title="Show ${sourceLabel(s)} inputs" style="--shade:${colors[i]}">${sourceLabel(s)} · ${escape(s.source.route)}${s.proxy?" proxy":""} ↓</button>`
    ).join("");
    el("graphKey").onclick=event=>{
      const link=event.target.closest("[data-graph-source]");
      if(link) revealDataset(link.dataset.graphSource);
    };
    if(!records.length) {
      host.innerHTML='<p class="no-curve">Only a room estimate is available. The source gives no numeric test temperature to plot.</p>';
      return;
    }
    const row=metal.samples[sampleK]?.[propertyKey];
    const points=records.flatMap(s=>s.points);
    const label=profileUnits[propertyKey][0]+" inputs by temperature in "+unit(tempScale());
    const {svg,X,Y,width,top,bottom,left,right}=plotGrid(host,points,tempScale(),scaled,label);
    // Draw the chosen trace last so that a coincident alternative cannot conceal it.
    const focus=row?records.findIndex(s=>s.number===row[1]):-1;
    const order=records.map((s,i)=>i).filter(i=>i!==focus);
    if(focus>=0) order.push(focus);
    for(const i of order) {
      const s=records[i],color=colors[i];
      if(["linear","secant","equation","polynomial","handbook"].includes(s.method)){
        const line=plotPath(s,X,Y);
        svg.push(`<path d="${line}" fill="none" stroke="${color}" stroke-width="${i===focus?2.7:2.1}" stroke-linejoin="round" ${s.proxy?'stroke-dasharray="6 4"':""}/>`);
      }
      if(!["equation","polynomial","handbook"].includes(s.method)) for(const [t,v] of s.points) {
        svg.push(`<circle cx="${X(t)}" cy="${Y(v)}" r="3.6" fill="white" stroke="${color}" stroke-width="2"><title>${sourceLabel(s)} · ${degrees(t)} · ${fmt(v,propertyKey,s)}</title></circle>`);
      }
    }
    // An assumed room temperature is not a measurement coordinate.
    if(focus>=0 && row[2]!=="ambient") {
      svg.push(`<path d="M${X(sampleK)} ${top}V${bottom}" fill="none" stroke="#496371" stroke-width="1.2" stroke-dasharray="3 4"/>
        <circle cx="${X(sampleK)}" cy="${Y(row[0])}" r="6.5" fill="${colors[focus]}" stroke="white" stroke-width="2.5"/>`);
    }
    svg.push('</svg><div class="plot-hover"></div>');
    host.innerHTML=svg.join("");
    const plot=host.firstElementChild, tip=host.lastElementChild;
    const targets=sampleKeys().filter(t=>{
      const r=metal.samples[t][propertyKey];
      return r && !["ambient","nominal"].includes(r[2]) && X(t)>=left && X(t)<=right;
    });
    if(!targets.length) return;
    const nearest=event=>{
      const rect=plot.getBoundingClientRect();
      const x=(event.clientX-rect.left)*width/rect.width;
      const t=closest(targets.map(X),x);
      return Math.abs(t-x)>Math.max(18,(right-left)/12)?null:targets.find(k=>X(k)===t);
    };
    plot.onpointermove=event=>{
      const t=nearest(event);
      plot.style.cursor=t===null?"default":"pointer";
      if(t===null) { tip.textContent="";return; }
      const r=metal.samples[t][propertyKey];
      tip.textContent="Preview "+sourceLabel(metal.series[r[1]])+" · "+degrees(t)+" · "+fmt(r[0],propertyKey,metal.series[r[1]]);
      tip.style.left=Math.max(0,Math.min(X(t)-tip.offsetWidth/2,width-tip.offsetWidth))+"px";
    };
    plot.onpointerleave=()=>{tip.textContent="";};
    plot.onclick=event=>{const t=nearest(event);if(t!==null)selectSample(t);};
  }


  function inputBasis(s,basis) {
    const labels=basis&&s.values.length&&s.temperatures.length?
      basis.map(t=>s.input_basis[s.temperatures.indexOf(t)]):s.input_basis;
    const fields=[uniq(labels).join(" + "),s.source.test_method].filter(Boolean);
    return fields.map(v=>v.replaceAll("_"," ")).join(" · ");
  }
  function trace(row) {
    const card=el("traceCard");
    if(!row) {
      const options=sampleKeys().filter(t=>metal.samples[t][propertyKey]);
      card.className="gap";
      card.innerHTML=`<h3>Outside the available data</h3>
        <p>There’s no ${profileUnits[propertyKey][0].toLowerCase()} estimate for ${degrees(sampleK)}. Open a dataset below to check its temperature range.</p>`;
      if(options.length) {
        const t=closest(options,sampleK);
        card.insertAdjacentHTML("beforeend",`<button type="button" class="link">Preview at ${degrees(t)} →</button>`);
        card.querySelector("button").onclick=()=>selectSample(t);
      }
      return;
    }
    const [,index,method,basis]=row, s=metal.series[index], src=s.source;
    const [a,b]=basis.map(degrees);
    const room=metal.ambient_window_K.map(degrees).join(" to ");
    const explanation={
      ambient:`Uses the value at ${a} as a room estimate within ${room}.`,
      nominal:`Assumes room conditions within ${room}. The test temperature is unspecified.`,
      point:`Profile input at ${a}.`,
      secant:`Mean expansion interpolated from ${a} to ${b}, then multiplied by the temperature change from the reference.`,
      linear:`Linear interpolation from ${a} to ${b}.`,
      handbook:`Handbook fit evaluated at ${a}.`,
      polynomial:`Published correlation evaluated at ${a}.`,
      equation:`Source equation evaluated at ${a}.`
    }[method];
    const baseline=s.reference_K===null?"":" Reference temperature "+degrees(s.reference_K)+".";
    card.className=s.proxy?"proxy":"";
    card.innerHTML=`<h3>${sourceLabel(s)} · ${escape(src.material)} · ${escape(src.route)}</h3>
      ${s.proxy?`<p><strong>Proxy</strong> · ${escape(s.proxy)}</p>`:""}
      <p>${escape(src.condition)}</p><p>${explanation}${baseline}</p>
      ${paragraph("Basis",inputBasis(s,basis))}
      ${src.notes?`<p>${escape(src.notes.split("\n")[0])}</p>`:""}
      <button class="link" type="button">View source and inputs ↓</button>`;
    card.querySelector("button").onclick=()=>revealDataset(index);
  }
  const originLabels={chart_estimate:"Chart estimate",handbook:"Handbook fit",model:"Model input",constant_model:"Constant in model",typical:"Typical value",study:"Study",
    secondary:"Secondary table",digitized:"Chart reading",compression:"Compression test",resonant_ultrasound:"Resonant ultrasound",
    tabulated_fit:"Tabulated fit",calculated:"Calculated",study_mean:"Study mean",reference:"Reference",reference_mean:"Mean of reference series",equation:"Equation",
    observation:"Observation",observation_mean:"Mean of observations"};
  function compareProfiles() {
    const box=el("profileCompare"), rows=el("compareRows");
    box.hidden=!metal.related.length;
    if(box.hidden) { box.open=false;rows.replaceChildren();return; }
    const title=profileUnits[propertyKey][0].toLowerCase();
    box.querySelector("summary").textContent="Compare "+title+" at "+degrees(sampleK);
    const peers=[metal,...metal.related.map(name=>profileNames.get(name))];
    rows.innerHTML=peers.map(p=>{
      // Previews share a temperature grid across related profiles. Do not
      // select a different temperature or imply that two alloys are equivalent.
      const row=p.samples[sampleK]?.[propertyKey];
      const series=row?p.series[row[1]]:null;
      const caption=series?[series.source.material,series.source.route,originLabels[series.origin]||series.origin].join(" · "):
        p.properties.includes(propertyKey)?"No estimate at "+degrees(sampleK):"Property unavailable";
      const profile=p===metal||!row?escape(p.name):
        `<button class="link" type="button" data-compare="${escape(p.name)}">${escape(p.name)} →</button>`;
      return `<div class="comparison-row">
        <div><strong>${profile}</strong><span>${escape(caption)}</span></div>
        <div class="comparison-value">${row?fmt(row[0],propertyKey,p.series[row[1]]):"—"} ${labelFor(row,p)}</div>
      </div>`;
    }).join("")+'<p class="note">These profiles can differ in composition, treatment and test method. Matching numbers may share a source.</p>';
    rows.querySelectorAll("[data-compare]").forEach(b=>b.onclick=()=>
      showMetal(profileNames.get(b.dataset.compare),previewQuery()));
  }

  function datasetChoice(s) {
    const reading=s.readings[sampleK], id=s.number;
    if(!reading) {
      const t=closest(Object.keys(s.readings).map(Number),sampleK);
      return `<button type="button" class="link" data-near="${id}" data-k="${t}">Preview at ${degrees(t)} →</button>`;
    }
    return `<button type="button" class="link" data-code="${id}" aria-controls="use-${id}" aria-expanded="false">Python for ${sourceLabel(s)}</button>`;
  }
  function datasetCode(s) {
    if(!s.readings[sampleK]) return "";
    const code=`import opensolids as osl\n\nmetal = osl.get(${JSON.stringify(metal.name)})\nresult = metal.estimate(\n    "${s.key}", ${sampleK}, units="${profileUnits[s.key][1]}",\n    source=${JSON.stringify(s.source.identifier)},\n)\nprint(result)\nprint(result.source)`;
    return `<div class="lookup-code profile-code" id="use-${s.number}" hidden>
      <div class="line"><span>Python · ${sourceLabel(s)} only</span><button type="button" data-copy-source="${s.number}">Copy Python</button></div>
      <pre>${escape(code)}</pre></div>`;
  }
  function readingLabel(s) {
    const reading=s.readings[sampleK];
    if(!reading) return "No estimate at "+degrees(sampleK);
    const [value,method]=reading;
    const basis={ambient:"nearby room value",nominal:"room estimate",linear:"interpolated",secant:"from mean expansion",point:"profile input",handbook:"handbook fit",polynomial:"model fit",equation:"equation"}[method];
    return fmt(value,s.key,s)+" at "+degrees(sampleK)+" · "+basis;
  }
  function datasets(row) {
    const groups=activeSeries(), section=el("datasets");
    section.innerHTML=`<div class="data-heading"><h2>Datasets</h2><small>${groups.length} for ${profileUnits[propertyKey][0].toLowerCase()}</small></div>
      <p>${groups.length>1?"Each dataset is separate. The selected source can change with temperature. ":""}${groups.some(s=>s.points.length)?"Circles mark table entries. Lines show individual models or interpolations.":""}</p>`+
      groups.map(s=>{
        const src=s.source, active=row&&row[1]===s.number;
        const mixed=uniq(s.input_basis).length>1;
        const pairs=s.values.map((v,i)=>{
          const t=s.temperatures[i], original=s.original_temperatures[i];
          const native=original&&original[1]!==tempScale()?" ("+original[0]+" "+escape(unit(original[1]))+")":"";
          return (t==null?"":degrees(t)+native+" → ")+String(v)+(mixed?" · "+escape(s.input_basis[i]):"");
        });
        const info=s.method==="polynomial"?`Polynomial in kelvin from ${s.temperatures.map(degrees).join(" to ")} · ${escape(unit(s.unit))} · Coefficients, constant first: ${s.coefficients.join(", ")}`:
          s.method==="handbook"?`Handbook fit from ${s.temperatures.map(degrees).join(" to ")} · ${escape(unit(s.unit))} · Coefficients ${s.coefficients.join(", ")}`:
          s.method==="equation"?`Source equation from ${s.temperatures.map(degrees).join(" to ")}`:
           s.temperatures.length?`${escape(unit(s.unit))} · ${pairs.join(" &nbsp; / &nbsp; ")}`:`${pairs[0]} ${escape(unit(s.unit))} · No numeric test temperature`;
        const ids=s.row_ids.flatMap((group,i)=>group.map((uid,j)=>{
          const reading=s.readings[sampleK];
          const used=reading && (!s.temperatures.length||reading[2].includes(s.temperatures[i]));
          return {used,option:option(uid,[used?(active?"Used":"Basis"):"",s.temperatures.length?degrees(s.temperatures[i]):"Room",
              group.length>1?"#"+(j+1):"",uid.slice(0,8)].filter(Boolean).join(" · "))};
        })).sort((a,b)=>Number(b.used)-Number(a.used)).map(x=>x.option);
        const traceItems=ids.length?ids:s.material_ids.map(id=>option(id,id));
        return `<details id="source-${s.number}" ${active||groups.length===1?"open":""}>
          <summary>${sourceLabel(s)} · ${escape(src.material)} · ${escape(src.route)} · ${escape(originLabels[s.origin]||s.origin)} ${s.proxy?'<span class="pill proxy">Proxy</span>':""} ${active?'<span class="pill">Selected</span>':""}<span class="series-reading">${escape(readingLabel(s))}</span></summary>
          <p>${escape(src.condition)}</p>
          ${paragraph("Proxy",s.proxy)}
          ${paragraph("Basis",inputBasis(s))}
          <p class="input-values">${info}</p>
          ${s.reference_K===null?"":paragraph("Reference temperature",degrees(s.reference_K))}
          <p>${escape(src.notes)}</p><p>${escape(src.locator)}</p>
          <div class="source-actions">${external(src.url,"Open source")}
          <span>${escape(src.identifier)}</span>${datasetChoice(s)}</div>
          ${datasetCode(s)}
          ${traceItems.length?`<div class="record-links"><select aria-label="Record from ${sourceLabel(s)}">${traceItems.join("")}</select>
            <button type="button" class="link" data-inspect="${s.number}">Inspect record →</button></div>`:""}
          </details>`;
      }).join("");
    section.querySelectorAll("[data-code]").forEach(b=>b.onclick=()=>{
      const target=el(b.getAttribute("aria-controls"));
      target.hidden=!target.hidden;
      b.setAttribute("aria-expanded",String(!target.hidden));
    });
    section.querySelectorAll("[data-copy-source]").forEach(b=>b.onclick=()=>{
      copyCode(el("use-"+b.dataset.copySource).querySelector("pre"));
    });
    section.querySelectorAll("[data-near]").forEach(b=>b.onclick=()=>{
      selectSample(b.dataset.k);
      const item=el("source-"+b.dataset.near);
      item.open=true;
      item.querySelector("summary").focus({preventScroll:true});
      item.scrollIntoView({block:"nearest"});
    });
    section.querySelectorAll("[data-inspect]").forEach(button=>{
      button.onclick=()=>{
        const id=button.previousElementSibling.value;
        const series=metal.series[Number(button.dataset.inspect)];
        const scope={term:id,property:propertyKey==="E_dynamic"?"E":propertyKey==="nu_dynamic"?"nu":propertyKey};
        if(series.method==="equation") {
          scope.kind="fit";
          scope.fit=id;
          scope.key=propertyKey;
          if(series.readings[sampleK]) scope.temperature=String(sampleK);
        }
        browse(scope);
      };
    });
  }
