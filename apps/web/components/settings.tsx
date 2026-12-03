"use client";
import Link from "next/link";
import { useState } from "react";
import { ClipboardList, Trash2 } from "lucide-react";
import { api, Profile, Summary, url } from "@/lib/api";
import { Locale, Translate } from "@/lib/locale";
import { Issue, State, useData } from "./common";

export function HistoryPage({t,locale}: {t:Translate;locale:Locale}) {
  const [offset,setOffset] = useState(0);
  const [confirm,setConfirm] = useState<string>();
  const [problem,setProblem] = useState<unknown>();
  const [busy,setBusy] = useState(false);
  const data = useData<Summary[]>("/assessments?offset="+offset);
  async function remove(id:string) {
    setBusy(true);setProblem(undefined);
    try {await api(url(id),"DELETE");setConfirm(undefined);data.retry();}
    catch (error) {setProblem(error);} finally {setBusy(false);}
  }
  return <><div className="section-head page-head"><h1>{t("history")}</h1><Link className="button primary" href="/assessments">{t("start")}</Link></div>
    {!data.data ? <State t={t} error={data.error} retry={data.retry}/> : !data.data.length ? <div className="panel state">
      <ClipboardList size={26}/><h2>{t("empty")}</h2><p>{t("emptyCopy")}</p>
      {offset>0 && <button className="button secondary" onClick={()=>setOffset(Math.max(0,offset-50))}>{t("previous")}</button>}
    </div> : <div className="history-list">{data.data.map(record => <article className="panel history-row" key={record.id}>
      <div><h2>{record.instrument.toUpperCase()}</h2><p>
        {new Date(record.finalized_at ?? record.created_at).toLocaleDateString(locale)} · {record.answered}/{record.total} {t("answered")}</p></div>
      <span className="pill">{t(record.finalized_at ? "completed" : "inProgress")}</span>
      <div className="actions"><Link className="button secondary" href={(record.finalized_at ? "/results/" : "/question/")+record.id}>{t(record.finalized_at ? "report" : "resume")}</Link>
        <button className="icon-button" aria-label={t("remove")+" "+record.instrument.toUpperCase()} onClick={()=>setConfirm(record.id)}><Trash2 size={17}/></button></div>
      {confirm===record.id && <div className="confirm"><p>{t("confirmDelete")}</p><Issue t={t} error={problem}/>
        <button className="button danger" disabled={busy} onClick={()=>remove(record.id)}>{t("remove")}</button>
        <button className="button secondary" disabled={busy} onClick={()=>setConfirm(undefined)}>{t("cancel")}</button></div>}
    </article>)}</div>}
    <div className="actions pagination">{offset>0 && !!data.data?.length && <button className="button secondary" onClick={()=>setOffset(offset-50)}>{t("previous")}</button>}
      {data.data?.length===50 && <button className="button secondary" onClick={()=>setOffset(offset+50)}>{t("more")}</button>}</div>
  </>;
}

export function Account({t}: {t:Translate}) {
  const profile = useData<Profile>("/profile");
  const [register,setRegister] = useState(false);
  const [busy,setBusy] = useState(false);
  const [problem,setProblem] = useState<unknown>();
  async function submit(data:FormData) {
    setBusy(true);setProblem(undefined);
    try {
      await api(register ? "/account" : "/session/login","POST",{username:data.get("username"),password:data.get("password")});
      setRegister(false);
      profile.retry();
    } catch (error) {setProblem(error);} finally {setBusy(false);}
  }
  async function logout() {
    setBusy(true);setProblem(undefined);
    try {await api("/session","DELETE");setRegister(false);profile.retry();}
    catch (error) {setProblem(error);} finally {setBusy(false);}
  }
  return <><div className="page-head"><h1>{t("profileTitle")}</h1><p>{t("accountCopy")}</p></div>
    {!profile.data ? <State t={t} error={profile.error} retry={profile.retry}/> :
      <div className="panel prose form-panel">
      <Issue t={t} error={problem}/>
      {profile.data.username ? <><h2>{profile.data.username}</h2><button className="button secondary" disabled={busy} onClick={logout}>{t("logout")}</button></> :
        <><h2>{t(register?"register":"login")}</h2><p>{t("accountRules")}</p><form action={submit}>
          <label>{t("username")}<input name="username" autoComplete="username" required minLength={3} maxLength={32} pattern="[a-z][a-z0-9_.\-]{2,31}"/></label>
          <label>{t("password")}<input name="password" autoComplete={register?"new-password":"current-password"} type="password" required minLength={12} maxLength={128}/></label>
          <div className="actions"><button className="button primary" disabled={busy} type="submit">{t(register?"register":"login")}</button>
            <button className="button secondary" type="button" onClick={()=>{setRegister(!register);setProblem(undefined);}} disabled={busy}>{t(register?"login":"register")}</button></div>
        </form></>}
    </div>}
  </>;
}
export function Privacy({t}: {t:Translate}) {
  const profile = useData<Profile>("/profile");
  const [confirm,setConfirm] = useState(false);
  const [problem,setProblem] = useState<unknown>();
  const [status,setStatus] = useState("");
  const [busy,setBusy] = useState(false);
  async function erase() {
    setBusy(true);setProblem(undefined);
    try {await api("/profile","DELETE");setStatus(t("erased"));setConfirm(false);}
    catch (error) {setProblem(error);} finally {setBusy(false);}
  }
  async function withdraw(data:FormData) {
    setBusy(true);setProblem(undefined);
    try {await api("/research/withdraw","POST",{token:data.get("token")});setStatus(t("withdrawn"));}
    catch (error) {setProblem(error);} finally {setBusy(false);}
  }
  return <><div className="page-head"><h1>{t("privacy")}</h1><p>{t("privacyCopy")}</p></div>
    <div className="panel prose form-panel"><h2>{t("erase")}</h2><p>{t("eraseCopy")}</p>
      {confirm && <p>{t("confirmErase")}</p>}
      <Issue t={t} error={problem}/>{status && <p role="status">{status}</p>}
      <div className="actions">
        <button className="button danger" disabled={busy} onClick={()=>confirm ? erase() : setConfirm(true)}>{t("erase")}</button>
        {confirm && <button className="button secondary" disabled={busy} onClick={()=>setConfirm(false)}>{t("cancel")}</button>}</div>
      {profile.data?.research_withdrawal && <form action={withdraw}>
        <h2>{t("withdraw")}</h2><label>{t("token")}<input name="token" required minLength={43} maxLength={43}/></label>
        <button className="button secondary" disabled={busy}>{t("withdraw")}</button>
      </form>}</div></>;
}
