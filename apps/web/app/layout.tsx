import type { Metadata } from "next";
import type { ReactNode } from "react";
import { cookies } from "next/headers";
import { Locale } from "@/lib/locale";
import "./style.css";

export const metadata: Metadata = {
  title: "PERSONA — Personality Assessment",
  description: "Explore your Big Five personality profile through a transparent, private assessment.",
};

export default async function Root({ children }: { children: ReactNode }) {
  const jar = await cookies();
  const saved = jar.get("persona_locale")?.value;
  const locale: Locale = saved === "ru" || saved === "kk" ? saved : "en";
  const theme = jar.get("persona_theme")?.value === "dark" ? "dark" : "light";
  return <html lang={locale} data-theme={theme}><body>{children}</body></html>;
}
