import { spawn, spawnSync } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { fileURLToPath } from "node:url";
import { join } from "node:path";

const backend=fileURLToPath(new URL("../backend",import.meta.url));
const python=join(backend,".venv",process.platform==="win32"?"Scripts/python.exe":"bin/python");
const scratch=mkdtempSync(join(process.env.PERSONA_TEST_WORK ?? tmpdir(),"persona-e2e-"));
const env={...process.env,DATABASE_URL:"sqlite:///"+join(scratch,"assessment.db").replaceAll("\\","/"),
  PERSONA_ORIGIN:"http://localhost:"+(process.env.PERSONA_E2E_WEB_PORT ?? "3017"),PERSONA_SECURE_COOKIE:"false",AI_INTERPRETATION_ENABLED:"false",
  PERSONA_RESEARCH_ENABLED:"false"};
env.PYTHONPATH=fileURLToPath(new URL("../",import.meta.url));
const options={cwd:backend,env,stdio:"inherit"};
const migration=spawnSync(python,["-m","alembic","upgrade","head"],options);
if (migration.status!==0) process.exit(migration.status ?? 1);
const processHandle=spawn(python,["-m","uvicorn","app.main:app","--host","127.0.0.1","--port",process.env.PERSONA_E2E_API_PORT ?? "8017","--no-access-log"],options);
processHandle.on("exit",code=>process.exit(code ?? 0));
for (const signal of ["SIGTERM","SIGINT"]) process.on(signal,()=>processHandle.kill(signal));
