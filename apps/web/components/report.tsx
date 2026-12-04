"use client";
import Link from "next/link";
import Image from "next/image";
import { CharacterPanel } from "./character-panel";
import { useRef, useState } from "react";
import { Download, FileJson, Printer, Info, Sparkles } from "lucide-react";
import { Notes, Profile, Questions, Report, Summary, api, domainOrder, url } from "@/lib/api";
import { Key, Locale, Translate, messages, nameOf, textOf } from "@/lib/locale";
import { Issue, State, useData } from "./common";
import { TraitRadar } from "./charts";

const facets: Record<string, [string,string]> = {
  O1:["Воображение","Қиял"],O2:["Интерес к искусству","Өнерге қызығушылық"],O3:["Эмоциональность","Эмоцияны сезіну"],
  O4:["Тяга к новому","Жаңалыққа құштарлық"],O5:["Интеллектуальные интересы","Зияткерлік қызығушылық"],O6:["Открытость ценностям","Құндылықтарға ашықтық"],
  C1:["Самоэффективность","Өз күшіне сенім"],C2:["Организованность","Ұйымшылдық"],C3:["Чувство долга","Борыш сезімі"],
  C4:["Стремление к достижениям","Жетістікке ұмтылу"],C5:["Самодисциплина","Өзіндік тәртіп"],C6:["Осмотрительность","Байыптылық"],
  E1:["Дружелюбие","Достық пейіл"],E2:["Общительность","Көпшілдік"],E3:["Напористость","Батылдық"],
  E4:["Активность","Белсенділік"],E5:["Поиск впечатлений","Әсер іздеу"],E6:["Жизнерадостность","Көңілділік"],
  A1:["Доверие","Сенім"],A2:["Прямота","Турашылдық"],A3:["Альтруизм","Риясыз көмек"],
  A4:["Сотрудничество","Ынтымақтастық"],A5:["Скромность","Қарапайымдылық"],A6:["Сочувствие","Жанашырлық"],
  N1:["Тревожность","Мазасыздық"],N2:["Гнев","Ашулану"],N3:["Подавленность","Көңілсіздік"],
  N4:["Смущение","Қысылу"],N5:["Невоздержанность","Өзін тежей алмау"],N6:["Уязвимость","Осалдық"],
};
const intents = {
  profile: ["Trait explanation","Обзор черт","Қасиеттерді шолу"],
  facet: ["Facet evidence","Грани и ответы","Қырлар мен жауаптар"],
  contrast: ["Contrasting tendencies","Различия склонностей","Бейімділік айырмасы"],
  reflection: ["Reflection questions","Вопросы для размышления","Рефлексия сұрақтары"],
  communication: ["Communication preferences","Особенности общения","Қарым-қатынас қалауы"],
  history: ["Historical comparison","Сравнение во времени","Уақыт бойынша салыстыру"],
} as const;
type Interpretation={version:string;relative_profile:{code:string;position:number}[];domains:Record<string,{label:string;definition:string}>;facets:Record<string,{label:string;definition:string}>;patterns:{id:string;reflection:string;question:string;evidence:{code:string;position:number}[]}[]};
const format = (value:number, locale:Locale) => new Intl.NumberFormat(locale,{maximumFractionDigits:1}).format(value);

function Bar({value,label,locale,prior}: {value:number;label:string;locale:Locale;prior?:number}) {
  return <div className="scale-row"><div className="scale-label"><span>{label}</span><b>{format(value,locale)}</b></div>
    <div className="scale-track"><span style={{width:value+"%"}}/>{prior!==undefined &&
      <i title={format(prior,locale)} style={{left:prior+"%"}}/>}</div></div>;
}

export function Reports({id,t,locale,detailed,lightweight}: {id:string;t:Translate;locale:Locale;detailed:boolean;lightweight:boolean}) {
  const result = useData<Report>(url(id)+"/result");
  const interpretation=useData<Interpretation>(url(id)+"/interpretation?locale="+locale);
  const [avatar,setAvatar]=useState("neutral");
  const [includeAi,setIncludeAi]=useState(false);
  const bank = useData<Questions>(result.data ? "/instruments/"+result.data.instrument+"/"+result.data.instrument_version : null);
  const history = useData<Summary[]>("/assessments");
  const profile = useData<Profile>("/profile");
  const [comparison,setComparison] = useState("");
  const [showDescription,setShowDescription] = useState(false);
  const previous = useData<Report>(comparison ? url(comparison)+"/result" : null);
  if (!result.data) return <State t={t} error={result.error} retry={result.retry}/>;
  const score = result.data;
  const domainScores = Object.fromEntries(domainOrder.map(code=>[code,score.domains[code].normalized_scale_score]));
  const distinct = [...new Set(Object.values(domainScores))].sort((a,b)=>b-a);
  const top = domainOrder.filter(code => domainScores[code]===distinct[0]);
  const comparisons = history.data?.filter(row=>row.id!==id && row.finalized_at && row.instrument===score.instrument
    && row.version===score.instrument_version && (row.language??"en")===(score.questionnaire_language??"en") &&
    (row.adaptation_sha256??null)===(score.adaptation_sha256??null) && row.finalized_at <= score.finalized_at) ?? [];
  const facetName = (code:string) => interpretation.data?.facets[code]?.label ?? (locale === "en" ? bank.data?.facets[code] ?? code : facets[code]?.[locale==="ru"?0:1] ?? code);
  const evidenceName = (code:string)=>domainOrder.includes(code as typeof domainOrder[number]) ?
    nameOf(locale,code as typeof domainOrder[number]) : facetName(code);
  return <div className="report">
    <div className="page-head"><p className="kicker">{t(detailed?"details":"summary")}</p><h1>{t("reportTitle")}</h1>
      <p>{score.instrument.toUpperCase()} · {new Date(score.finalized_at).toLocaleDateString(locale)} · {t("questionLanguage")} {(score.questionnaire_language??"en").toUpperCase()}</p>{score.questionnaire_language && score.questionnaire_language!=="en" && <p>{t("draftTranslation")}</p>}
      <div className="actions report-actions">
        <Link className="button primary" href={(detailed?"/results/":"/report/")+id}>{t(detailed?"summary":"details")}</Link>
        <a className="button secondary" href={"/api/v1"+url(id)+"/pdf?locale="+locale+"&avatar="+avatar+(includeAi?"&include_ai=true":"")}><Download size={17}/>{t("pdf")}</a>
        <a className="button secondary" href={"/api/v1"+url(id)+"/export"}><FileJson size={17}/>{t("json")}</a>
        <button className="button secondary" onClick={()=>window.print()}><Printer size={17}/>{t("print")}</button>
      </div>
    </div>
    <div className="report-grid">
      <section className="panel report-block"><h2>{t("executiveProfile")}</h2>
        <p>{t("methodCopy")}</p>
        {interpretation.data?.relative_profile.map(entry=><p key={entry.code}>
          <b>{evidenceName(entry.code)} · {format(entry.position,locale)}</b> · {interpretation.data?.domains[entry.code].definition}
        </p>)}
        <p className="muted">{t("summaryUnclassified")}</p>
        {profile.data?.ai_enabled && <label className="check-row"><input type="checkbox" checked={includeAi}
          onChange={e=>setIncludeAi(e.target.checked)}/>{t("includePdfAi")}</label>}
      </section>
      <CharacterPanel lightweight={lightweight} avatar={avatar} choose={setAvatar} locale={locale}
        scores={domainOrder.map(code=>[nameOf(locale,code),domainScores[code]])}/>
    </div>
    <div className="report-grid">
      <section className="panel report-block"><h2>{t("domainProfile")}</h2><TraitRadar locale={locale} scores={domainScores}/>
        <p className="muted">{t("range")}</p></section>
      <section className="panel report-block"><h2>{t("range")}</h2><div className="scales">
        {domainOrder.map(code=><Bar key={code} label={nameOf(locale,code)} value={domainScores[code]} locale={locale}
          prior={previous.data?.domains[code].normalized_scale_score}/>)}
      </div><p className="muted">{t("scoreNote")}</p></section>
    </div>
    <div className="report-grid">
      <section className="panel report-block"><h2>{t("tendencies")}</h2><p className="muted">{t("strongest")}</p>
        <ul className="trait-notes">{top.map(code=><li key={code}><b>{nameOf(locale,code)} · {format(domainScores[code],locale)}</b>
          <p>{textOf(locale,code)}</p></li>)}</ul>
        <h3>{t("contrasting")}</h3>
        {interpretation.data?.patterns.length ? <ul className="trait-notes">{interpretation.data.patterns.map(pattern=>
          <li key={pattern.id}><b>{pattern.evidence.map(e=>evidenceName(e.code)+" · "+format(e.position,locale)).join(" / ")}</b>
            <p>{pattern.reflection}</p><p className="muted">{pattern.question}</p></li>)}</ul> : <p>{t("noPattern")}</p>}
        {!!interpretation.error && <Issue t={t} error={interpretation.error}/>}
        <label className="check-row"><input type="checkbox" checked={showDescription} onChange={e=>setShowDescription(e.target.checked)}/>{t("archetype")}</label>
        {showDescription && <p>{t("archetypeCopy")} {top.map(code=>nameOf(locale,code)).join(" · ")}</p>}
      </section>
      <section className="panel report-block"><h2>{t("compare")}</h2>
        {!!history.error && <Issue t={t} error={history.error}/>}
        {!comparisons.length ? <p>{t("noCompare")}</p> :
          <select aria-label={t("compare")} value={comparison} onChange={event=>setComparison(event.target.value)}>
            <option value="">{t("compare")}</option>
            {comparisons.map(row=><option value={row.id} key={row.id}>{new Date(row.finalized_at!).toLocaleString(locale)}</option>)}
          </select>}
        {!!previous.error && <Issue t={t} error={previous.error}/>}
        {previous.data && <dl className="deltas">{domainOrder.map(code=>{
          const change=domainScores[code]-previous.data!.domains[code].normalized_scale_score;
          return <div key={code}><dt>{nameOf(locale,code)}</dt><dd>{change>0?"+":""}{format(change,locale)}</dd></div>;
        })}</dl>}
        <h3>{t("quality")}</h3>
        {score.quality.flags.length ? <ul>{score.quality.flags.map(flag=><li key={flag}>{flag in messages ? t(flag as Key) : flag}</li>)}</ul> :
         <p>{t("noFlags")}</p>}<p className="muted">{t("qualityNote")}</p>
      </section>
    </div>
    {detailed && score.domain_response_counts && <section className="panel report-block distribution">
      <h2>{t("distribution")}</h2>
      <table><thead><tr><th scope="col">{t("domainProfile")}</th>{[1,2,3,4,5].map(value=><th scope="col" key={value}>{value}</th>)}</tr></thead>
        <tbody>{domainOrder.map(code=><tr key={code}><th scope="row">{nameOf(locale,code)}</th>
          {score.domain_response_counts?.[code].map((count,i)=><td key={i}>{count}</td>)}</tr>)}</tbody>
      </table>
    </section>}
    {detailed && <section className="facets-section"><div className="section-head"><h2>{t("facetProfile")}</h2></div>
      {!!bank.error && <Issue t={t} error={bank.error}/>}
      <div className="facet-grid">{domainOrder.map(domain=><article className="panel report-block" key={domain}>
        <details open><summary>{nameOf(locale,domain)}</summary><p className="muted">{textOf(locale,domain)}</p>
        {Object.entries(score.facets).filter(([code])=>code.startsWith(domain)).map(([code,scale])=><div key={code}>
          <Bar label={facetName(code)} value={scale.normalized_scale_score} locale={locale}/>
          <span className="raw">{t("raw")} {scale.raw_score} / {scale.raw_maximum}</span>
          <details className="facet-detail"><summary className="facet-key">{!lightweight && <Image src={"/assets/facets/"+code.toLowerCase()+".svg"} width={18} height={18} alt="" unoptimized/>}{facetName(code)}</summary><p className="facet-definition">{interpretation.data?.facets[code]?.definition}</p></details></div>)}</details></article>)}</div>
    </section>}
    <section className="panel report-block report-method"><h2><Info size={19}/>{t("methodology")}</h2>
      <p>{t("methodCopy")}</p><p>{t("limitsCopy")}</p>
      <p className="muted">{t("version")} {score.instrument_version} · {score.scoring_version}</p></section>
    {profile.data?.ai_enabled && <Assistant id={id} locale={locale} t={t} comparison={comparison} evidenceName={evidenceName}/>}
    {profile.data?.research_enabled && (score.questionnaire_language??"en")==="en" && <Contribution id={id} t={t}/>}
  </div>;
}

function Assistant({id,locale,t,comparison,evidenceName}: {
  id:string;locale:Locale;t:Translate;comparison:string;evidenceName:(code:string)=>string;
}) {
  const [consent,setConsent] = useState(false);
  const [intent,setIntent] = useState<keyof typeof intents>("profile");
  const [focus,setFocus]=useState("");
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState<unknown>();
  const stored = useData<Notes|null>(url(id)+"/ai");
  const index = locale==="en"?0:locale==="ru"?1:2;
  async function request(method:"POST"|"DELETE") {
    setBusy(true);setError(undefined);
    const selected = intent==="history" && !comparison ? "profile" : intent;
    try {
      await api(url(id)+"/ai",method,method==="POST"?{consent:true,locale,intent:selected,focus:focus?[focus]:[],previous_id:selected==="history"?comparison:null}:undefined);
      stored.retry();setConsent(false);
    } catch (error) {setError(error);} finally {setBusy(false);}
  }
  return <section className="panel report-block report-method"><h2><Sparkles size={19}/>{t("ai")}</h2><p>{t("aiNote")}</p>
    <Issue t={t} error={error ?? stored.error}/>
    {stored.data && <>{(stored.data.turns??[{...stored.data,intent:"profile",focus:[],locale}]).map((turn,j)=><details key={j} open={j===(stored.data?.turns?.length??1)-1}><summary>{intents[turn.intent as keyof typeof intents]?.[index]??t("ai")}</summary><ul>{turn.observations.map((note,i)=><li key={i}>{note.text} ({note.evidence.map(evidenceName).join(", ")})</li>)}</ul><ul>{turn.questions.map((question,i)=><li key={i}>{question}</li>)}</ul></details>)}
      <button className="button secondary" disabled={busy} onClick={()=>request("DELETE")}>{t("clearAi")}</button></>}
    <label className="check-row"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)}/>{t("aiConsent")}</label>
    <label className="check-row">{t("assistantFocus")} <select value={focus} onChange={e=>setFocus(e.target.value)}><option value="">{t("domainProfile")}</option>{[...domainOrder,...Object.keys(facets)].map(code=><option value={code} key={code}>{evidenceName(code)}</option>)}</select></label>
    <div className="actions"><select aria-label={t("ai")} value={intent==="history" && !comparison ? "profile" : intent}
      onChange={e=>setIntent(e.target.value as keyof typeof intents)}>
      {Object.entries(intents).filter(([key])=>key!=="history" || comparison).map(([key,labels])=><option key={key} value={key}>{labels[index]}</option>)}
    </select><button className="button primary" disabled={busy || !consent} onClick={()=>request("POST")}>{busy?t("loading"):t("generate")}</button></div>
  </section>;
}

function Contribution({id,t}: {id:string;t:Translate}) {
  const [consent,setConsent] = useState(false);
  const [token,setToken] = useState("");
  const withdrawal = useRef("");
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState<unknown>();
  async function contribute() {
    setBusy(true);setError(undefined);
    try {
      if (!withdrawal.current) {
        const secret = crypto.getRandomValues(new Uint8Array(32));
        withdrawal.current = btoa(String.fromCharCode(...secret)).replaceAll("+","-").replaceAll("/","_").replace(/=+$/,"");
      }
      await api(url(id)+"/research","POST",{consent:true,token:withdrawal.current});
      setToken(withdrawal.current);
    }
    catch (error) {setError(error);} finally {setBusy(false);}
  }
  return <section className="panel report-block report-method"><h2>{t("share")}</h2>
    <Issue t={t} error={error}/>
    {token ? <label>{t("token")} <input readOnly value={token} onFocus={e=>e.target.select()}/></label> : <>
      <label className="check-row"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)}/>{t("shareConsent")}</label>
      <Link className="plain-link" href="/privacy">{t("privacy")}</Link>
      <div className="actions"><button className="button secondary" disabled={busy||!consent} onClick={contribute}>{t("share")}</button></div>
    </>}
  </section>;
}
