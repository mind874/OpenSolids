  // Tests keep an independent coordinate axis. A point on a tensile trace
  // does not define a scalar property or an interpolation law in temperature.
  const testKinds={"tests:stress_strain":"Stress–strain tests","tests:fatigue":"Fatigue tests","tests:creep":"Creep tests","tests:tensile_rate":"Tensile rate fits"};
  const ratesFor=p=>(p.published_models||[]).filter(m=>m.kind==="tensile_rate_fit");
  const testRows=(p,key)=>key==="tests:tensile_rate"?ratesFor(p).map(m=>m.publication):p.tests?.[key.slice(6)]||[];
  const testT=r=>r.loading?.temperature_range_degF?r.loading.temperature_range_degF.join("–")+" °F · in phase":r.temperature_K==null?(r.temperature_label||"Unspecified temperature"):r.temperature_K+" K";
  const hasTest=(p,key,range)=>testRows(p,key).some(r=>!range||
    (range[0]===range[1]&&r.temperature_K===range[0]));
  const testSummary=p=>Object.keys(testKinds).filter(k=>testRows(p,k).length)
    .map(k=>testKinds[k]+" · "+testRows(p,k).length).join(" / ");
  const selectedSpecimens=new Map();
  const curveName=r=>r.specimen_id+" · "+testT(r);
  const curves=p=>p.tests?.stress_strain||[];
  const selectedCurve=p=>curves(p).find(r=>r.specimen_id===selectedSpecimens.get(p.id))||curves(p)[0];

  function prepareTests(){
    const active=view.filter(p=>curves(p).length);
    el("stressSection").hidden=!active.length;
    el("stressPlot").replaceChildren();
    el("testPickers").innerHTML=active.map(p=>{
      const idx=view.indexOf(p),tests=curves(p),r=selectedCurve(p);
      const select=tests.length===1?`<p>${escape(curveName(r))}</p>`:
        `<label>Specimen · ${tests.length} available<select data-test="${idx}">
          ${tests.map(t=>option(t.specimen_id,curveName(t))).join("")}</select></label>`;
      const badge=view.length===1?"":`<strong style="color:${colors[idx]}">${["●","■","▲","◆"][idx]} ${escape(p.id)}</strong>`;
      return `<div>${badge}${select}<p class="subtle" id="testLabel${idx}"></p></div>`;
    }).join("");
    for(const selector of el("testPickers").querySelectorAll("select")){
      const p=view[+selector.dataset.test];
      selector.value=selectedCurve(p).specimen_id;
      selector.onchange=()=>{
        selectedSpecimens.set(p.id,selector.value);
        renderTests();
        setDetailLocation();
      };
    }
    el("rateSection").hidden=!view.some(p=>ratesFor(p).length);
    const only=!activeKeys().length&&view.some(p=>p.tests||ratesFor(p).length);
    el("profileDetail").querySelector(".profile-layout").classList.toggle("tests-only",only);
    const where=only?".profile-trail":"#scalarPanel .downloads";
    document.querySelector(where).append(el("saveSnapshot"));
    if(active.length)renderTests();
    drawRates();
    renderCases();
  }

  function renderTests(){
    const code=["import opensolids as osl"],notes=new Set(),sources=[];
    for(const [i,p] of view.entries()){
      const r=selectedCurve(p);
      if(!r){notes.add(p.id+" has no stress–strain series.");continue;}
      const id=JSON.stringify(p.id),specimen=JSON.stringify(r.specimen_id);
      const name=view.length===1?"curve":"curve"+(i+1);
      code.push(`${name}, = osl.get(${id}).stress_strain(specimen_id=${specimen})`,
        `print(${name}.strain, ${name}.stress_Pa)`);
      const rate=r.nominal_rate_per_s===null?"rate unspecified":r.nominal_rate_per_s+" s⁻¹";
      el("testLabel"+i).textContent=[r.loading,rate,r.strain.length+" "+r.basis+" points",r.source_id].join(" · ");
      const s=p.observations.sources[r.source_id];
      sources.push(`<p>${pinned(p)} · ${external(s.url,r.source_id)} · ${escape(r.notes||s.title)}</p>`);
      if(r.loading==="compression")notes.add("Compression uses negative stress and strain.");
      if(r.loading==="tension"&&r.basis==="reported")
        notes.add("Three tension points per bar. No yield point or continuous flow curve is implied.");
      if(r.basis==="digitized")notes.add("Approximate plotted series. Reading resolution ≈ "+
        shortNumber(100*r.strain_reading_allowance)+" percentage points and "+shortNumber(r.stress_reading_allowance_Pa/1e6)+
        " MPa. These points share a plotted series. Drawing order does not establish a loading history.");
    }
    el("stressSources").innerHTML=sources.join("");
    el("stressNote").textContent=[...notes].join(" ");
    el("stressSnippet").textContent=code.join("\n");
    drawStress();
  }

  function drawStress(){
    if(el("stressSection").hidden||el("profileDetail").hidden||el("galleryView").hidden)return;
    const host=el("stressPlot");
    const dots=view.flatMap((p,i)=>{
      const r=selectedCurve(p);
      return r?r.strain.map((x,j)=>[x*100,r.stress_Pa[j]/1e6,i,r.row_ids[j],r.specimen_id]):[];
    });
    if(!dots.length)return;
    const {svg,X,Y}=plotGrid(host,dots,null,x=>x,"True stress in MPa against strain in percent",false,"True strain (%)");
    for(const [x,y,i,id,specimen] of dots){
      const title=specimen+" · "+shortNumber(x)+"% · "+shortNumber(y)+" MPa";
      const r=selectedCurve(view[i]).basis==="reported"?4.5:2.65;
      const shape=[`<circle r="${r}"`,`<rect x="-${r}" y="-${r}" width="${2*r}" height="${2*r}"`,
        `<path d="M0 ${-(r+1)}L${r+1} ${r}H${-r-1}Z"`,`<path d="M0 ${-(r+1)}L${r+1} 0L0 ${r+1}L${-r-1} 0Z"`][i];
      svg.push(`<g data-marker="${escape(id)}" transform="translate(${X(x)} ${Y(y)})"><title>${escape(title)}</title>
        ${shape} stroke="${colors[i]}" fill="${colors[i]}" fill-opacity=".28" stroke-width="1.4"/></g>`);
    }
    host.innerHTML=svg.join("")+"</svg>";
  }

  function exportStress(){
    csvDownload("stress-strain.csv",view.flatMap(p=>{
      const r=selectedCurve(p);
      return r?r.strain.map((strain,i)=>({
        condition_id:p.id,specimen_id:r.specimen_id,loading:r.loading,temperature_K:r.temperature_K,
        temperature_label:r.temperature_label,nominal_rate_per_s:r.nominal_rate_per_s,
        strain,stress_Pa:r.stress_Pa[i],basis:r.basis,strain_reading_allowance:r.strain_reading_allowance,
        stress_reading_allowance_Pa:r.stress_reading_allowance_Pa,source_id:r.source_id,
        row_id:r.row_ids[i],numerical_hash:r.numerical_hash,revision:r.revision,notes:r.notes
      })):[];
    }));
  }

  function renderCases(){
    const host=el("testCases");
    const val=(n,m=1)=>n==null?"—":shortNumber(n*m);
    const table=(labels,rows,caption)=>`<div class="scroll" tabindex="0" aria-label="${caption}"><table>
      <thead><tr>${labels.map(t=>`<th scope="col">${escape(t)}</th>`).join("")}</tr></thead>
      <tbody>${rows.map(row=>`<tr>${row.map(cell=>`<td>${escape(cell)}</td>`).join("")}</tr>`).join("")}</tbody>
      </table></div>`;
    const pieces=[];
    for(const [key,label] of [["fatigue","Fatigue"],["creep","Creep"]]){
      const tests=view.filter(p=>p.tests?.[key]),n=tests.reduce((cnt,p)=>cnt+p.tests[key].length,0);
      if(!tests.length)continue;
      const fatigue=key==="fatigue";
      const groups=tests.map(p=>{
        const cases=p.tests[key];
        const models=(p.published_models||[]).filter(m=>m.kind===(fatigue?"tmf_fit":"creep_rate_fit"));
        const fits=models.map(m=>{
          const pub=m.publication;
          const call=fatigue?"tmf_fit()":"creep_rate_fit("+pub.temperature_K+")";
          const note=fatigue?"In-phase waveform only · 0.0056 Hz · 45–9,750 cycles. The reported stresses use a nominal modulus. Table 7 implies 25.3 million psi and the text gives 25 million.":
            "Rate fit only · "+pub.temperature_K+" K · initial stress "+pub.stress_range_Pa.map(s=>shortNumber(s/1e6)).join("–")+" MPa";
          return `<p class="note">${escape(note)} ${escape(pub.locator)}</p><pre>osl.get("${escape(p.id)}").${call}</pre>`;
        }).join("");
        const columns=fatigue?["Test","Temperature","Criterion","Count","Control","Stress amp. (MPa)","Strain amp. (%)","Ratio","Hold per extreme (s)","Source"]:
          ["Test","Temperature",cases[0].initial_stress_Pa==null?"Rupture stress (MPa)":"Initial stress (MPa)","Result","Value (SI)","Withheld","Source"];
        const rows=fatigue?cases.map(r=>[r.case_id||r.specimen_id,testT(r),r.right_censored?"Censored · "+labelText(r.endpoint):labelText(r.endpoint),
          (r.right_censored?"≥ ":"")+(r.approximate?"≈ ":"")+r.count+" "+r.count_unit+"s",r.control,r.calculated_stress_amplitude_Pa!=null?"Calculated · "+val(r.calculated_stress_amplitude_Pa,1e-6):(r.approximate?"≈ ":"")+val(r.stress_amplitude_Pa,1e-6),
          val(r.strain_amplitude,100)+(r.plastic_strain_amplitude==null?"":" total / "+val(r.plastic_strain_amplitude,100)+" plastic"),r.ratio==null?"—":r.ratio+" "+r.ratio_kind,val(r.hold_per_extreme_s),r.source_id]):
          cases.flatMap(r=>Object.entries(r.results).map(([k,v])=>[r.case_id||r.specimen_id,testT(r),val(r.stress_Pa,1e-6),
            labelText(k),val(v.value)+" "+v.unit,r.withheld.map(labelText).join(", ")||"—",r.source_id]));
        return `<details${tests.length===1&&!activeKeys().length?" open":""}>
          <summary>${pinned(p)} · ${cases.length} test${cases.length===1?"":"s"}</summary>
          ${table(columns,rows,label+" measurements")}
          <pre>osl.get("${escape(p.id)}").${key}_tests()</pre>${fits}</details>`;
      });
      const limit=fatigue?"Censored tests (≥) give lower bounds. Approximate counts and amplitudes (≈) are chart readings. See CSV for extraction allowances.":"Rates and rupture times are distinct results. The same test can have several reported values.";
      pieces.push(`<article class="panel"><div class="line"><h2>${label} tests · ${n}</h2>
        <button class="link" type="button" data-cases="${key}">${label} CSV ↓</button></div>
        <p class="note">${limit} Only explicitly listed fits have a calibration.</p>${groups.join("")}</article>`);
    }
    host.hidden=!pieces.length;
    host.innerHTML=pieces.join("");
    for(const b of host.querySelectorAll("[data-cases]")){
      const key=b.dataset.cases;
      b.onclick=()=>{
        const rows=view.flatMap(p=>(p.tests?.[key]||[]).map(row=>Object.fromEntries(
          Object.entries(row).map(([k,v])=>[k,v!==null&&typeof v==="object"?JSON.stringify(v):v]))));
        csvDownload(key+"-tests.csv",rows);
      };
    }
  }

  function rateSeries(){
    const room=textValue("rateTemp")==="room";
    return view.flatMap((p,i)=>ratesFor(p).filter(m=>(m.publication.temperature_K===null)===room)
      .map(m=>({p,i,model:m,pub:m.publication})));
  }
  function rateValue(pub,k,x){
    const [a,b]=pub.rate_range_per_s;
    if(!Number.isFinite(x)||x<a||x>b)return null;
    const c=pub.coefficients[k];
    return c.b+c.m*Math.log10(x);
  }
  function drawRates(){
    if(el("rateSection").hidden||el("profileDetail").hidden||el("galleryView").hidden)return;
    const host=el("ratePlot"),k=textValue("rateKey"),query=textValue("rateProbe");
    const rate=validNumber(query)?+query:NaN;
    const items=rateSeries(),first=items[0].pub,unit=first.coefficients[k].unit;
    const sample=items.flatMap(({pub})=>pub.nominal_rates_per_s.map(r=>[r,rateValue(pub,k,r)]));
    const {svg,X,Y,inverse}=plotGrid(host,sample,null,Math.log10,keyName(k)+" in "+unit+" by log strain rate",false,"log₁₀ strain rate (1/s)");
    const code=["import opensolids as osl"],readings=[];
    for(const {p,i,pub} of items){
      const [lo,hi]=pub.rate_range_per_s,y=rateValue(pub,k,rate);
      svg.push(`<path data-fit="${i}" d="M${X(lo)} ${Y(rateValue(pub,k,lo))}L${X(hi)} ${Y(rateValue(pub,k,hi))}" stroke="${colors[i]}" stroke-width="2.4" stroke-dasharray="${["none","7 3","3 2","10 3 2 3"][i]}"/>`);
      for(const r of pub.nominal_rates_per_s){
        const v=rateValue(pub,k,r);
        svg.push(`<circle cx="${X(r)}" cy="${Y(v)}" fill="#fffefa" stroke="${colors[i]}" stroke-width="1.8" r="4.5" data-rate="${r}"><title>${r}/s · fit ${shortNumber(v)} ${unit}</title></circle>`);
      }
      readings.push(`<div>${pinned(p)} <strong>${y===null?"Outside fit":shortNumber(y)+" "+unit}</strong></div>`);
      if(y!==null){
        svg.push(`<circle cx="${X(rate)}" cy="${Y(y)}" fill="${colors[i]}" r="5.5" pointer-events="none"/>`);
        const name="fit"+(items.length===1?"":i+1);
        code.push(`${name} = osl.get("${p.id}").tensile_rate_fit(${pub.temperature_K??"None"})`,
          `print(${name}.${k}(${rate}, units="${unit}"))`);
      }
    }
    host.innerHTML=svg.join("")+"</svg>";
    el("rateNote").textContent="Lines show published fits. Open circles mark calculated values at nominal test rates. Choose a rate from "+
      first.rate_range_per_s.join(" to ")+" 1/s. No temperature interpolation.";
    el("rateResults").innerHTML=readings.join("");
    el("rateSnippet").textContent=code.length>1?code.join("\n"):"Select a rate within the displayed interval.";
    el("copyRate").disabled=code.length===1;
    el("rateCitation").innerHTML=external(first.url+"#page=76",first.locator);
    host.onclick=e=>{
      const marker=e.target.closest("[data-rate]");
      const x=marker?+marker.dataset.rate:10**inverse(e.clientX-host.getBoundingClientRect().left);
      if(!items.some(({pub})=>rateValue(pub,k,x)!==null))return;
      el("rateProbe").value=shortNumber(x);drawRates();setDetailLocation();
    };
  }
  function exportRates(){
    csvDownload("tensile-rate-fits.csv",rateSeries().flatMap(({p,pub,model})=>
      pub.nominal_rates_per_s.map(r=>({
        condition_id:p.id,temperature_K:pub.temperature_K,temperature_label:pub.temperature_label,strain_rate_per_s:r,
        sigma_y_02_Pa:rateValue(pub,"sigma_y_02",r)*1e6,sigma_uts_Pa:rateValue(pub,"sigma_uts",r)*1e6,
        elongation:rateValue(pub,"elongation",r)/100,basis:"published strain rate fit",source:pub.source,locator:pub.locator,
        source_sha256:pub.source_sha256,model_sha256:model.sha256,condition_revision:p.revision
      }))));
  }
