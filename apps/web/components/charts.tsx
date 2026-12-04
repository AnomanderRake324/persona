"use client";
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer } from "recharts";
import { domainOrder } from "@/lib/api";
import { Locale, nameOf } from "@/lib/locale";

export function TraitRadar({scores, locale, decorative = false}: {
  scores: Record<string, number>; locale: Locale; decorative?: boolean;
}) {
  const data = domainOrder.map(code => ({label: nameOf(locale, code), value: scores[code]}));
  return <div className={"radar " + (decorative ? "preview-radar" : "")} aria-hidden="true">
    <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={0}>
      <RadarChart accessibilityLayer={false} data={data} outerRadius="72%" margin={{left: 21, right: 26, top: 7, bottom: 7}}>
        <PolarGrid stroke="var(--grid)" />
        <PolarAngleAxis dataKey="label" tick={{fill:"var(--muted)",fontSize:decorative ? 11 : 12}} />
        <PolarRadiusAxis domain={[0, 100]} tick={false} tickCount={5} axisLine={false} />
        <Radar dataKey="value" stroke="var(--accent)" strokeWidth={2} fill="var(--accent)" fillOpacity={0.18}
          dot={{r:3,fill:"var(--accent)",stroke:"var(--panel)",strokeWidth:1}} isAnimationActive={false}/>
      </RadarChart>
    </ResponsiveContainer>
  </div>;
}
