import { DurableObject } from "cloudflare:workers";

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const stub = env.EVA_CONTINUITY.get(env.EVA_CONTINUITY.idFromName("primary"));
    if (url.pathname === "/health" && request.method === "GET") return stub.fetch("https://internal/status");
    if (url.pathname === "/start" || url.pathname === "/pause") {
      if (request.method !== "POST" || !env.CONTROL_TOKEN || request.headers.get("Authorization") !== `Bearer ${env.CONTROL_TOKEN}`) return new Response("Unauthorized", {status:401});
      return stub.fetch(`https://internal/${url.pathname.slice(1)}`, {method:"POST"});
    }
    return new Response("Not found", {status:404});
  }
};

export class EvaContinuity extends DurableObject {
  async load() {
    const s = await this.ctx.storage.get("state");
    if (!s) return {schema:2,running:false,cycle_count:0,last_cycle:null};
    if (s.schema !== 2 || !Number.isSafeInteger(s.cycle_count) || s.cycle_count < 0) throw new Error("EVA_STATE_INVALID; refusing reset");
    return s;
  }
  async fetch(request) {
    const path = new URL(request.url).pathname;
    const s = await this.load();
    if (path === "/status") return Response.json({status:"online",activation_mode:"completion_chained",state:s},{headers:{"Cache-Control":"no-store"}});
    if (path === "/start") {
      if (!s.running) { s.running=true; await this.ctx.storage.put("state",s); if (await this.ctx.storage.getAlarm() === null) await this.ctx.storage.setAlarm(Date.now()); }
      return Response.json({ok:true,state:s});
    }
    if (path === "/pause") { s.running=false; await this.ctx.storage.put("state",s); await this.ctx.storage.deleteAlarm(); return Response.json({ok:true,state:s}); }
    return new Response("Not found",{status:404});
  }
  async alarm() {
    const s = await this.load();
    if (!s.running) return;
    const id=s.cycle_count+1, started=new Date().toISOString();
    try {
      // Placeholder only: replace with one bounded, checkpointed EVA task step.
      s.cycle_count=id;
      s.last_cycle={id,started_at:started,finished_at:new Date().toISOString(),status:"heartbeat_only",trigger:"previous_cycle_completed"};
      s.last_result="No AI task executed; activation-chain proof only.";
      await this.ctx.storage.put("state",s);
      // The next activation is requested only after this cycle's state is persisted.
      if (s.running) await this.ctx.storage.setAlarm(Date.now());
    } catch(e) {
      s.last_cycle={id,started_at:started,finished_at:new Date().toISOString(),status:"failed",error:String(e).slice(0,400)};
      await this.ctx.storage.put("state",s);
      if (s.running) await this.ctx.storage.setAlarm(Date.now()+2000);
    }
  }
}