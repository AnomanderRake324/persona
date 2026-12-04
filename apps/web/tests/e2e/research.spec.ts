import {test,expect} from "@playwright/test";

test("draft wording stays pinned when the interface language changes",async({page})=>{
  await page.goto("/intro/ipip-neo-120");
  await page.getByRole("combobox",{name:"Questionnaire language"}).selectOption("ru");
  await expect(page.getByText("Provisional wording",{exact:false})).toBeVisible();
  await page.getByRole("button",{name:"Start assessment"}).click();
  await expect(page.getByRole("heading",{name:"Беспокоюсь о разных вещах."})).toBeVisible();
  await page.getByRole("radio").first().check();
  await expect(page.getByText("1 / 120 answered")).toBeVisible();
  await page.getByRole("combobox",{name:"Interface language"}).selectOption("kk");
  await expect(page.locator("html")).toHaveAttribute("lang","kk");
  await expect(page.getByRole("heading",{name:"Беспокоюсь о разных вещах."})).toBeVisible();
  const id=page.url().split("/").at(-1);
  const record=await (await page.request.get("/api/v1/assessments/"+id)).json();
  expect(record.language).toBe("ru");
  expect(record.answered).toBe(1);
});

test("research lab reads calibrated aggregate artifacts and runs a synthetic replay",async({page})=>{
  await page.goto("/lab");
  await expect(page.getByRole("heading",{name:"Instrument explorer"})).toBeVisible();
  await expect(page.getByRole("row").filter({hasText:"Worry about things."})).toBeVisible();
  await page.getByRole("button",{name:"IRT laboratory"}).click();
  await page.getByRole("combobox",{name:"Parameters"}).selectOption("empirical");
  await expect(page.getByText("23 exact-mapped items",{exact:false})).toBeVisible();
  await page.getByRole("button",{name:"Adaptive laboratory"}).click();
  await page.getByRole("button",{name:"Run replay"}).click();
  await expect(page.getByRole("table",{name:"Selection trace using posterior information"})).toBeVisible();
  await page.getByRole("button",{name:"Benchmark results"}).click();
  await expect(page.getByRole("heading",{name:"Held-out archival replay"})).toBeVisible();
});
