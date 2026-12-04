"use client";
import { FormEvent, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/lib/api";
import type { Translate } from "@/lib/locale";
import { Issue, State, useData } from "./common";

type Curve = { theta:number; [key:string]:number };
type CurveResponse = {artifact:{version:string;provenance:string;scope?:string};items:string[];item:string;
  discrimination:number;thresholds:number[];uncertainty_available:boolean;curves:Curve[]};
type Explorer = {sha256:string;calibration_status:string;adaptations:string[];
  instrument:{name:string;version:string;source:string;license:string;
    items:{id:string;wording:string;domain:string;facet:string;direction:number}[]}};
type Replay = {strategy:string;provenance:string;sessions:{length:number;reason:string;facet_coverage:number;
  trace:{item:string;mean:number;sd:number;prior_sd:number;utility:number}[];
  posterior:Record<string,number[]>}[]};
type Metrics = {rmse:number;mae:number;bias:number;interval_inclusion:number;mean_length:number;
  mean_facet_coverage:number;maximum_item_exposure:number;stopping:Record<string,number>;
  length_distribution:Record<string,number>;seed_bootstrap_rmse_interval:number[]};
type Artifact = {reference:string;seeds:number;summary:Record<string,Metrics>};
type Artifacts = { "adaptive-synthetic"?:Artifact; "adaptive-empirical"?:Artifact;
  calibration?:Record<string,{fit_n:number;scope:string;convergence:{converged:boolean;iterations:number}}>;
  "profile-models"?:{hierarchy:Record<string,{held_out_nll_per_record:number;runtime_seconds:number}>}};
const palette=["#7755d4","#26806c","#b74b64","#a0671b","#4878c7"];
const metrics={
  response:["p1","p2","p3","p4","p5"], information:["item_information","test_information"],
  precision:["conditional_se"], posterior:["prior","posterior"],
};
const display=(value:number)=>Number.isFinite(value)?value.toFixed(3):"—";

export function ResearchLab({t}:{t:Translate}) {
  const [view,setView]=useState("explorer");
  return <div className="research-lab" lang="en">
    <div className="page-head"><p className="kicker">Research workspace</p><h1>PERSONA Research Lab</h1>
      <p>Inspect original forms, compare calibrated research models and replay synthetic adaptive sessions.</p></div>
    <nav className="actions lab-nav" aria-label="Research tools">
      {Object.entries({explorer:"Instrument explorer",irt:"IRT laboratory",adaptive:"Adaptive laboratory",bench:"Benchmark results"})
        .map(([id,label])=><button className={"button "+(view===id?"primary":"secondary")} key={id}
          type="button" aria-pressed={view===id} onClick={()=>setView(id)}>{label}</button>)}
    </nav>
    {view==="explorer" && <Instrument t={t}/>}
    {view==="irt" && <Irt t={t}/>}
    {view==="adaptive" && <Adaptive t={t}/>}
    {view==="bench" && <Benchmarks t={t}/>}
  </div>;
}
function Instrument({t}:{t:Translate}) {
  const [size,setSize]=useState("120");
  const [filter,setFilter]=useState("");
  const bank=useData<Explorer>("/research/instruments/ipip-neo-"+size+"/1.0.0");
  return <section className="panel report-block"><h2>Instrument explorer</h2>
    <div className="lab-fields"><label>Form<select value={size} onChange={e=>setSize(e.target.value)}><option>120</option><option>300</option></select></label>
      <label>Filter by wording or item code<input value={filter} onChange={e=>setFilter(e.target.value)}/></label></div>
    {!bank.data ? <State t={t} error={bank.error} retry={bank.retry}/> : <>
      <p>Version {bank.data.instrument.version} · {bank.data.instrument.license} · {bank.data.calibration_status}</p>
      <p>Russian and Kazakh overlays · {bank.data.adaptations.join(" / ")} · provisional</p>
      <p><a className="plain-link" href={bank.data.instrument.source}>Original scoring key and item source</a></p>
      <details><summary>SHA-256</summary><code className="lab-hash">{bank.data.sha256}</code></details>
      <div className="lab-scroll"><table className="lab-table"><caption>Original English item wording and key directions</caption>
        <thead><tr><th scope="col">Item</th><th scope="col">Facet</th><th scope="col">Wording</th><th scope="col">Direction</th></tr></thead>
        <tbody>{bank.data.instrument.items.filter(i=>(i.id+" "+i.wording).toLowerCase().includes(filter.toLowerCase())).map(i=>
          <tr key={i.id}><th scope="row">{i.id}</th><td>{i.facet}</td><td>{i.wording}</td><td>{i.direction>0?"Positive":"Reverse"}</td></tr>)}</tbody></table></div></>}
  </section>;
}
function Irt({t}:{t:Translate}) {
  const [kind,setKind]=useState("synthetic");
  const [domain,setDomain]=useState("O");
  const [item,setItem]=useState("");
  const [response,setResponse]=useState("3");
  const [metric,setMetric]=useState<keyof typeof metrics>("response");
  const data=useData<CurveResponse>("/research/curves?kind="+kind+"&domain="+domain+"&response="+response+(item?"&item="+encodeURIComponent(item):""));
  return <section className="panel report-block"><h2>Graded response model</h2>
    <div className="lab-fields">
      <label>Parameters<select value={kind} onChange={e=>{setKind(e.target.value);setItem("");}}>
        <option value="synthetic">Synthetic</option><option value="empirical">Empirical research</option></select></label>
      <label>Domain<select value={domain} onChange={e=>{setDomain(e.target.value);setItem("");}}>
        {["O","C","E","A","N"].map(d=><option key={d}>{d}</option>)}</select></label>
      <label>Item<select value={item || data.data?.item || ""} onChange={e=>setItem(e.target.value)}>
        {data.data?.items.map(id=><option key={id}>{id}</option>)}</select></label>
      <label>Rating<select value={response} onChange={e=>setResponse(e.target.value)}>{[1,2,3,4,5].map(n=><option key={n}>{n}</option>)}</select></label>
      <label>Measure<select value={metric} onChange={e=>setMetric(e.target.value as keyof typeof metrics)}>
        <option value="response">Category response probabilities</option><option value="information">Item and test information</option>
        <option value="precision">Conditional standard error</option><option value="posterior">Prior and posterior</option></select></label>
    </div>
    {!data.data ? <State t={t} error={data.error} retry={data.retry}/> : <>
      <p>{data.data.artifact.version} · {data.data.artifact.provenance} {data.data.artifact.scope}</p>
      <p>Discrimination {display(data.data.discrimination)} · thresholds {data.data.thresholds.map(display).join(", ")}. Parameter uncertainty unavailable.</p>
      <div className="lab-chart" aria-hidden="true"><ResponsiveContainer><LineChart data={data.data.curves} accessibilityLayer={false}>
        <CartesianGrid strokeDasharray="3 4"/><XAxis dataKey="theta"/><YAxis/><Tooltip/>
        {metrics[metric].map((key,i)=><Line key={key} dataKey={key} stroke={palette[i]} strokeWidth={2} dot={false} isAnimationActive={false}/>)}
      </LineChart></ResponsiveContainer></div>
      <details><summary>Read chart values in a table</summary><div className="lab-scroll"><table className="lab-table">
        <thead><tr><th scope="col">Theta</th>{metrics[metric].map(key=><th scope="col" key={key}>{key.replaceAll("_"," ")}</th>)}</tr></thead>
        <tbody>{data.data.curves.map(row=><tr key={row.theta}><th scope="row">{display(row.theta)}</th>
          {metrics[metric].map(key=><td key={key}>{display(row[key])}</td>)}</tr>)}</tbody></table></div></details>
    </>}
  </section>;
}
function Adaptive({t}:{t:Translate}) {
  const [simulation,setSimulation]=useState<Replay>();
  const [error,setError]=useState<unknown>();
  const [busy,setBusy]=useState(false);
  const [selected,setSelected]=useState(0);
  const controls=[["seed","Seed",718,0,1000000,1],["minimum_per_domain","Minimum per domain",6,2,12,1],
    ["maximum_items","Maximum items",50,10,100,1],["precision","Target posterior SD",0.55,0.2,0.9,0.01],
    ["exposure","Exposure count cap",4,1,6,1],["cohort","Synthetic response vectors",3,1,6,1],
    ["prior_mean","Prior mean",0,-1,1,0.1],["prior_sd","Prior standard deviation",1,0.5,1.5,0.1]] as const;
  async function run(event:FormEvent<HTMLFormElement>){
    event.preventDefault();
    const form=new FormData(event.currentTarget);
    setBusy(true);setError(undefined);
    try {
      const request = Object.fromEntries(controls.map(([key])=>[key,Number(form.get(key))]));
      setSimulation(await api<Replay>("/research/simulate","POST",{...request,facet_coverage:form.has("facets"),strategy:form.get("strategy")}));
      setSelected(0);
    } catch (problem) {setError(problem);} finally {setBusy(false);}
  }
  const session=simulation?.sessions[selected];
  return <section className="panel report-block"><h2>Synthetic adaptive replay</h2>
    <p>Ratings come from a seeded simulation. No assessment responses are used.</p>
    <form onSubmit={run}><div className="lab-fields">
      {controls.map(([key,label,value,min,max,step])=><label key={key}>{label}
        <input name={key} type="number" defaultValue={value} min={min} max={max} step={step} required/></label>)}
      <label>Selection strategy<select name="strategy"><option value="posterior_information">Expected posterior information</option>
        <option value="fisher">Fisher information</option></select></label>
      <label className="check-row"><input name="facets" type="checkbox" defaultChecked/>Require each facet</label>
    </div><button className="button primary" disabled={busy} type="submit">{busy?"Running replay…":"Run replay"}</button></form>
    <Issue t={t} error={error}/>
    {simulation && session && <div aria-live="polite">
      <label className="check-row">Synthetic session <select value={selected} onChange={e=>setSelected(Number(e.target.value))}>
        {simulation.sessions.map((_,i)=><option key={i} value={i}>{i+1}</option>)}</select></label>
      <p>{session.length} questions · {session.facet_coverage} facets · {session.reason.replaceAll("_"," ")}</p>
      <ul>{Object.entries(session.posterior).map(([d,values])=><li key={d}>{d} · mean {display(values[0])} · SD {display(values[1])} · model interval {display(values[2])} to {display(values[3])}</li>)}</ul>
      <div className="lab-scroll"><table className="lab-table"><caption>Selection trace using {simulation.strategy.replaceAll("_"," ")}</caption>
        <thead><tr><th scope="col">Item</th><th scope="col">Utility</th><th scope="col">Prior SD</th><th scope="col">Updated SD</th></tr></thead>
        <tbody>{session.trace.map(row=><tr key={row.item}><th scope="row">{row.item}</th><td>{display(row.utility)}</td>
        <td>{display(row.prior_sd)}</td><td>{display(row.sd)}</td></tr>)}</tbody></table></div></div>}
  </section>;
}
function Benchmarks({t}:{t:Translate}) {
  const data=useData<Artifacts>("/research/benchmarks");
  if (!data.data) return <State t={t} error={data.error} retry={data.retry}/>;
  return <div className="lab-results">
    {(["adaptive-synthetic","adaptive-empirical"] as const).map(key=>{
      const artifact=data.data?.[key];
      if(!artifact) return null;
      return <section className="panel report-block" key={key}><h2>{key==="adaptive-synthetic"?"Synthetic results":"Held-out archival replay"}</h2>
        <p>{artifact.seeds} seeds · reference {artifact.reference}</p>
        <div className="lab-scroll"><table className="lab-table"><caption>Average seed-level performance</caption>
          <thead><tr>{["Strategy","RMSE","MAE","Bias","Interval inclusion","Mean length","Facet coverage","Max exposure"].map(label=><th scope="col" key={label}>{label}</th>)}</tr></thead>
          <tbody>{Object.entries(artifact.summary).map(([method,row])=><tr key={method}><th scope="row">{method.replaceAll("_"," ")}</th>
            {[row.rmse,row.mae,row.bias,row.interval_inclusion,row.mean_length,row.mean_facet_coverage,row.maximum_item_exposure]
                .map((v,i)=><td key={i}>{display(v)}</td>)}</tr>)}</tbody></table></div>
        <details><summary>Test lengths, stopping and seed-bootstrap intervals</summary><ul>{Object.entries(artifact.summary).map(([method,row])=>
          <li key={method}>{method} · lengths {Object.entries(row.length_distribution).map(([n,count])=>n+"×"+count).join(", ")}
            {" · "}{Object.entries(row.stopping).map(([reason,count])=>reason+" "+count).join(", ")}
            {" · "}{row.seed_bootstrap_rmse_interval.map(display).join("–")}</li>)}</ul></details></section>;
    })}
    {data.data.calibration && <section className="panel report-block"><h2>Research calibration</h2>
      <ul>{Object.entries(data.data.calibration).map(([domain,row])=><li key={domain}>{domain} · {row.scope} · {row.fit_n} fit records · {row.convergence.iterations} iterations</li>)}</ul></section>}
    {data.data["profile-models"] && <section className="panel report-block"><h2>Hierarchical model comparison</h2>
      <ul>{Object.entries(data.data["profile-models"].hierarchy).map(([method,row])=><li key={method}>{method} · Held-out NLL {display(row.held_out_nll_per_record)} · {display(row.runtime_seconds)} s</li>)}</ul></section>}
  </div>;
}
