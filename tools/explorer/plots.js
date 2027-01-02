  // Shared axes use display coordinates. The selected temperature stays in kelvin.
  function ticks(values,count) {
    let lo=Math.min(...values), hi=Math.max(...values);
    if(lo===hi) {
      const pad=Math.max(Math.abs(lo)*.04,.00001);
      lo-=pad; hi+=pad;
    }
    const raw=(hi-lo)/count, magnitude=10**Math.floor(Math.log10(raw));
    const step=magnitude*[1,2,2.5,5,10].find(x=>x*magnitude>=raw);
    const first=Math.floor(lo/step), last=Math.ceil(hi/step);
    return Array.from({length:last-first+1},(_,i)=>Number(((first+i)*step).toPrecision(10)));
  }
  function plotPath(series,X,Y) {
    return (series.line_points||series.points).map(([t,v],i)=>
        (!i||series.breaks.includes(i)?"M":"L")+X(t).toFixed(2)+" "+Y(v).toFixed(2)).join(" ");
  }
  function plotGrid(host,points,scale,scaled,label,compact=false,xLabel=null) {
    const width=Math.max(210,host.clientWidth), height=compact?204:width<440?222:265;
    const small=width<460, font=small?11:12;
    const ys=ticks(points.map(p=>p[1]),4.5);
    const left=14+Math.max(...ys.map(t=>shortNumber(t).length))*font*.6;
    const xs=ticks(points.map(p=>scaled(p[0])),Math.max(2,Math.floor((width-left-29)/75)));
    const floor=xLabel===null?{K:0,degC:-273.15,degF:-459.67}[scale]:-Infinity;
    const right=width-Math.max(21,shortNumber(xs.at(-1)).length*font*.34+4);
    const top=24, bottom=height-49;
    const X=t=>left+(scaled(t)-xs[0])/(xs.at(-1)-xs[0])*(right-left);
    const Y=v=>bottom-(v-ys[0])/(ys.at(-1)-ys[0])*(bottom-top);
    const svg=[`<svg role="img" aria-label="${escape(label)}" viewBox="0 0 ${width} ${height}" font-size="${font}" fill="#4d6571">`];
    xs.forEach((t,i)=>{
      if(t<floor) return;
      const x=left+i/(xs.length-1)*(right-left);
      svg.push(`<path d="M${x} ${top}V${bottom}" stroke="#edf2f3"/><text x="${x}" y="${bottom+19}" text-anchor="middle">${shortNumber(t)}</text>`);
    });
    ys.forEach(t=>{
      svg.push(`<path d="M${left} ${Y(t)}H${right}" stroke="#dae6e7"/><text x="${left-9}" y="${Y(t)+4}" text-anchor="end">${shortNumber(t)}</text>`);
    });
    svg.push(`<text x="${(left+right)/2}" y="${height-7}" text-anchor="middle">${xLabel===null?"Temperature ("+unit(scale)+")":escape(xLabel)}</text>`);
    const inverse=x=>xs[0]+(x-left)*(xs.at(-1)-xs[0])/(right-left);
    return {svg,X,Y,width,top,bottom,left,right,inverse};
  }

  // Exact records stay discrete, including when all the rows are unheld.
  const graphable=new Set(["k","cp","rho","diffusivity","E","shear_modulus","nu",
    "alpha_mean","alpha","eps_th","sigma_y","sigma_uts","electrical_resistivity",
    "electrical_conductivity","lorenz_number","thermopower","fracture_toughness","bulk_modulus",
    "longitudinal_modulus","elongation","reduction_area","reduction_of_area"]);
  function drawTests(g) {
    const host=el("testGraph");
    if(!host || !g || !graphable.has(g.property)) return;
    const scale=el("scale").value, equation=g.kind==="fit";
    if(!["K","degC","degF"].includes(scale)) return;
    let vals, unitsLabel, transform;
    if(equation) {
      vals=g.chart.points;
      unitsLabel=g.chart.symbol;
      transform=t=>inScale(t,scale);
    } else {
      // Only show the filtered rows, in their printed property units.
      vals=g.rows.map((r,i)=>[r.coordinates?.[scale],Number(r.value),i,r])
        .filter(([t,v])=>Number.isFinite(t)&&Number.isFinite(v));
      if(new Set(vals.map(p=>p[0])).size<2 || new Set(vals.map(p=>p[3].unit)).size!==1) return;
      unitsLabel=unit(vals[0][3].unit);
      transform=t=>t;
    }
    const label=seriesTitle(g)+(unitsLabel?" · "+unitsLabel:"");
    host.hidden=false;
    const {svg,X,Y}=plotGrid(host,vals,scale,transform,label,true);
    let foot;
    if(equation) {
      svg.push(`<path data-fit d="${plotPath(g.chart,X,Y)}" fill="none" stroke="#087769" stroke-width="2.4"/>`);
      foot="Equation sampled in Python."+(g.chart.breaks.length?" Each branch is drawn separately.":"");
    } else {
      let flagged=false;
      for(const [t,v,i,r] of vals){
        const hold=held(r);
        flagged=flagged||hold;
        const title=[hold?"Held":"",r.specimen_id,t+" "+unit(scale),r.value+" "+unitsLabel]
          .filter(Boolean).join(" · ");
        const mark=hold?'<path d="M0 -5 L5 0 L0 5 L-5 0 Z" fill="#a84716"/>':
          '<circle r="4" fill="#087769"/>';
        svg.push(`<g data-test="${i}" transform="translate(${X(t)} ${Y(v)})">
          <title>${escape(title)}</title><circle r="8" class="halo" fill="transparent"/>${mark}</g>`);
      }
      foot="Select a point or a table row. Values are shown only at recorded temperatures.";
      if(flagged)foot+=" Orange diamonds mark results on hold.";
    }
    svg.push("</svg>");
    host.innerHTML=`<div class="line"><strong>${escape(label)}</strong>
      <span id="testValue"></span></div>${svg.join("")}<div class="subtle">${foot}</div>`;
    host.onclick=event=>{
      const mark=event.target.closest("[data-test]");
      if(!mark) return;
      selectRow(Number(mark.dataset.test));
      centerRow();
    };
    highlightTest(g,selected);
  }
  function centerRow() {
    const current=el("readings")?.querySelector('[aria-current="true"]');
    if(!current) return;
    const viewport=current.closest(".tablewrap");
    const box=viewport.getBoundingClientRect();
    viewport.scrollTop+=current.getBoundingClientRect().top-box.top-box.height/2;
  }
  function highlightTest(g,index) {
    const host=el("testGraph");
    if(!host||host.hidden||g.kind==="fit")return;
    host.querySelectorAll("[data-test]").forEach(dot=>dot.classList.toggle("marked",Number(dot.dataset.test)===index));
    const r=g.rows[index];
    if(!r) return;
    const scale=el("scale").value;
    const t=r.coordinates?r.coordinates[scale]+" "+unit(scale):r.temperature;
    el("testValue").textContent=[held(r)?"Held":"",t,r.value+" "+unit(r.unit)].filter(Boolean).join(" · ");
  }
  window.addEventListener("resize",()=>{
    if(!el("lookupView").hidden && matches.length) drawTests(matches[chosen]);
  });
