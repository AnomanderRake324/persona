import { cookies } from "next/headers";
import { notFound } from "next/navigation";
import { Workspace } from "@/components/workspace";
import type { Locale } from "@/lib/locale";

export default async function Page({ params }: {params: Promise<{ route?: string[] }>}) {
  const {route = []} = await params;
  const [view = "home", id] = route;
  const singular = ["home","lab","workspace","assessments","history","methodology","limitations","profile","privacy"];
  const detail = ["intro","question","results","report"];
  if (!(singular.includes(view) && route.length < 2) &&
      !(detail.includes(view) && !!id && route.length === 2)) notFound();
  const jar = await cookies();
  const locale = jar.get("persona_locale")?.value as Locale | undefined;
  const theme = jar.get("persona_theme")?.value;
  return <Workspace key={route.join("/")} view={view} id={id}
    initialLocale={locale === "ru" || locale === "kk" ? locale : "en"} initialDark={theme === "dark"} initialLightweight={jar.get("persona_lite")?.value==="1"}/>;
}
