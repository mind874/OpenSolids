  // Pure numerical and interval operations. The offline verification script
  // checks every supported condition against its Python snapshot.
  // All stored source temperatures are finite positive float64 values.
  function neighbor(t,up){
    const a=new Float64Array([t]),bits=new BigUint64Array(a.buffer);
    bits[0]+=up?1n:-1n;
    return a[0];
  }
  function conditionEngine(G) {
    const conditions=G.snapshots.map((json,index)=>{
      const p=JSON.parse(json),id=p.condition_id;
      const names=located=>[...new Set(p.series.filter(d=>Boolean(d.temperatures.length)===located).flatMap(d=>d.selection_keys))];
      return {...p,id,index,slug:G.slugs[id],properties:names(true),info:{...p.identity,properties:names(true),nominal_properties:names(false)}};
    });
    const byId=new Map(conditions.map(p=>[p.id,p]));
    const coordinates=new Map(G.coordinates.map(row=>[row[0],row]));
    const scaleIndex={K:0,degC:1,degF:2};
    function display(t,scale,d=null){
      const index=scaleIndex[scale];
      const original=d&&G.originals[d.dataset_hash];
      if(original){
        const pos=d.temperatures.indexOf(t);
        if(pos!==-1)return original[pos][index];
      }
      return coordinates.get(t)?.[index]??(scale==="degC"?t-273.15:scale==="degF"?t*1.8-459.67:t);
    }
    // Never round a neighboring Celsius/Fahrenheit input onto an isolated point.
    function kelvin(x,scale,d){
      if(scale==="K")return x;
      const k=scale==="degC"?x+273.15:(x+459.67)/1.8;
      if(!d)return k;
      for(const t of [...d.temperatures,...d.breakpoints_K]){
        const printed=display(t,scale,d);
        if(x===printed)return t;
        if((x<printed&&k>=t)||(x>printed&&k<=t))return neighbor(t,x>printed);
      }
      return k;
    }
    function polynomial(c,x){
      let y=0;
      for(let i=c.length-1;i>=0;i--)y=y*x+c[i];
      return y;
    }
    function equation(model,t){
      const c=model.coefficients;
      if(model.type==="piecewise"){
        for(const b of model.branches){
          const rule=b.condition;
          if((rule.kind==="lt"&&t<rule.upper)||(rule.kind==="ge"&&t>=rule.lower)||rule.kind==="default")
            return equation(b.model,t);
        }
      }
      if(model.type==="polynomial")return polynomial(c,t);
      if(model.type==="log_polynomial")return 10**polynomial(c,Math.log10(t));
      if(model.type==="sqrt_rational_log10"){
        const x=Math.sqrt(t);
        return 10**(polynomial(c.filter((_,i)=>!(i%2)),x)/polynomial([1,...c.filter((_,i)=>i%2)],x));
      }
      throw Error("Unknown source equation");
    }
    function handbook(d,t){
      const x=t/1000, c=d.coefficients;
      if(d.source.material==="GRCop-84"){
        if(d.key==="k")return polynomial(c,Math.log(t));
        if(d.key==="electrical_resistivity")return polynomial(t<=150?c.slice(0,6):c.slice(6),x);
        if(d.key==="rho")return c[0]/(1+(c[1]+c[2]*t**c[3])/100)**3;
      }else{
        if(d.key==="cp")return polynomial(c.slice(0,4),x)/(c[4]+x*(c[5]+x));
        if(d.key==="k"&&c.length===4)return polynomial(c.slice(0,3),x)+c[3]/x**2;
        if(d.key==="rho")return c[0]/(1+polynomial(t<=294?c.slice(1,5):c.slice(5),x)/100)**3;
      }
      return polynomial(c,x);
    }
    function value(d,t){
      const a=d.temperatures,y=d.values,factor=G.factors[d.key][d.unit];
      if(!a.length||!Number.isFinite(t)||t<a[0]||t>a.at(-1))return null;
      let v,index=-1,method=d.method;
      if(method==="equation")v=equation(d.equation_spec.model,t);
      else if(method==="handbook")v=handbook(d,t);
      else if(method==="polynomial")v=polynomial(d.coefficients,t);
      else if(method==="ln_polynomial")v=polynomial(d.coefficients,Math.log(t));
      else if(method==="rebased_power"){
        const [a,b,n]=d.coefficients,r=d.reference_K**n;
        v=b*(t**n-r)/(100+a+b*r);
      }
      else{
        const i=a.findIndex(u=>u>=t);
        if(a[i]===t){
          v=y[i];index=i;method="point";
        }else if(method==="point")return null;
        else if(method==="linear"||method==="secant"){
          const r=d.reference_K;
          const ordinate=j=>method==="secant"?y[j]/(a[j]-r):y[j];
          const u=ordinate(i-1);
          v=u+(ordinate(i)-u)/(a[i]-a[i-1])*(t-a[i-1]);
          if(method==="secant")v*=t-r;
        }else throw Error("Unknown interpolation");
      }
      if(!Number.isFinite(v*factor))throw Error("Nonfinite property");
      const model=d.lower_95_model;
      const lower95=model?(v-model.multiplier*Math.hypot(model.constant,polynomial(model.polynomial_K,t)))*factor:null;
      return {d,t,method,index,si:v*factor,lower95};
    }
    function read(p,key,x,scale="K"){
      for(const d of p.series)if(d.selection_keys.includes(key)&&d.temperatures.length){
        const result=value(d,kelvin(x,scale,d));
        if(result!==null)return result;
      }
      return null;
    }
    function domain(d) {
      const t=d.temperatures;
      if(t.length===0)return [];
      return d.method==="point"?t.map(x=>[x,x]):[[t[0],t.at(-1)]];
    }
    const split=rows=>({intervals_K:rows.filter(([a,b])=>b>a),points_K:rows.filter(([a,b])=>a===b).map(r=>r[0])});
    function intersection(first,second){
      const matches=[];
      for(const [l,h] of first)for(const [a,b] of second){
        const x=Math.max(l,a),y=Math.min(h,b);
        if(x<=y)matches.push([x,y]);
      }
      return matches;
    }
    function evaluate(rows,span,cuts,continuous) {
      const clipped=intersection(rows,[span]),[lo,hi]=span,missing=[];
      let min=lo,include=true;
      for(const [a,b] of clipped){
        if(a>min)missing.push({min_K:min,max_K:a,include_min:include,include_max:false});
        min=b;include=false;
      }
      if(min<hi||include)missing.push({min_K:min,max_K:hi,include_min:include,include_max:true});
      const complete=!missing.length&&!cuts.length;
      const ends=clipped.length>0&&clipped[0][0]===lo&&clipped.at(-1)[1]===hi;
      return {...split(clipped),missing_K:missing,internal_gaps_K:missing.filter(x=>!x.include_min&&!x.include_max),
        discontinuities_K:cuts,continuous:complete,endpoints_supported:ends,supported:continuous?complete:ends,
        status:complete?"full":clipped.length?"partial":"unavailable"};
    }
    const unique=xs=>[...new Set(xs)];
    const sorted=xs=>unique(xs).sort((a,b)=>a-b);
    function breaks(d,[lo,hi]){
      return d.breakpoints_K.filter(t=>d.method==="handbook"?lo<=t&&t<hi:lo<t&&t<=hi);
    }
    function supports(p,key,[lo,hi]){
      return p.series.some(d=>(!key||d.selection_keys.includes(key))&&!breaks(d,[lo,hi]).length&&
        domain(d).some(([a,b])=>a<=lo&&hi<=b));
    }
    function shared(p,keys){
      let rows;
      for(const key of keys){
        const next=p.series.filter(d=>d.selection_keys.includes(key)).flatMap(domain).sort((a,b)=>a[0]-b[0]);
        rows=rows?intersection(rows,next):next;
        if(!rows.length)break;
      }
      return rows||[];
    }
    function describe(d){
      return {dataset_hash:d.dataset_hash,numerical_hash:d.numerical_hash,source:d.source.identifier,
        condition_id:d.owner,relative_uncertainty:d.relative_uncertainty,relative_uncertainty_kind:d.relative_uncertainty_kind,component_id:null,component_hash:null,method:d.method,origin:d.origin,basis:unique(d.input_basis),
        reference_K:d.reference_K,locator:d.source.locator,url:d.source.url,limitations:d.source.notes,
        test_method:d.source.test_method,rights:d.rights,rights_url:d.rights_url,doi:d.doi,citation:d.citation,
        source_sha256:d.source_sha256,source_hash_basis:d.source_hash_basis,breakpoints_K:d.breakpoints_K,
        ...(d.lower_95_model?{lower_95_model:d.lower_95_model}:{}),
        ...split(domain(d)),yield_definition:d.origin==="ellis_fit"&&d.key==="sigma_y"?["0.2% offset"]:unique(d.evidence.flat().map(e=>e.yield_definition).filter(Boolean)).sort()};
    }
    const statistics=d=>d.evidence.flatMap((g,i)=>g.filter(e=>e.uncertainty_SI!=null||e.reading_allowance||e.statistic||e.n)
      .map(e=>({temperature_K:d.temperatures[i]??null,row_id:e.row_id,statistic:e.statistic,n:e.n,
        uncertainty_SI:e.uncertainty_SI,uncertainty_kind:e.uncertainty_kind,reading_allowance:e.reading_allowance,sampling_restriction:e.sampling_restriction,specimen_id:e.specimen_id})));
    function coverage(p,span,keys,continuous=true) {
      if(!p||!span.every(x=>Number.isFinite(x)&&x>=0)||span.length!==2||span[0]>span[1]||
          !keys.length||unique(keys).length!==keys.length||keys.some(k=>!G.keys.includes(k)))throw Error("Invalid coverage query");
      const domains={},props={};
      for(const k of unique([...keys,...Object.values(G.analyses).flat()])){
        const ds=p.series.filter(d=>d.selection_keys.includes(k)),rows=ds.flatMap(domain).sort((a,b)=>a[0]-b[0]);
        domains[k]=rows;
        const result=evaluate(rows,span,sorted(ds.flatMap(d=>breaks(d,span))),continuous);
        const reasons=[];
        if(!ds.length)reasons.push(k==="sigma_y_02"&&p.series.some(d=>d.key==="sigma_y")?"offset_not_confirmed":
          !Object.hasOwn(G.si,k)?"constitutive_model_required":
          p.info.evidence_properties.includes(k)?(p.published_models?.some(model=>model.kind==="tensile_rate_fit")?"strain_rate_required":"evidence_only"):"missing_property");
        else if(!rows.length)reasons.push("nominal_only");
        else if(result.status==="unavailable")reasons.push("outside_support");
        else{
          if(result.missing_K.length)reasons.push(rows.every(([a,b])=>a===b)?"point_only":"incomplete_range");
          if(result.internal_gaps_K.length)reasons.push("internal_gap");
          if(result.discontinuities_K.length)reasons.push("branch_discontinuity");
        }
        const stats=ds.flatMap(statistics);
        props[k]={...result,units:G.si[k]??null,reasons,full_domain:split(rows),
          basis:unique(ds.flatMap(d=>d.input_basis)),simulation_input:ds.some(d=>d.origin.endsWith("model")||d.key==="sigma_y_model"||d.method==="handbook"||d.input_basis.includes("published_handbook_point")),
          interpolation:unique(ds.map(d=>d.method).filter(v=>["linear","secant"].includes(v))).sort(),
          sources:unique(ds.map(d=>d.source.identifier)),datasets:ds.map(describe),source_transitions:[],
          uncertainty:stats,has_reported_uncertainty:stats.some(s=>s.uncertainty_SI!=null)||ds.some(d=>d.relative_uncertainty!=null||d.lower_95_model),compatible:!!rows.length};
      }
      function common(required){
        const joint=required.reduce((set,k)=>intersection(set,domains[k]),[span]);
        return {...evaluate(joint,span,sorted(required.flatMap(k=>props[k].discontinuities_K)),continuous),
          required,model_inputs:required.filter(k=>props[k].simulation_input),missing_properties:required.filter(k=>!props[k].supported)};
      }
      const joint=common(keys);
      return {schema:"opensolids.coverage/1",code_version:p.version,condition_id:p.id,identity:p.identity,
        revision:p.revision,temperature_range_K:span,require_continuous:continuous,allow_proxies:false,
        scope:continuous?"closed_interval":"requested_endpoints_only",supported:joint.supported,continuous:joint.continuous,
        status:joint.status,condition_compatible:true,compatibility:p.info.compatibility,
        phase_events:p.info.transitions.filter(t=>span[1]>=t.minimum_K)
          .map(t=>({...t,range_relation:span[0]>t.maximum_K?"above":"intersects"})),
        experimental_composite:false,property_compatible:keys.every(k=>props[k].compatible),
        ...(p.published_models?{published_models:p.published_models}:{}),
        source_transitions:[],interpolation:p.interpolation,properties:Object.fromEntries(keys.map(k=>[k,props[k]])),
        common:joint,analyses:Object.fromEntries(Object.entries(G.analyses).map(([a,req])=>[a,common(req)])),
        design_allowable:false,limitations:G.limitations};
    }
    return {conditions,byId,display,kelvin,read,value,domain,supports,shared,coverage};
  }
