"use strict";
(() => {
  const el = id => document.getElementById(id);
  const data = JSON.parse(el("data").textContent);
  const receipt = data.receipt;
  const names = {
    k:"Thermal conductivity", cp:"Specific heat", rho:"Density", diffusivity:"Thermal diffusivity",
    alpha:"Local expansion coefficient", alpha_mean:"Mean expansion coefficient",
    eps_th:"Thermal strain", E:"Young’s modulus",
    nu:"Poisson’s ratio", sigma_y:"Yield strength", sigma_uts:"Ultimate tensile strength",
    apparent_tensile_modulus:"Apparent tensile modulus", compressive_flow_stress:"Compressive flow stress",
    vickers_hardness:"Vickers hardness", shear_modulus:"Shear modulus", creep_reduction_area:"Creep reduction of area",
    creep_rupture_time:"Time to rupture", creep_strain:"Creep strain", minimum_creep_rate:"Minimum creep rate",
    creep_elongation:"Creep elongation", primary_creep_time:"Primary creep duration", steady_creep_rate:"Steady creep rate",
    reduction_area:"Reduction of area · Sonntag et al.", strain_hardening_exponent:"Strain-hardening exponent",
    elongation:"Elongation", fatigue_life_cycles:"Fatigue test · cycles", initial_loading_strain:"Initial loading strain",
    fatigue_reversals:"Fatigue test · reversals", compressive_yield:"Compressive yield · 0.2% offset",
    modulus_of_toughness:"Modulus of toughness", reduction_of_area:"Reduction of area",
    bulk_modulus:"Bulk modulus", longitudinal_modulus:"Longitudinal modulus",
    fracture_toughness:"Fracture toughness", electrical_conductivity:"Electrical conductivity",
    electrical_resistivity:"Electrical resistivity", lorenz_number:"Lorenz number",
    thermopower:"Thermopower",
    tmf_cycles:"Thermomechanical fatigue · cycles", emissivity_ir:"Effective emissivity · 3–5 μm camera",
    creep_rate_excel:"Secondary creep rate · Excel", creep_rate_matlab:"Secondary creep rate · MATLAB",
    sigma_y_true:"True stress at yield", sigma_uts_true:"True stress at UTS", strain_at_uts_true:"True strain at UTS",
    stress_true_005:"True stress at 0.05 strain", stress_true_010:"True stress at 0.10 strain",
    stress_true_020:"True stress at 0.20 strain"
  };
  const short = { k:"Conductivity", cp:"Heat capacity", rho:"Density", diffusivity:"Diffusivity",
    alpha:"Expansion", eps_th:"Thermal strain", E:"Modulus", nu:"Poisson’s ratio",
    sigma_y:"Yield", sigma_uts:"UTS" };
  const units = {degC:"°C", degF:"°F", "W/(m*K)":"W/(m·K)", "J/(kg*K)":"J/(kg·K)",
    "MPa*m^0.5":"MPa·√m", "Pa*m^0.5":"Pa·√m", "microohm*m":"µΩ·m", "ohm*m":"Ω·m",
    "1e-8 V^2/K^2":"10⁻⁸ V²/K²", "V^2/K^2":"V²/K²", "microvolt/K":"µV/K",
    "mm^2/s":"mm²/s", "m^2/s":"m²/s", "kg/m^3":"kg/m³", "g/cm^3":"g/cm³", "1":"(dimensionless)"};
  const resultUnit = (u,r) => {
    if (u === "1" && r.life_unit === "cycle") return "cycles";
    if (u === "1" && r.life_unit === "reversal") return "reversals";
    return unit(u);
  };
  const title = p => {
    if (p.startsWith("stress_compressive_true_")) return "True compression stress · −"+Number(p.split("_").at(-1))+"% strain";
    return names[p] || p.replaceAll("_"," ");
  };
  const seriesTitle = g => {
    if (g.method === "dynamic_ultrasonic") return title(g.property)+" · ultrasonic";
    if (g.method === "tensile_unload_reload") return "Young’s modulus · unload and reload";
    if (g.method === "compact_tension") return "Fracture toughness · compact tension";
    if (g.property === "E" && g.method === "tensile_elastic_slope") return "Elastic slope in tension";
    if (g.property === "E" && g.method === "dynamic_flexural") return "Dynamic modulus in bending";
    if (g.property === "shear_modulus" && g.method === "dynamic_torsional") return "Dynamic shear modulus";
    return title(g.property);
  };
  const unit = u => units[u] || u || "";
  const count = n => n.toLocaleString("en-US");
  const uniq = values => [...new Set(values)];
  const escape = value => String(value ?? "").replace(/[&<>"']/g, c => (
    {"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[c]));
  const option = (v,label) => `<option value="${escape(v)}">${escape(label)}</option>`;
  const kv = (label,v) => v == null || v === "" ? "" :
    `<div><dt>${escape(label)}</dt><dd>${escape(v)}</dd></div>`;
  const paragraph = (label,v) => v == null || v === "" ? "" :
    `<p><strong>${escape(label)}</strong> · ${escape(v)}</p>`;
  const external = (url,label) =>
    `<a href="${escape(url)}" target="_blank" rel="noreferrer noopener">${escape(label)} ↗</a>`;
  const fields = ["family","route","property","kind","term","temperature","scale"];
  const priority = uniq(data.matrix.map(r => r.family));
  const families = uniq(data.series.map(s => s.family)).sort();
  const props = uniq(data.series.map(s => s.property)).sort((a,b) => title(a).localeCompare(title(b)));
  const routes = uniq(data.series.flatMap(s => [s.route,s.process_variant]).filter(Boolean)).sort();
  const held = row => Boolean(row.holds && Object.keys(row.holds).length);
  const rowsIn = groups => groups.reduce((n,g) => n + g.rows.length,0);
  const isRef = s => s.kind !== "observation";
  const isAM = route => data.am_routes.includes(route);
  const filterState = () => Object.fromEntries(fields.map(f => [f,el(f).value]));
  let matches = [], chosen = 0, selected = 0, timer, unavailableLink;

  function start() {
    el("version").textContent = "v" + data.version;
    el("revision").textContent = "Data   " + receipt.data_lock_sha256.slice(0,12) +
      "   /   Observations   " + receipt.observation_revision.slice(0,12);
    el("notice").textContent = data.notice;
    el("showCredits").onclick = () => el("credits").showModal();
    const obs = data.series.filter(s => !isRef(s));
    const stats = [
      [rowsIn(data.series.filter(s => s.kind === "point")),"Reference points"],
      [data.series.filter(s => s.kind === "fit").length,"Source equations"],
      [rowsIn(obs),"Observations"],
      [obs.reduce((n,g) => n + g.rows.filter(held).length,0),"On hold"]
    ];
    el("totals").innerHTML = stats.map(([n,k]) =>
      `<div class="total"><strong>${count(n)}</strong><span>${k}</span></div>`).join("");
    el("family").innerHTML = option("","All materials") +
      [...priority, ...families.filter(f => !priority.includes(f))].map(f => option(f,f)).join("");
    el("route").innerHTML = option("","All routes") + option("AM","All additive") +
      routes.filter(r => r !== "AM").map(r => option(r,r)).join("");
    el("property").innerHTML = option("","All properties") + props.map(p => option(p,title(p))).join("");
    for (const field of fields) {
      el(field).addEventListener(["term","temperature"].includes(field) ? "input" : "change",() => filter(field==="scale"?currentRecord():null));
    }
    el("clear").onclick = () => browse({});
    el("browseAll").onclick = () => browse({});
    el("lookupTab").onclick = () => {
      if (!el("lookupView").hidden) return;
      if (unavailableLink) {
        setLocation(unavailableLink);
        switchTab(false,true);
      } else browse({...filterState(),...currentRecord()});
    };
    el("matrixTab").onclick = () => switchTab(true);
    matrix();
    startGallery();
  }

  function switchTab(matrix,restore=false) {
    el("galleryView").hidden = true;
    el("galleryTab").setAttribute("aria-pressed", "false");
    if(!restore) setLocation(matrix ? "coverage" : "data");
    el("matrixView").hidden = !matrix;
    el("lookupView").hidden = matrix;
    el("matrixTab").setAttribute("aria-pressed",String(matrix));
    el("lookupTab").setAttribute("aria-pressed",String(!matrix));
    window.scrollTo(0,0);
  }
  function currentRecord() {
    const item=matches[chosen];
    if(!item) return {};
    const row=item.rows?.[selected];
    return row?{row:row.row_id}:{fit:item.id,key:item.property};
  }
  let pendingSave;
  function saveRecord() {
    // Coalesce rapid keystrokes into a single, reloadable local link.
    if(pendingSave) return;
    pendingSave=requestAnimationFrame(()=>{
      pendingSave=0;
      if(el("lookupView").hidden||unavailableLink) return;
      const state=new URLSearchParams();
      for(const [k,v] of Object.entries(filterState())) if(v&&!(k==="scale"&&v==="K")) state.set(k,v);
      for(const [k,v] of Object.entries(currentRecord())) state.set(k,v);
      const hash="#data"+(state.size?"?"+state:"");
      if(location.hash!==hash) history.replaceState(null,"",hash);
    });
  }
  function missingLink() {
    // A saved selector belongs to a particular snapshot. Never replace a
    // missing row or equation with the first result from a broader search.
    unavailableLink=location.hash.slice(1);
    matches=[];
    el("matches").textContent="Saved selection unavailable";
    el("position").textContent="";
    el("series").replaceChildren();
    el("detail").innerHTML='<div class="empty"><h2>Record unavailable</h2><p>This link does not match a record or filter in this version. Check the original data version or reset the filters to start a new search.</p></div>';
  }
  function browse(initial,restore=false) {
    let invalid=false;
    for (const f of fields) {
      const control=el(f);
      control.value=initial[f] || (f==="scale"?"K":"");
      if(control.selectedIndex===-1) { control.selectedIndex=0;invalid=true; }
    }
    switchTab(false,restore);
    if(restore) {
      const keys=Object.keys(initial);
      if(invalid||keys.some(k=>![...fields,"row","fit","key"].includes(k))||
          ("row" in initial && (!initial.row||"fit" in initial||"key" in initial))||
          (("fit" in initial||"key" in initial) && !(initial.fit&&initial.key))||
          (initial.temperature&&["RT","unknown"].includes(initial.scale))) return missingLink();
    }
    filter(initial,restore);
  }

  function matrix() {
    const columns = uniq(data.matrix.map(r => r.property));
    const head = columns.map(k => `<th scope="col" title="${escape(title(k))}">${escape(short[k])}</th>`).join("");
    const body = priority.map((family,index) => {
      const matches = data.matrix.filter(r => r.family === family);
      const route = matches[0].route;
      const separate = index && route !== data.matrix.find(r => r.family === priority[index-1]).route;
      const cells = columns.map(key => {
        const r = matches.find(x => x.property === key);
        const labels = [r.unheldRT && "RT", r.unheldUnknown && "unknown"].filter(Boolean).join("/");
        const caption = {
          reference:"Ref · "+r.referenceTemperatures,
          observations_only:"Obs · "+(r.observationTemperatures || labels),
          held_only:"Held", missing:"–"
        }[r.status];
        const status = r.status === "missing" ? "Missing" : caption;
        const text = `${status} · ${family} · ${route} · ${title(key)} · ${r.references} reference conditions at ${r.referenceTemperatures} distinct setpoints · ${r.observations} observations · ${r.held} held · ${r.observationTemperatures} distinct unheld temperatures · ${r.heldOnlyTemperatures} temperatures with only held observations · ${r.unheldRT} unheld RT · ${r.unheldUnknown} unheld unknown temperature`;
        return `<td><button type="button" data-cell="${data.matrix.indexOf(r)}" class="${escape(r.status)}"
          aria-label="${escape(text)}" title="${escape(text)}">${caption}</button></td>`;
      }).join("");
      return `<tr class="${separate?"separate":""}"><th scope="row">${escape(family)}
              <small>${escape(route)}</small></th>${cells}</tr>`;
    }).join("");
    el("matrix").insertAdjacentHTML("beforeend",`<thead><tr><th scope="col">Material · Route</th>${head}</tr></thead><tbody>${body}</tbody>`);
    const picker = el("matrixKey");
    picker.innerHTML = columns.map(key => option(key,title(key))).join("");
    function updateProperty(delta) {
      picker.selectedIndex = (picker.selectedIndex + columns.length + delta) % columns.length;
      for (const row of el("matrix").rows) {
        [...row.cells].forEach((cell,i) =>
          cell.classList.toggle("other-property",i > 0 && i !== picker.selectedIndex + 1));
      }
    }
    picker.onchange = () => updateProperty(0);
    el("previous").onclick = () => updateProperty(-1);
    el("next").onclick = () => updateProperty(1);
    updateProperty(0);
    el("matrix").onclick = event => {
      const button = event.target.closest("button[data-cell]");
      if (button) {
        const target = data.matrix[Number(button.dataset.cell)];
        browse({family:target.family,route:target.route,property:target.property});
        el("family").focus({preventScroll:true});
      }
    };
  }

  const lower = s => String(s || "").toLowerCase();
  const specimens = new Set(data.series.flatMap(g => (g.rows || []).map(r => lower(r.specimen_id))).filter(Boolean));
  const identities = new Set(data.series.flatMap(g => [lower(g.id),lower(g.condition_id)]).filter(Boolean));
  const sourceIDs = new Set(data.series.map(g => lower(g.source)));
  function matchMode(term,route) {
    if (!term) return {};
    const key = term.replace(/[\s_\-\u2010-\u2014()]+/g," ").trim();
    if (Object.hasOwn(data.ambiguous,key)) {
      if (key.includes("6061") && isAM(route)) return {scope:{family:"Al6061",route:"AM"}};
      return {message:data.ambiguous[key]};
    }
    if (Object.hasOwn(data.search_scopes,key)) return {scope:data.search_scopes[key]};
    if (identities.has(term)) return {identity:true};
    if (sourceIDs.has(term)) return {source:true};
    if (specimens.has(term)) return {specimen:true};
    if (/^[a-f0-9]{8,24}$/.test(term)) return {row:true};
    return {};
  }
  // Validate decimal identity before coercion. This prevents a value such as
  // 25.0000000000000001 from becoming the key for a published 25 °C result.
  function decimalKey(text) {
    const match = /^([+-]?)([0-9]*)(?:\.([0-9]*))?(?:[eE]([+-]?[0-9]+))?$/.exec(text);
    if (!match || (!match[2] && !match[3])) return null;
    const fraction = match[3] || "";
    const digits = (match[2]+fraction).replace(/^0+/,"");
    if (!digits) return "0";
    const mantissa = digits.replace(/0+$/,"");
    return (match[1] === "-" ? "-" : "")+mantissa+"e"+
      (Number(match[4] || 0) - fraction.length + digits.length - mantissa.length);
  }
  function temperatureMatch(f) {
    const {scale} = f;
    const text = f.temperature.trim();
    const label = ["RT","unknown"].includes(scale);
    el("temperature").closest(".thermal").classList.toggle("by-label",label);
    el("temperature").disabled = label;
    if (label) {
      el("temperature").value = "";
      return {label:scale};
    }
    if (!text) return {};
    const value = Number(text);
    if (!Number.isFinite(value) || decimalKey(text) !== decimalKey(String(value)))
      return {message:"Enter a finite decimal without units that retains its precision. Choose the scale separately."};
    if (value < ({K:0,degC:-273.15,degF:-459.67})[scale])
      return {message:"The temperature is below absolute zero."};
    return {scale,value};
  }
  function selectedGroup(g, f, term, mode, temp) {
    if (mode.message || temp.message) return;
    if (mode.scope) {
      const s = mode.scope;
      if (s.family !== g.family || (s.id && s.id !== g.id) || (s.route === "AM" && !isAM(g.route))) return;
    }
    if (mode.identity && lower(g.id) !== term && lower(g.condition_id) !== term) return;
    if (mode.source && lower(g.source) !== term) return;
    if (f.family && f.family !== g.family) return;
    if (f.route === "AM" && !isAM(g.route)) return;
    if (f.route === "DED" && !["DED","LP-DED","WAAM","EB-DED"].includes(g.route)) return;
    if (f.route && !["AM","DED"].includes(f.route) && f.route !== g.route && f.route !== g.process_variant) return;
    if (f.property && f.property !== g.property) return;
    if (f.kind && (f.kind === "reference" ? !isRef(g) :
        ["held","unheld"].includes(f.kind) ? isRef(g) : f.kind !== g.kind)) return;
    const related = mode.scope || mode.identity || mode.source ||
      (!mode.row && !mode.specimen && [g.id,g.condition_id,g.family,g.grade,g.route,g.form,g.surface,g.state,g.orientation,g.details,
        g.source,g.pack,g.method,g.property,title(g.property),seriesTitle(g),data.sources[g.source].title].join(" ").toLowerCase().includes(term));
    if (g.kind === "fit") {
      if (!related || temp.label) return;
      if (!temp.scale) return g;
      const [lo,hi] = g.domains[temp.scale];
      return temp.value >= lo && temp.value <= hi ? {...g,requested:temp} : undefined;
    }
    const rows = g.rows.filter(r => {
      if (f.kind === "held" && !held(r) || f.kind === "unheld" && held(r)) return false;
      if (temp.scale && r.coordinates?.[temp.scale] !== temp.value) return false;
      if (temp.label && r.temperature !== temp.label) return false;
      if (mode.specimen) return lower(r.specimen_id) === term;
      if (mode.row) return lower(r.row_id).startsWith(term);
      return related || [r.specimen_id,r.locator,r.flags,...Object.keys(r.holds || {})].join(" ").toLowerCase().includes(term);
    });
    return rows.length ? {...g,rows} : undefined;
  }
  function filter(restore,linked=false) {
    unavailableLink=null;
    const state = filterState();
    const term = state.term.trim().toLowerCase();
    const mode = matchMode(term,state.route);
    const temp = temperatureMatch(state);
    el("temperature").setAttribute("aria-invalid",String(!!temp.message));
    matches = data.series.map(g => selectedGroup(g,state,term,mode,temp)).filter(Boolean);
    const hasRecord=restore?.row||restore?.fit;
    const index=hasRecord?matches.findIndex(g=>restore.row?
        g.rows?.some(r=>r.row_id===restore.row):
        g.kind==="fit"&&g.id===restore.fit&&g.property===restore.key):-1;
    if(linked&&hasRecord&&index<0) return missingLink();
    el("matches").textContent = `${matches.length} matching series`;
    el("series").innerHTML = matches.map((g,i) => {
      const holds = (g.rows || []).filter(held).length;
      const status = g.kind === "fit" ? "Equation" : (g.kind === "point" ? "Reference" :
        holds === g.rows.length ? "Held" : "Observation");
      const style = isRef(g) ? "reference" : (status === "Held" ? "held_only" : "observations_only");
      const n = g.kind === "fit" ? g.domain.join("–")+" K" :
        g.rows.length + (g.rows.length === 1 ? " row" : " rows") + (holds ? " · "+holds+" held" : "");
      return `<button type="button" data-series="${i}" aria-pressed="false">
        <div class="line"><span class="tag ${style}">${status}</span><span class="subtle">${escape(n)}</span></div>
        <strong>${escape(g.family)} · ${escape(seriesTitle(g))}</strong>
        <small>${escape(g.process_variant || g.route)} / ${escape(g.id)}</small>
        </button>`;
    }).join("");
    el("series").scrollTop = 0;
    if (matches.length) {
      choose(Math.max(0,index),index<0?null:restore?.row);
      if(index>0) {
        const item=el("series").children[index];
        el("series").scrollTop=item.offsetTop-el("series").firstElementChild.offsetTop;
      }
    } else {
      saveRecord();
      el("position").textContent = "";
      const label = [state.family,state.route, state.property ? title(state.property) : "", state.term, temp.label || (temp.scale ? temp.value+" "+unit(temp.scale) : "")].filter(Boolean).join(" · ");
      el("detail").innerHTML = `<div class="empty"><div class="eyebrow">No matching data</div><h2>${escape(label || "No records")}</h2>
        <p>${escape(temp.message || mode.message || "The installed catalog has no series for this combination. Data from a different route or temper cannot fill this gap.")}</p>
        ${state.route && !mode.message && !temp.message ? '<button id="otherRoutes" class="border" type="button">Explore other routes</button>' : ""}</div>`;
      if (el("otherRoutes")) el("otherRoutes").onclick = () => browse({...state,route:""});
    }
  }
  el("series").onclick = event => {
    const button = event.target.closest("button[data-series]");
    if (!button) return;
    choose(Number(button.dataset.series));
    el("detail").focus({preventScroll:true});
    if (window.innerWidth <= 800) el("detail").scrollIntoView({block:"start"});
  };

  function testTemperature(row) {
    if (row.loading?.temperature_range_degF) return escape(row.loading.temperature_range_degF.join("–")+" °F waveform");
    if (row.T_K == null) return escape(row.temperature || "unknown");
    const source = escape(row.temperature)+" "+escape(unit(row.temperature_unit));
    return source + (row.temperature_unit === "K" ? "" : `<small>${escape(String(row.T_K))} K</small>`);
  }
  function reading(row) {
    const value = (row.event_observed === false ? "≥ " : "") + (row.loading?.approximate ? "≈ " : "") + String(row.value) +
      (row.uncertainty != null && row.uncertainty !== "" ? " ± "+row.uncertainty : "") + " " + resultUnit(row.unit,row);
    return escape(value);
  }
  function fit(g) {
    const columns = g.columns.map(c => {
      const parts = [
        "Table "+c.table+" · column "+c.column,
        c.formula.replaceAll("_"," "),
        "published unit "+unit(c.unit),
        "equation "+c.equation_K.join("–")+" K",
        c.data_K ? "underlying data "+c.data_K.join("–")+" K" : "",
        c.below_K ? "constant below "+c.below_K+" K" : "",
        c.fit_error_pct ? "fit error (%) "+String(c.fit_error_pct).replaceAll("; ",", ") : "",
      ];
      return "<p>"+escape(parts.filter(Boolean).join(" · "))+"</p>";
    }).join("");
    return `<div class="fitinfo"><strong>${escape(g.domain.join("–"))} K</strong> · SI output ${escape(unit(g.unit))}</div>
      <p>The closed interval reflects the supported data and equation limits. Use the Python evaluator for numerical results.</p>
      ${g.reference ? paragraph("Strain reference",g.reference+" K") : ""}
      ${paragraph("Edition",g.edition_note)}
      <div class="record"><h3>Published fit</h3>${columns}
      ${g.columns.length>1 ? "<p>At a shared endpoint, the higher-temperature equation applies.</p>" : ""}
      <p>Fit error describes agreement with source data. It gives no confidence level for an individual result.</p></div>`;
  }
  function loadingLabel(r) {
    const fields = [];
    if (r.loading?.hold_per_extreme_s != null) {
      const l = r.loading;
      fields.push(l.control === "load" ? l.stress_amplitude_MPa+" MPa amplitude" : l.strain_amplitude_pct+"% strain amplitude",
        l.hold_per_extreme_s+" s at each extreme");
      if (r.event_observed === false) fields.push("Lower bound");
      if (r.flags?.includes("possible duplicate")) fields.push("Possible duplicate");
      if (r.flags?.includes("component conflict")) fields.push("Check reported strain components");
    } else if (r.event_observed === false) fields.push(r.history?.status_basis === "inferred_runout" ? "Inferred runout" : "Reported runout");
    if (r.loading?.mode === "uniaxial tension–tension") {
      const l = r.loading;
      fields.push((l.approximate ? "≈ " : "")+l.stress_amplitude_MPa+" MPa amplitude",
        "R = "+l.ratio, (l.nominal_loading_frequency_Hz ?? l.frequency_options_Hz.join(" or "))+" Hz");
    }
    if (r.loading?.mode === "in_phase_thermomechanical_fatigue") {
      const l=r.loading;
      fields.push(l.temperature_range_degF.join("–")+" °F in phase",l.nominal_loading_frequency_Hz+" Hz",
        l.total_strain_amplitude+" total strain amplitude",l.plastic_strain_amplitude+" plastic strain amplitude");
    }
    if (r.loading?.surface_target_K) fields.push(r.loading.surface_target_K+" K surface target");
    if (r.history?.temperature_half_bar_K) fields.push("Temperature bar ±"+r.history.temperature_half_bar_K+" K");
    if (r.loading?.stress_psi) fields.push(r.loading.stress_psi+" psi rupture strength");
    else if (r.loading?.stress_MPa) fields.push(r.loading.stress_MPa+" MPa initial");
    if (r.loading?.max_stress_MPa) fields.push(r.loading.max_stress_MPa+
      (r.loading.mode === "rotating_beam_fatigue" ? " MPa amplitude" : " MPa peak"));
    if (r.history?.strain_amplitude_pct != null) fields.push(r.history.strain_amplitude_pct+"% strain amplitude");
    if (r.reference_K != null) fields.push("Ref. "+r.reference_K+" K");
    return fields.length ? `<small>${escape(fields.join(" · "))}</small>` : "";
  }
  function readings(g) {
    const anyID = g.rows.some(r => Boolean(r.specimen_id));
    const nHeld = g.rows.filter(held).length;
    const text = isRef(g) ? "Matching reference points. No interpolation between setpoints." :
      `${count(g.rows.length)} observation${g.rows.length===1?"":"s"} · ${nHeld} held. Select a reading for its source and review.`;
    return `<p>${text}</p><div class="tablewrap" tabindex="0" aria-label="Reported readings">
      <table id="readings"><caption class="sr">Reported values and units for this condition</caption><thead>
      <tr><th scope="col">Test temperature</th>${anyID?'<th scope="col">Specimen</th>':""}
      <th scope="col">Reading</th><th scope="col">Basis</th></tr></thead>
      <tbody>${g.rows.map((r,i) => `<tr data-row="${i}">
      <td data-key="Test temperature">${testTemperature(r)}</td>${anyID?`<td data-key="Specimen">${escape(r.specimen_id || "—")}</td>`:""}
      <td data-key="Reading"><button type="button" aria-label="Read row ${i+1} · ${reading(r)}">${reading(r)}</button>${loadingLabel(r)}</td>
      <td data-key="Basis">${held(r)?'<span class="tag held_only">Held</span> ':""}${escape(r.basis)}</td></tr>`).join("")}</tbody>
      </table></div>`;
  }
  function sourceBlock(g) {
    const source = data.sources[g.source];
    const authors = Array.isArray(source.authors) ? source.authors.join(", ") : source.authors;
    return `<div class="source"><h3>Source</h3>
      <p>${external(source.url,source.title)}</p>
      <p>${escape(authors)}</p>
      ${paragraph("Grade designation",source.identity_note)}
      ${source.identity_url ? external(source.identity_url,"Check the designation") : ""}
      <details><summary>Attribution and revision</summary>
      ${paragraph("Source ID",g.source)}${paragraph("Location",source.location)}
      ${paragraph("Terms",source.terms)}${paragraph("Changes",source.changes)}
      ${source.license_url ? external(source.license_url,"Rights information") : ""}
      ${paragraph("Source digest",source.hash)}${paragraph("Digest scope",source.basis)}
      ${paragraph("Data revision",g.revision)}
      </details></div>`;
  }
  function codeBlock(g,r) {
    let expr;
    if (g.kind === "fit") {
      const t = g.requested;
      const coordinate = t ? `UREG.Quantity(${t.value}, "${t.scale}")` : String(g.domain[0]);
      expr = `osl.evaluate("${g.id}", "${g.property}", ${coordinate}, purpose="reference")`;
    } else if (g.kind === "point") {
      expr = `osl.point("${r.row_id}", purpose="reference")`;
    } else {
      expr = `osl.observations.bundled().get("${r.row_id}")`;
    }
    const label = g.kind === "fit" ? (g.requested ? "Python · requested temperature" : "Python · lower endpoint") : "Python · selected row";
    return `<div class="lookup-code"><div class="line"><span>${label}</span><button type="button" id="copy">Copy code</button></div>
      <pre id="snippet">import opensolids as osl${g.requested ? "\nfrom opensolids.units import UREG" : ""}
result = ${escape(expr)}
print(result.as_dict())</pre></div>`;
  }
  function recordDetails(title,fields) {
    if (!fields || !Object.keys(fields).length) return "";
    const lines = Object.entries(fields).map(([k,v]) => {
      const key = k.replaceAll("_"," ");
      if (v !== null && typeof v === "object") {
        return `<details><summary>${escape(key)}</summary><pre>${escape(JSON.stringify(v,null,2))}</pre></details>`;
      }
      return paragraph(key,v);
    });
    return `<details><summary>${escape(title)}</summary>${lines.join("")}</details>`;
  }
  function endpoint(r) {
    if (r.loading?.hold_per_extreme_s != null) {
      return paragraph("Endpoint",r.event_observed ? "Separation under fully reversed loading." :
        "Lower bound. The table gives a plus sign and does not identify the termination event.");
    }
    if (r.loading?.mode === "uniaxial tension–tension") {
      const l = r.loading;
      const event = r.event_observed ? "Cycles to failure." : "Unbroken specimen. Right-censored at the indicated count.";
      const basis = l.approximate ? "Chart reading. Allow ±"+l.log10_count_reading_allowance+
        " in log₁₀(cycles) and ±"+l.stress_amplitude_reading_allowance_MPa+" MPa in amplitude for extraction." :
        "Stress and cycle count from the caption.";
      return paragraph("Endpoint",event+" "+basis);
    }
    if (r.loading?.mode === "in_phase_thermomechanical_fatigue") {
      return paragraph("Endpoint","Cycles to failure. In-phase triangular temperature and strain. Calculated stress amplitude "+r.loading.calculated_stress_amplitude_psi+" psi. The report states 25 million psi for E, but Table 7 implies 25.3 million. No single test temperature.");
    }
    if (r.loading?.mode === "panel_thermomechanical_fatigue") {
      return paragraph("Endpoint","Panel cracking during cyclic laser heating. The surface target describes a loading condition. No uniform specimen temperature or fatigue law is implied.");
    }
    if (r.life_unit === "reversal") {
      return paragraph("Endpoint",r.event_observed === false ?
        "Right-censored at the recorded reversal count. Two reversals make one full cycle. No separation observed." :
        "Complete separation. The count is in reversals, two per full cycle.");
    }
    if (r.loading?.endpoint === "load_drop_50pct") {
      const h = r.history;
      const status = h.status_basis === "inferred_runout" ? "Inferred runout" : "Reported runout";
      return paragraph("Endpoint", r.event_observed === false ?
        `${status} · right-censored at ${h.runout_threshold_cycles.toLocaleString("en-US")} cycles. The logbook ends at ${h.end_cycles.toLocaleString("en-US")} cycles. No life to failure established.` :
        "50% load drop criterion. Physical separation is recorded separately.");
    }
    if (r.loading?.endpoint !== "maximum_stress_change_10pct") return "";
    const outcome = r.history?.broken === true ? "Recorded as broken at test end." :
      r.history?.broken === false ? "The specimen remained unbroken at test end." : "Break status unknown.";
    return paragraph("Endpoint",`10% change in maximum stress. ${outcome}`);
  }
  function rowBlock(g,r) {
    const warnings = Object.entries(r.holds || {}).map(([rule,reason]) =>
      `<div class="warning"><strong>Held · ${escape(rule)}</strong><p>${escape(reason)}</p></div>`).join("");
    const scaled = r.value_SI != null ? (r.event_observed === false ? "≥ " : "") + (r.loading?.approximate ? "≈ " : "") + String(r.value_SI) + " " + resultUnit(r.unit_SI,r) : "Withheld";
    const loading = recordDetails("Test and loading history",r.loading);
    const history = recordDetails("Measurement details and checks",r.history);
    return `${warnings}<div class="record">
      <h3>${reading(r)} <span class="key">· ${isRef(g)?"Reference point":held(r)?"Review hold":"Observation only"}</span></h3>
      ${paragraph("SI",scaled)}${paragraph("Uncertainty",r.uncertainty_kind || "No assigned uncertainty")}
      ${endpoint(r)}${loadingLabel(r)}${paragraph("Expansion definition",r.expansion_kind)}
      ${paragraph("Statistic",r.statistic)}${paragraph(g.method === "hollomon_fit" ? "Tensile group size" : "Sample count",r.n)}
      ${paragraph("Location",r.locator)}${paragraph("Reported notes",r.notes)}
      ${paragraph("Flags",r.flags?.join(" · "))}${paragraph("Reference",r.reference_K!=null ? r.reference_K+" K" : null)}
      ${paragraph("Row ID",r.row_id)}${loading}${history}
      ${r.transformations?.length ? `<details><summary>Transformations</summary><ol>${r.transformations.map(s=>`<li>${escape(s)}</li>`).join("")}</ol></details>`:""}
      </div>`;
  }
  function choose(index,rowID) {
    chosen = index;
    const g = matches[chosen];
    el("position").textContent = `${index+1} / ${matches.length}`;
    document.querySelectorAll("[data-series]").forEach((b,i) => b.setAttribute("aria-pressed",String(i===index)));
    el("detail").innerHTML = `<div class="line">
      <span class="secondary">${escape(g.family)} · ${escape(g.route)}</span>
      <span class="subtle">${isRef(g) ? "Reference" : "Observations · "+escape(g.pack)}</span>
      </div><h2>${escape(seriesTitle(g))}</h2><div class="id">${escape(g.id)}</div>
      <dl class="attributes">${kv("Grade",g.grade)}${kv("State",g.state || "Unspecified")}
      ${kv("Process variant",g.process_variant)}${kv("Form",g.form)}${kv("Orientation",g.orientation)}${kv("Surface",g.surface)}
      ${kv("Method",g.method?.replaceAll("_"," "))}${kv("Definition",g.definition)}</dl>
      ${g.details ? `<details><summary>Processing and test details</summary><p>${escape(g.details)}</p></details>` : ""}
      ${g.scope ? paragraph("Scope",g.scope) : ""}
      <div id="testGraph" hidden></div>
      ${g.kind === "fit" ? fit(g) : readings(g)}
      <div id="selected" aria-live="polite"></div>
      ${sourceBlock(g)}`;
    if (el("readings")) el("readings").onclick = event => {
      const row = event.target.closest("tr[data-row]");
      if (row) selectRow(Number(row.dataset.row));
    };
    drawTests(g);
    selectRow(rowID&&g.rows?Math.max(0,g.rows.findIndex(r=>r.row_id===rowID)):0);
    if(rowID) centerRow();
  }
  function selectRow(index) {
    selected = index;
    const g = matches[chosen];
    const row = g.rows?.[selected];
    highlightTest(g,index);
    saveRecord();
    document.querySelectorAll("tr[data-row]").forEach((r,i) => r.setAttribute("aria-current",String(i===index)));
    el("selected").innerHTML = (row ? rowBlock(g,row) : "") + codeBlock(g,row);
    el("copy").onclick = () => copyCode(el("snippet"));
  }
  async function copyCode(snippet) {
      try {
        await navigator.clipboard.writeText(snippet.textContent);
        el("feedback").textContent = "Python code copied";
      } catch {
        const selection = window.getSelection();
        const range = document.createRange();
        range.selectNodeContents(snippet);
        selection.removeAllRanges();
        selection.addRange(range);
        el("feedback").textContent = "Code selected. Use your browser’s copy command.";
      }
      clearTimeout(timer);
      timer = setTimeout(() => { el("feedback").textContent = ""; },3500);
  }
  // Gallery module
  start();
})();
