  // Unlocated reports can share a property axis, never a temperature axis.
  function drawNominal(host,foot,showSpread){
    host.onclick=null;host.replaceChildren();foot.replaceChildren();
    const rows=[];
    view.forEach((p,i)=>{
      const d=specific(p,prop).find(d=>d.method==="nominal");
      if(!d)return;
      const e=d.evidence[0]?.[0];
      const u=showSpread&&e?.uncertainty_SI!=null?shown(prop,e.uncertainty_SI):0;
      rows.push({p,i,color:colors[i],v:shown(prop,d.values[0]*G.factors[d.key][d.unit]),u});
    });
    if(rows.length<2){
      if(!rows.length)foot.textContent="No series for this selection.";
      return;
    }
    const w=Math.max(190,host.clientWidth),l=36,r=w-29,h=rows.length*39+40;
    const span=ticks(rows.flatMap(row=>[row.v-row.u,row.v+row.u]),Math.max(2,Math.floor((r-l)/95)));
    const x=v=>l+(v-span[0])*(r-l)/(span.at(-1)-span[0]);
    const parts=[`<svg class="nominal-axis" viewBox="0 0 ${w} ${h}" role="img" fill="#4d6571" font-size="11" aria-label="Nominal comparison, ${escape(keyName(prop))}">`];
    span.forEach((v,j)=>{
      const width=(r-l)/(span.length-1);
      const anchor=j===0?"start":j===span.length-1?"end":"middle";
      const text=shortNumber(v);
      if(j&&j<span.length-1&&(text.length+1)*7>width*.76)return;
      parts.push(`<path d="M${x(v)} 3 V${h-27}" stroke="#dbe5e4"/><text x="${x(v)}" y="${h-8}" text-anchor="${anchor}">${escape(text)}</text>`);
    });
    rows.forEach(({p,i,color,v,u},j)=>{
      const y=21+j*39;
      parts.push(`<g data-nominal="${p.slug}"><title>${escape(p.id)} · ${shortNumber(v)} ${escape(symbols(prop))}</title>
        <text x="14" y="${y+4}" fill="${color}" font-size="13" font-weight="700" text-anchor="middle">${i+1}</text>
        <path d="M${l} ${y}H${r}" stroke="#edf2f3"/>`);
      if(u)parts.push(`<path data-spread="" d="M${x(v-u)} ${y}H${x(v+u)}M${x(v-u)} ${y-5}v10M${x(v+u)} ${y-5}v10" stroke="${color}" stroke-width="1.7"/>`);
      parts.push(`<circle fill="${color}" cx="${x(v)}" cy="${y}" r="5.5" stroke="white" stroke-width="1.5"/></g>`);
    });
    host.innerHTML=parts.join("")+"</svg>";
    foot.textContent=keyName(prop)+(symbols(prop)?" ("+symbols(prop)+")":"")+" · In selection order · No assigned temperature";
  }

  function nominalEvidence(trace){
    if(!trace.length)return "";
    return trace.map(e=>{
      const v=[e.specimen_id||e.statistic,e.original_value+" "+e.original_unit,e.n?"n = "+e.n:"",e.original_temperature].filter(Boolean);
      return paragraph("Source reading",v.join(" · "));
    }).join("");
  }

  function tensorPanel(p,key){
    const d=G.tensors[p.id];
    if(!d||!/^C\d+_dynamic$/.test(key))return "";
    const val=x=>escape(shortNumber(shown(key,x)));
    const order=["11","22","33","23","31","12"];
    const th=s=>`<th>${s}</th>`;
    const results=d.young.map((x,i)=>[0,45,90][i]+"° · "+Number(shown(key,x).toPrecision(4))).join(" / ");
    return `<details class="tensor">
      <summary>Dynamic stiffness · ${escape(symbols(key))}</summary>
      <p>Angle from build axis ${escape(d.axis)}. Calculated dynamic Young’s modulus in ${escape(symbols(key))}.</p>
      <p data-directional="">${results}</p>
      <div class="tensor-scroll" tabindex="0" role="region" aria-label="Dynamic stiffness matrix">
        <table><caption>Voigt order · engineering shear strain</caption>
          <thead><tr>${th("C")}${order.map(th).join("")}</tr></thead>
          <tbody>${d.matrix.map((row,j)=>`<tr>${th(order[j])}${row.map(x=>`<td>${val(x)}</td>`).join("")}</tr>`).join("")}</tbody>
        </table>
      </div>
      <p>One fitted spectrum. No static constants or propagated uncertainties.</p>
    </details>`;
  }
