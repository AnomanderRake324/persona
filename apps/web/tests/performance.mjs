import { chromium, devices } from "@playwright/test";
const base = process.env.PERSONA_WEB_URL ?? "http://localhost:3000";
const browser=await chromium.launch();
try {
  const result = {};
  for (const [name,device] of [["desktop",devices["Desktop Chrome"]],["mobile",devices["Pixel 7"]]]) {
    const measures=[];
    for(let i=0;i<5;i++){
      const context=await browser.newContext(device);
      const page=await context.newPage();
      await page.addInitScript(() => {
        window.personaLcp=0;
        new PerformanceObserver(list=>{
          const entries=list.getEntries();
          if(entries.length) window.personaLcp=entries[entries.length-1].startTime;
        }).observe({type:"largest-contentful-paint",buffered:true});
      });
      const started=performance.now();
      await page.goto(base,{waitUntil:"load"});
      await page.getByRole("heading",{name:"IPIP-NEO-120",exact:true}).waitFor();
      const instrumentVisibleMs=performance.now()-started;
      await page.waitForTimeout(500);
      measures.push({instrumentVisibleMs,...await page.evaluate(()=>{
        const nav=performance.getEntriesByType("navigation")[0];
        return {ttfbMs:nav.responseStart,lcpMs:window.personaLcp,domContentLoadedMs:nav.domContentLoadedEventEnd};
      })});
      if(i===0 && process.env.PERSONA_TEST_WORK) {
        await page.screenshot({path:process.env.PERSONA_TEST_WORK+"/persona-"+name+".png",fullPage:true});
      }
      await context.close();
    }
    const medians=Object.fromEntries(Object.keys(measures[0]).map(key=>[key,
      Math.round(measures.map(m=>m[key]).sort((a,b)=>a-b)[2])]));
    result[name]={medians,measures};
  }
  console.log(JSON.stringify(result,null,2));
} finally {await browser.close();}
