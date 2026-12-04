"use client";
import { useEffect, useState } from "react";
import { CircleAlert } from "lucide-react";
import { ApiError, api } from "@/lib/api";
import type { Translate } from "@/lib/locale";

export function useData<T>(path: string | null): {data?:T;error?:unknown;retry:()=>void} {
  const [state, setState] = useState<{path: string | null; data?: T; error?: unknown}>({path:null});
  const [attempt, retry] = useState(0);
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    api<T>(path, "GET", undefined, controller.signal)
      .then(data => setState({path,data}))
      .catch(error => { if (!controller.signal.aborted) setState({path,error}); });
    return () => controller.abort();
  }, [path, attempt]);
  const current = state.path === path ? state : {data:undefined,error:undefined};
  return {...current, retry: () => {setState({path:null}); retry(n => n+1);} };
}

export function State({ t, error, retry }: {t:Translate; error?:unknown; retry?:()=>void}) {
  if (!error) return <div className="panel state" role="status"><div className="skeleton"></div>{t("loading")}</div>;
  return <div className="panel state" role="alert"><CircleAlert size={22}/><p>{t("error")}</p>
    {retry && <button className="button secondary" onClick={retry}>{t("retry")}</button>}
  </div>;
}

export function Issue({ t, error }: {t:Translate; error:unknown}) {
  if (!error) return null;
  return <p className="issue" role="alert">{error instanceof ApiError && error.status === 409 ? t("conflict") : t("error")}</p>;
}
