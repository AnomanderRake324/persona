import { defineConfig, devices } from "@playwright/test";
const reuseExistingServer=process.env.PERSONA_E2E_REUSE==="1";
const webPort=process.env.PERSONA_E2E_WEB_PORT ?? "3017";
const apiPort=process.env.PERSONA_E2E_API_PORT ?? "8017";
const origin="http://localhost:"+webPort;
const api="http://127.0.0.1:"+apiPort;
export default defineConfig({
  testDir:"./tests/e2e",
  fullyParallel:false,
  workers:1,
  timeout:180000,
  reporter:[["list"],["html",{open:"never"}]],
  use:{baseURL:origin,trace:"off",actionTimeout:10000},
  projects:[
    {name:"desktop",use:{...devices["Desktop Chrome"]}},
    {name:"mobile",use:{...devices["Pixel 7"]}},
  ],
  webServer:[
    {command:"node ../../scripts/serve-e2e.mjs",url:api+"/api/v1/health",timeout:60000,reuseExistingServer},
    {command:"npm run build && npm run start -- --port "+webPort,url:origin,timeout:90000,reuseExistingServer,
      env:{API_INTERNAL_URL:api,NEXT_TELEMETRY_DISABLED:"1"}},
  ],
});
