import { chromium, devices } from "@playwright/test";
import { mkdir, writeFile, readdir, stat } from "node:fs/promises";
import { randomUUID } from "node:crypto";
import { join } from "node:path";
import { performance } from "node:perf_hooks";

const origin = process.env.PERSONA_WEB_URL ?? "http://localhost:3037";
const output = process.env.PERSONA_EVIDENCE_DIR;
if (!output) throw new Error("Set PERSONA_EVIDENCE_DIR.");
await mkdir(output, { recursive:true });
const browser=await chromium.launch();
const api="/api/v1";
const headers={Origin:origin};
const all=[];
async function capture(page,name) {
  await page.screenshot({path:join(output,name+".png"),fullPage:true,animations:"disabled"});
}
function median(values) {
  const finite=values.filter(value=>Number.isFinite(value)).sort((a,b)=>a-b);
  return finite.length?finite[Math.floor(finite.length/2)]:null;
}
async function request(client, method, route, data) {
  const response=await client.fetch(origin+api+route,{method,headers,data});
  if(!response.ok()) throw new Error(route+" failed ("+response.status()+")");
  return response;
}
async function seedReport(page) {
  const bank=await (await request(page.request,"GET","/research/instruments/ipip-neo-120/1.0.0")).json();
  await request(page.request,"POST","/session");
  const id=randomUUID();
  const record=await (await request(page.request,"POST","/assessments",{id,instrument:"ipip-neo-120",version:"1.0.0"})).json();
  const answers=bank.instrument.items.map(item=>{
    const code=item.facet;
    const target=code==="E2"||code==="C2"?1:code==="E3"||code==="C4"||code==="O4"?5:item.domain==="O"?4:3;
    return {item_id:item.id,value:item.direction>0?target:6-target};
  });
  await request(page.request,"PUT","/assessments/"+id+"/answers",{revision:record.revision,answers});
  await request(page.request,"POST","/assessments/"+id+"/finalize");
  return id;
}
try {
  for(const [name,device] of [["desktop",devices["Desktop Chrome"]],["tablet",{viewport:{width:820,height:1100},hasTouch:true}],["mobile",devices["Pixel 7"]]]){
    const observations=[];
    for(let n=0;n<5;n++){
      const context=await browser.newContext(device);
      const page=await context.newPage();
      await page.addInitScript(()=>{
        window.measure={lcp:null,cls:0,interaction:null};
        new PerformanceObserver(entries=>{
          for(const entry of entries.getEntries()) window.measure.lcp=entry.startTime;
        }).observe({type:"largest-contentful-paint",buffered:true});
        new PerformanceObserver(entries=>{
          for(const entry of entries.getEntries()) if(!entry.hadRecentInput) window.measure.cls+=entry.value;
        }).observe({type:"layout-shift",buffered:true});
        new PerformanceObserver(entries=>{
          for(const entry of entries.getEntries()) if(entry.interactionId)
            window.measure.interaction=Math.max(window.measure.interaction??0,entry.duration);
        }).observe({type:"event",durationThreshold:16,buffered:true});
      });
      const start=performance.now();
      await page.goto(origin);
      await page.getByRole("heading",{name:"IPIP-NEO-120",exact:true}).waitFor();
      const visible=performance.now()-start;
      if(n===0){
        await page.locator(".hero-characters").evaluate(el=>el.decode());
        await capture(page,"landing-"+name);
      }
      await page.getByRole("button",{name:"Illustrative profile 2"}).click();
      await page.waitForTimeout(160);
      const metrics=await page.evaluate(()=>({
        ...window.measure,
        javascriptBytes:performance.getEntriesByType("resource").filter(entry=>entry.name.includes(".js"))
          .reduce((sum,entry)=>sum+entry.transferSize,0),
        horizontalOverflow:document.documentElement.scrollWidth>innerWidth,
      }));
      if(metrics.horizontalOverflow) throw new Error(name+" has horizontal overflow");
      observations.push({...metrics,instrumentVisible:visible});
      if(n===0){
        const id=await seedReport(page);
        await page.goto(origin+"/report/"+id);
        await page.getByRole("heading",{name:"Facet breakdown"}).waitFor();
        await page.getByRole("heading",{name:"Profile artwork"}).waitFor();
        await page.locator(".character-panel select").selectOption("creator");
        await page.locator('.character-portrait img[src$="/creator.webp"]').evaluate(el=>el.decode());
        if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)) throw new Error(name+" report has horizontal overflow");
        await capture(page,"report-"+name);
        if(name==="desktop") await page.locator(".character-panel").screenshot({path:join(output,"artwork-report-detail.png")});
        if(name==="desktop"){
          const panel=page.locator(".character-panel");
          await panel.locator("summary").click();
          await panel.getByLabel("Optional text for your card").fill("Illustrative profile");
          const cardPromise=page.waitForEvent("download");
          await panel.getByRole("button",{name:"Download share card"}).click();
          await (await cardPromise).saveAs(join(output,"share-card-sample.png"));
          const latencies=[];
          for(const locale of ["en","ru","kk"]){
            const startPdf=performance.now();
            const pdf=await request(page.request,"GET","/assessments/"+id+"/pdf?locale="+locale+"&avatar=creator");
            const bytes=await pdf.body();
            if(bytes.slice(0,5).toString()!=="%PDF-") throw new Error("Invalid PDF "+locale);
            await writeFile(join(output,"report-sample-"+locale+".pdf"),bytes);
            latencies.push({locale,ms:performance.now()-startPdf,bytes:bytes.length});
          }
          await writeFile(join(output,"pdf-performance.json"),JSON.stringify(latencies,null,2)+"\n");
        }
        if(name==="desktop" || name==="mobile"){
          await page.goto(origin+"/lab");
          await page.getByRole("button",{name:"IRT laboratory"}).click();
          await page.getByText("Discrimination",{exact:false}).waitFor();
          await capture(page,"research-lab-"+name);
        }
        await request(page.request,"DELETE","/profile");
      }
      await context.close();
    }
    const values=Object.fromEntries(["lcp","cls","interaction","javascriptBytes","instrumentVisible"].map(key=>[key,median(observations.map(row=>row[key]))]));
    all.push({viewport:name,median:values,observations});
  }
  const assets = await readdir("public/assets",{recursive:true,withFileTypes:true});
  let assetBytes=0;
  for(const entry of assets) if(entry.isFile()) assetBytes+=(await stat(join(entry.parentPath,entry.name))).size;
  await writeFile(join(output,"frontend-performance-v02.json"),JSON.stringify({assetBytes,viewports:all},null,2)+"\n");
  console.log(JSON.stringify(all.map(row=>({viewport:row.viewport,...row.median})),null,2));
}finally{await browser.close();}
