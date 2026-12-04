"use client";
import Link from "next/link";
import Image from "next/image";
import { useEffect, useState } from "react";
import {
  Activity, BookOpen, ChartNoAxesCombined, ClipboardList, FlaskConical, History, LayoutDashboard,
  Moon, Feather, Shield, Sun, UserRound, Fingerprint, Menu,
} from "lucide-react";
import { Locale, Key, Translate, translate } from "@/lib/locale";
import type { Bank } from "@/lib/api";
import { State, useData } from "./common";
import { AssessmentFlow, Introduction } from "./assessment";
import { Reports } from "./report";
import { Account, HistoryPage, Privacy } from "./settings";
import { TraitRadar } from "./charts";
import dynamic from "next/dynamic";
const ResearchLab=dynamic(()=>import("./research-lab").then(module=>module.ResearchLab));

const nav = [
  { label: "workspace", links: [["overview","/workspace",LayoutDashboard],["assessments","/assessments",ClipboardList],
    ["history","/history",History]] },
  { label: "research", links: [["lab","/lab",FlaskConical],["methodology","/methodology",FlaskConical],["limitations","/limitations",BookOpen]] },
  { label: "settings", links: [["profile","/profile",UserRound],["privacy","/privacy",Shield]] },
] as const;
const previews=[{O:81,C:67,E:57,A:73,N:36},{O:54,C:82,E:64,A:42,N:64},{O:67,C:53,E:79,A:80,N:44}];

function Brand() {
  return <Link href="/" className="brand" aria-label="PERSONA"><span className="brand-mark"><svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round"><path d="M4 17 12 3l8 14-8 4z"/><path d="M12 3v18M4 17l8-3 8 3"/></svg></span><span>PERSONA</span></Link>;
}
function Instruments({t, landing}: {t:Translate; landing?:boolean}) {
  const data = useData<Bank[]>("/instruments");
  return <section aria-labelledby="instrument-heading">
    {landing ? <div className="section-head"><h2 id="instrument-heading">{t("instruments")}</h2>
      <Link href="/assessments" className="plain-link">{t("assessments")}</Link></div> :
      <div className="page-head"><h1 id="instrument-heading">{t("instruments")}</h1><p>{t("chooseLead")}</p></div>}
    {data.data ? <div className="instrument-grid">{[...data.data].sort((a,b)=>a.total-b.total).map(bank =>
      <article className="panel instrument" key={bank.instrument}>
        <div className="instrument-top"><span className="feature-mark"><ClipboardList size={20}/></span>
          <span className="pill">{t(bank.total === 120 ? "short" : "long")}</span></div>
        <h3>{bank.name}</h3><p>{t(bank.total === 120 ? "shortDescription" : "longDescription")}</p>
        <div className="instrument-bottom"><span>{bank.total} {t("questions")}</span>
          <Link className="button secondary" href={"/intro/" + bank.instrument}>{t("openAssessment")}</Link></div>
      </article>)}</div> : <State t={t} error={data.error} retry={data.retry}/>}
  </section>;
}
function Home({t, locale, lightweight}: {t:Translate; locale:Locale; lightweight:boolean}) {
  const [sample,setSample]=useState(0);
  return <div className="home">
    <section className="hero panel">
      <div className="hero-copy"><p className="kicker"><span></span>{t("scientific")}</p>
        <h1>{t("heading")}</h1><p className="hero-lead">{t("lead")}</p>
        <div className="actions"><Link className="button primary" href="/assessments">{t("start")}</Link>
          <Link className="button secondary" href="/methodology">{t("methodology")}</Link></div>
      </div>
      <div className="hero-visual">
        {!lightweight && <Image className="hero-characters" src="/assets/illustrations/hero.webp" width={850} height={460} alt="" priority unoptimized/>}
      </div>
    </section>
    <section className="preview-section panel">
      <div><h2>{t("preview")}</h2><p>{t("detailCopy")}</p><div className="actions">{previews.map((_,i)=><button type="button" key={i} onClick={()=>setSample(i)} aria-pressed={sample===i} className={"button "+(sample===i?"primary":"secondary")}>{t("example")} {i+1}</button>)}</div></div>
      <div className="chart-preview panel"><div className="chart-heading"><div><span className="chart-title">{t("preview")}</span>
          <span className="chart-subtitle">{t("bigFive")}</span></div><span className="pill">{t("example")}</span></div>
          <TraitRadar locale={locale} scores={previews[sample]} decorative/>
          <div className="chart-footer"><i></i>{t("range")}</div></div>
    </section>
    <div className="feature-grid">
      {([[ChartNoAxesCombined,"detailCard","detailCopy"],[Activity,"scienceCard","scienceCopy"],
        [Fingerprint,"privateCard","privateCopy"]] as const).map(([Icon,title,body]) =>
        <div className="feature" key={title}><span className="feature-mark"><Icon size={19}/></span>
          <div><h2>{t(title)}</h2><p>{t(body)}</p></div></div>)}
    </div>
    <Instruments t={t} landing/>
  </div>;
}
function Research({view,t}: {view: string; t:Translate}) {
  const methodology = view === "methodology";
  return <><div className="page-head"><h1>{t(methodology ? "methodology" : "limitations")}</h1>
    <p>{t(methodology ? "scienceCopy" : "scoreNote")}</p></div>
    <article className="panel prose"><h2>{t(methodology ? "scienceCard" : "limitations")}</h2>
      <p>{t(methodology ? "methodCopy" : "limitsCopy")}</p>
      <h2>{t("englishItems")}</h2><p>{t("translationCopy")}</p>
      {methodology && <ul>
        <li><a href="https://www.ipip.ori.org/newScoringInstructions.htm">{t("source")} · IPIP</a></li>
        <li><a href="https://doi.org/10.1016/j.jrp.2014.05.003">Johnson (2014) · IPIP-NEO-120</a></li>
        <li><a href="https://www.ipip.ori.org/newNEOFacetsKey.htm">Goldberg (1999) · IPIP-NEO-300</a></li>
      </ul>}
      <Link className="plain-link" href={methodology ? "/limitations" : "/methodology"}>{t(methodology ? "limitations" : "methodology")}</Link>
    </article></>;
}

export function Workspace({view,id,initialLocale,initialDark,initialLightweight}: {
  view:string; id?:string; initialLocale:Locale; initialDark:boolean; initialLightweight:boolean;
}) {
  const [locale,setLocale] = useState(initialLocale);
  const [dark,setDark] = useState(initialDark);
  const [lightweight,setLightweight]=useState(initialLightweight);
  const [online,setOnline] = useState(true);
  const [menu,setMenu] = useState(false);
  const t: Translate = key => translate(locale,key);
  useEffect(() => {
    function update(){ setOnline(navigator.onLine); }
    update();
    window.addEventListener("offline",update); window.addEventListener("online",update);
    return ()=>{window.removeEventListener("offline",update);window.removeEventListener("online",update);};
  }, []);
  function changeLocale(next: Locale) {
    setLocale(next); document.documentElement.lang = next;
    document.cookie = "persona_locale="+next+"; Max-Age=31536000; Path=/; SameSite=Lax";
  }
  function changeTheme() {
    const theme = dark ? "light" : "dark";
    setDark(!dark); document.documentElement.dataset.theme = theme;
    document.cookie = "persona_theme="+theme+"; Max-Age=31536000; Path=/; SameSite=Lax";
  }
  const active = view === "home" ? "/" : ["intro","question","assessments"].includes(view) ? "/assessments" :
    ["report","results","history"].includes(view) ? "/history" : "/" + view;
  const labels: Record<string,Key> = {"/":"overview","/workspace":"overview","/assessments":"assessments","/history":"history",
    "/methodology":"methodology","/limitations":"limitations","/profile":"profile","/privacy":"privacy","/lab":"lab"};
  return <div className={"shell "+(view==="home" ? "public-shell " : "")+(lightweight?"lightweight":"")}>
    <a className="skip" href="#content">{t("skip")}</a>
    <aside className={"sidebar " + (menu ? "menu-open" : "")}>
      <Brand/>
      <nav aria-label={t("workspace")}>{nav.map(group => <div className="nav-group" key={group.label}>
        <span className="nav-heading">{t(group.label)}</span>
        {group.links.map(([label,href,Icon]) => <Link key={href} href={href} onClick={()=>setMenu(false)}
          className={active === href ? "selected" : ""} aria-current={active === href ? "page" : undefined}>
          <Icon size={18}/><span>{t(label)}</span></Link>)}
      </div>)}</nav>
      <Link className="sidebar-end" href="/privacy"><Shield size={17}/><span>{t("privacy")}</span></Link>
    </aside>
    <div className="right">
      <header className="topbar"><button type="button" aria-label={t("workspace")} aria-expanded={menu}
        className="icon-button menu-toggle" onClick={()=>setMenu(!menu)}><Menu size={21}/></button>
        {view==="home" && <div className="public-brand"><Brand/></div>}<span className="crumb">{t(view==="report" ? "reportTitle" : view==="results" ? "summary" : labels[active] ?? "overview")}</span>{view==="home" && <nav aria-label="Explore PERSONA" className="public-nav"><Link href="/assessments">{t("assessments")}</Link><Link href="/methodology">{t("methodology")}</Link><Link href="/workspace">{t("workspace")}</Link></nav>}
        <div className="top-actions"><button className="icon-button lite-toggle" type="button" aria-label={t("lightweight")} aria-pressed={lightweight} onClick={()=>{setLightweight(!lightweight);document.cookie="persona_lite="+(lightweight?"0":"1")+"; Max-Age=31536000; Path=/; SameSite=Lax";}}><Feather size={17}/></button>
          <label className="sr-only" htmlFor="lang-select">{t("language")}</label>
          <select id="lang-select" value={locale} onChange={event=>changeLocale(event.target.value as Locale)}>
            <option value="en">English</option><option value="ru">Русский</option><option value="kk">Қазақша</option>
          </select>
          <button className="icon-button" aria-label={t("theme")} aria-pressed={dark} onClick={changeTheme}>
            {dark ? <Sun size={19}/> : <Moon size={19}/>}</button>
          <Link href="/profile" className="avatar" aria-label={t("profile")}><UserRound size={19}/></Link>
        </div>
      </header>
      <main id="content" className="content" tabIndex={-1}>
        {!online && <div className="issue" role="status">{t("connection")}</div>}
        {view === "home" && <Home t={t} locale={locale} lightweight={lightweight}/>}
        {view === "workspace" && <><div className="page-head"><h1>{t("workspace")}</h1></div><Instruments t={t}/></>}
        {view === "lab" && <ResearchLab t={t}/>}
        {view === "assessments" && <Instruments t={t}/>}
        {view === "intro" && id && <Introduction key={id} name={id} t={t}/>}
        {view === "question" && id && <AssessmentFlow key={id} id={id} t={t} locale={locale} online={online}/>}
        {(view === "results" || view === "report") && id && <Reports key={id} id={id} t={t} locale={locale} detailed={view==="report"} lightweight={lightweight}/>}
        {view === "history" && <HistoryPage t={t} locale={locale}/>}
        {view === "profile" && <Account t={t}/>}
        {view === "privacy" && <Privacy t={t}/>}
        {(view === "methodology" || view === "limitations") && <Research view={view} t={t}/>}
      </main>
    </div>
  </div>;
}
