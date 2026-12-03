"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { CircleCheck, Globe, Save } from "lucide-react";
import { ApiError, Assessment, Questions, Summary, api, form, progress, url } from "@/lib/api";
import { Locale, Translate, options } from "@/lib/locale";
import { Issue, State, useData } from "./common";

function elapsedSince(mark: number) {
  return Math.min(600000, Math.max(0, Math.round(performance.now() - mark)));
}

export function Introduction({name,t}: {name:string;t:Translate}) {
  const {data,error,retry} = useData<Questions>("/instruments/" + encodeURIComponent(name) + "/1.0.0");
  const [busy,setBusy] = useState(false);
  const [problem,setProblem] = useState<unknown>();
  const id = useRef<string | undefined>(undefined);
  const router = useRouter();
  async function begin() {
    if (!data) return;
    setBusy(true); setProblem(undefined);
    try {
      id.current ??= crypto.randomUUID();
      await api("/session","POST");
      const result = await api<Summary>("/assessments","POST",{id:id.current,instrument:data.instrument,version:data.version});
      router.push("/question/"+result.id);
    } catch (error) {setProblem(error);setBusy(false);}
  }
  if (!data) return <State t={t} error={error} retry={retry}/>;
  return <><div className="page-head"><p className="kicker">{t("assessments")}</p><h1>{data.name}</h1>
    <p>{data.total} {t("questions")} · {t("bigFive")}</p></div>
    <article className="panel prose"><h2>{t("intro")}</h2><p>{t("instructions")}</p><p>{t("guestInfo")}</p>
      <p className="pill"><Globe size={15}/> {t("englishItems")}</p>
      <p>{t("version")} {data.version} · <a href={data.source}>{t("source")}</a></p>
      <Issue t={t} error={problem}/>
      <div className="actions"><button className="button primary" disabled={busy} onClick={begin}>{busy?t("loading"):t("start")}</button>
        <Link className="button secondary" href="/assessments">{t("assessments")}</Link></div>
    </article></>;
}
export function AssessmentFlow({id,t,locale,online}: {id:string;t:Translate;locale:Locale;online:boolean}) {
  const loaded = useData<Assessment>(url(id));
  const questions = useData<Questions>(loaded.data ? form(loaded.data) : null);
  if (!loaded.data) return <State t={t} error={loaded.error} retry={loaded.retry}/>;
  if (loaded.data.finalized_at) return <div className="panel state"><p>{t("completed")}</p>
    <Link className="button primary" href={"/results/"+id}>{t("report")}</Link></div>;
  if (!questions.data) return <State t={t} error={questions.error} retry={questions.retry}/>;
  return <Questionnaire initial={loaded.data} bank={questions.data} t={t} locale={locale} online={online} reload={loaded.retry}/>;
}

function Questionnaire({initial,bank,t,locale,online,reload}: {
  initial:Assessment;bank:Questions;t:Translate;locale:Locale;online:boolean;reload:()=>void;
}) {
  const [answers,setAnswers] = useState(initial.answers);
  const [revision,setRevision] = useState(initial.revision);
  const [index,setIndex] = useState(() => {
    const next = bank.items.findIndex(item => !(item.id in initial.answers));
    return next < 0 ? bank.total : next;
  });
  const [selected,setSelected] = useState<number | null>(() => {
    const first = bank.items.find(item => !(item.id in initial.answers));
    return first ? initial.answers[first.id] ?? null : null;
  });
  const [busy,setBusy] = useState(false);
  const [problem,setProblem] = useState<unknown>();
  const started = useRef(0);
  const mounted = useRef(false);
  const pending = useRef<{item_id:string;value:number;elapsed_ms:number}|null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const router = useRouter();
  const count = Object.keys(answers).length;
  const review = index === bank.total;
  const item = bank.items[index];
  useEffect(()=> {
    started.current = performance.now();
    if (mounted.current) heading.current?.focus();
    mounted.current = true;
  },[index]);
  function go(next:number, known = answers) {
    pending.current = null;
    setIndex(next); setSelected(known[bank.items[next]?.id] ?? null); setProblem(undefined);
  }
  async function next() {
    if (selected === null || !item) return;
    if (answers[item.id] === selected && !pending.current) {go(index+1);return;}
    setBusy(true); setProblem(undefined);
    try {
      const old = pending.current;
      const answer = old?.item_id === item.id && old.value === selected ? old : {
        item_id:item.id,value:selected,elapsed_ms:elapsedSince(started.current),
      };
      pending.current = answer;
      const saved = await api<Summary>(url(initial.id)+"/answers","PUT",{revision,answers:[answer]});
      const updated = {...answers,[item.id]:selected};
      setAnswers(updated); setRevision(saved.revision);
      go(index+1,updated);
    } catch (error) {setProblem(error);}
    finally {setBusy(false);}
  }
  async function finalize() {
    setBusy(true); setProblem(undefined);
    try {
      await api(url(initial.id)+"/finalize","POST");
      router.push("/results/"+initial.id);
    } catch (error) {setProblem(error);setBusy(false);}
  }
  const optionLabels = locale === "en" ? bank.response_scale : options[locale];
  return <div className="assessment-page">
    <div className="section-head"><div><p className="kicker">{t("bigFive")}</p><h1>{bank.name}</h1></div>
      <Link className="button secondary" href="/history">{t("continueLater")}</Link></div>
    <div className="progress-label"><span>{count} / {bank.total} {t("answered")}</span><span>{progress(count,bank.total)}%</span></div>
    <progress className="progress" value={count} max={bank.total} aria-label={t("answered")}/>
    <article className="panel question-panel">
      <p className="kicker">{review ? t("review") : t("question")+" "+(index+1)+" / "+bank.total}</p>
      <h2 ref={heading} tabIndex={-1} lang={review ? locale : "en"}>{review ? t("review") : item.wording}</h2>
      {review ? <>
        <p>{count === bank.total ? t("complete") : t("instructions")}</p>
        <p>{t("finalizeNote")}</p>
        <div className="question-index">{bank.items.map((entry,i)=>
          <button aria-label={t("question")+" "+(i+1)} className={answers[entry.id] ? "done" : ""}
            key={entry.id} onClick={()=>go(i)} disabled={busy}>{i+1}</button>)}</div>
      </> :
      <fieldset disabled={busy} className="response-options">
        <legend className="sr-only">{t("question")+" "+(index+1)}</legend>
        {optionLabels.map((label,i)=><label className={selected===i+1 ? "checked" : ""} key={i}>
          <input name="response" type="radio" value={i+1} checked={selected===i+1} onChange={()=>setSelected(i+1)}/>
          <span>{label}</span></label>)}
      </fieldset>}
      <Issue t={t} error={problem}/>
      {problem instanceof ApiError && problem.status===409 && <button className="button secondary" onClick={reload}>{t("reload")}</button>}
      <div className="question-actions">
        <button className="button secondary" disabled={index===0 || busy} onClick={()=>go(index-1)}>{t("previous")}</button>
        {!review && count===bank.total && <button className="button secondary" disabled={busy} onClick={()=>go(bank.total)}>{t("review")}</button>}
        <button className="button primary" disabled={busy || !online || (review ? count!==bank.total : selected===null)}
          onClick={review ? finalize : next}>{busy?t("loading"):t(review ? "submit" : "next")}</button>
      </div>
    </article>
    <p className="save-note"><span>{count ? <CircleCheck size={16}/> : <Save size={16}/>}</span>{t(count?"saved":"guestInfo")}</p>
  </div>;
}
