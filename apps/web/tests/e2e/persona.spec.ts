import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
const origin = "http://localhost:"+(process.env.PERSONA_E2E_WEB_PORT ?? "3017");
const base = "/api/v1";

for (const size of [120, 300]) test("complete IPIP-NEO-" + size + " and export its report", async ({page,context},info)=>{
  await page.goto("/");
  await expect(page.locator(".hero-characters")).toHaveJSProperty("naturalWidth",850);
  await page.getByRole("link",{name:"Start assessment"}).click();
  const card = page.getByRole("article").filter({has:page.getByRole("heading",{name:"IPIP-NEO-"+size,exact:true})});
  await card.getByRole("link",{name:"View assessment"}).click();
  await page.getByRole("button",{name:"Start assessment"}).click();
  await expect(page.getByRole("heading",{name:"Worry about things."})).toBeVisible();
  await expect(page.locator('img[src*="/assets/characters/"]')).toHaveCount(0);
  await page.getByRole("radio",{name:"Moderately accurate",exact:true}).check();
  await page.getByRole("button",{name:"Save and continue"}).click();
  await page.getByRole("link",{name:"Continue later"}).click();
  await page.getByRole("link",{name:"Resume"}).click();
  await expect(page.getByText("1 / "+size+" answered")).toBeVisible();
  const id = new URL(page.url()).pathname.split("/").at(-1);
  const recordPath=base+"/assessments/"+id;
  if (info.project.name==="mobile") {
    const state=await (await page.request.get(recordPath)).json();
    const bank=await (await page.request.get(base+"/instruments/ipip-neo-"+size+"/1.0.0")).json();
    const response=await page.request.put(recordPath+"/answers",{
      headers:{Origin:origin},data:{revision:state.revision,answers:bank.items.slice(1,size-1).map((i:{id:string})=>({item_id:i.id,value:3}))},
    });
    expect(response.status()).toBe(200);
    await page.reload();
    await expect(page.getByText((size-1)+" / "+size+" answered")).toBeVisible();
  }
  const remaining = info.project.name==="desktop" ? size-1 : 1;
  for(let i=0;i<remaining;i++){
    await page.getByRole("radio",{name:"Neither inaccurate nor accurate",exact:true}).check();
    await page.getByRole("button",{name:"Save and continue"}).click();
    await expect(page.getByText((info.project.name==="desktop" ? i+2 : size)+" / "+size+" answered")).toBeVisible();
  }
  await page.getByRole("button",{name:"Submit assessment"}).click();
  await expect(page.getByRole("heading",{name:"Your personality profile"})).toBeVisible();
  await page.getByRole("link",{name:"View detailed report"}).click();
  await expect(page.getByRole("heading",{name:"Facet breakdown"})).toBeVisible();
  const jsonPromise=page.waitForEvent("download");
  await page.getByRole("link",{name:"Export JSON"}).click();
  expect((await jsonPromise).suggestedFilename()).toBe("persona-report.json");
  const resultBefore=await (await page.request.get(recordPath+"/result")).json();
  const portrait=page.locator(".character-portrait img");
  await expect(portrait).toHaveAttribute("src",/neutral\.webp$/);
  await expect(page.locator(".character-panel select option")).toHaveCount(17);
  await page.locator(".character-panel select").selectOption("creator");
  await expect(portrait).toHaveAttribute("src",/creator\.webp$/);
  await expect(portrait).toHaveJSProperty("naturalWidth",520);
  await expect(page.getByRole("link",{name:"Download PDF"})).toHaveAttribute("href",/avatar=creator/);
  const resultAfter=await (await page.request.get(recordPath+"/result")).json();
  expect(resultAfter).toEqual(resultBefore);
  const pdfPromise=page.waitForEvent("download");
  await page.getByRole("link",{name:"Download PDF"}).click();
  expect((await pdfPromise).suggestedFilename()).toBe("persona-report.pdf");
  await expect(page.getByText("Percentiles, population norms", {exact:false})).toBeVisible();
  if (info.project.name==="mobile") {
    await context.setOffline(true);
    await expect(page.getByText("You’re offline.",{exact:false})).toBeVisible();
    await context.setOffline(false);
  }
  const results=await new AxeBuilder({page}).withTags(["wcag2a","wcag2aa","wcag21a","wcag21aa"]).analyze();
  expect(results.violations).toEqual([]);
});

test("language, theme, keyboard focus, and responsive navigation",async({page},info)=>{
  await page.goto("/");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link",{name:"Skip to content"})).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("#content")).toBeFocused();
  if(info.project.name==="mobile"){
    await page.getByRole("button",{name:"Workspace"}).click();
    await expect(page.getByRole("navigation",{name:"Workspace"})).toBeVisible();
    await page.getByRole("button",{name:"Workspace"}).click();
  }
  await expect(page.getByRole("heading",{level:1})).toBeVisible();
  await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);

  await page.getByRole("combobox",{name:"Interface language"}).selectOption("ru");
  await expect(page.locator("html")).toHaveAttribute("lang","ru");
  await expect(page.getByRole("heading",{name:"Узнайте больше о своей личности."})).toBeVisible();
  await page.getByRole("combobox",{name:"Язык интерфейса"}).selectOption("kk");
  await expect(page.locator("html")).toHaveAttribute("lang","kk");
  await page.getByRole("button",{name:"Түс тақырыбын ауыстыру"}).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme","dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("lang","kk");
  await expect(page.locator("html")).toHaveAttribute("data-theme","dark");
  const results=await new AxeBuilder({page}).withTags(["wcag2a","wcag2aa","wcag21a","wcag21aa"]).analyze();
  expect(results.violations).toEqual([]);
});

test("create an account, sign back in, and erase private data",async({page},info)=>{
  await page.goto("/profile");
  await page.getByRole("button",{name:"Create account"}).click();
  const username="review."+info.project.name;
  const password="long test password for account flow";
  await page.getByRole("textbox",{name:"Username"}).fill(username);
  await page.getByLabel("Password",{exact:true}).fill(password);
  await page.getByRole("button",{name:"Create account",exact:true}).click();
  await expect(page.getByRole("heading",{name:username,exact:true})).toBeVisible();
  await page.getByRole("button",{name:"Sign out"}).click();
  await page.getByRole("textbox",{name:"Username"}).fill(username);
  await page.getByLabel("Password",{exact:true}).fill(password);
  await page.getByRole("button",{name:"Sign in",exact:true}).click();
  await expect(page.getByRole("heading",{name:username,exact:true})).toBeVisible();
  await page.goto("/privacy");
  await page.getByRole("button",{name:"Delete private data"}).click();
  await page.getByRole("button",{name:"Delete private data"}).click();
  await expect(page.getByText("Private data deleted.")).toBeVisible();
  await page.goto("/profile");
  await expect(page.getByRole("heading",{name:"Sign in",exact:true})).toBeVisible();
});
