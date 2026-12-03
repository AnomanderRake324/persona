import { defineConfig, devices } from "@playwright/test";
export default defineConfig({
  testDir:"./tests/e2e",
  fullyParallel:false,
  workers:1,
  timeout:120000,
  reporter:[["list"],["html",{open:"never"}]],
  use:{baseURL:"http://localhost:3017",trace:"off",actionTimeout:10000},
  projects:[
    {name:"desktop",use:{...devices["Desktop Chrome"]}},
    {name:"mobile",use:{...devices["Pixel 7"]}},
  ],
  webServer:[
    {command:"node ../../scripts/serve-e2e.mjs",url:"http://127.0.0.1:8017/api/v1/health",timeout:60000},
    {command:"npm run build && npm run start -- --port 3017",url:"http://localhost:3017",timeout:90000,
      env:{API_INTERNAL_URL:"http://127.0.0.1:8017",NEXT_TELEMETRY_DISABLED:"1"}},
  ],
});
