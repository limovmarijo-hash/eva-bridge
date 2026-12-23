import { DurableObject } from "cloudflare:workers";

// Free-plan guard: each successful cycle currently performs up to two state
// writes plus one alarm write. 30,000 cycles reserve ~10,000 of the 100,000
// daily SQLite row-write allowance for control operations and other usage.
const MAX_CYCLES_PER_UTC_DAY = 30_000;

function utcDay() {
  return new Date().toISOString().slice(0, 10);
}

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
    if (!s) return {schema:3,running:false,cycle_count:0,cycles_today:0,consecutive_failures:0,budget_day:utcDay(),last_cycle:null};
    if (s.schema !== 3 || !Number.isSafeInteger(s.cycle_count) || s.cycle_count < 0 ||
        !Number.isSafeInteger(s.cycles_today) || s.cycles_today < 0 || typeof s.budget_day !== "string") {
      throw new Error("EVA_STATE_INVALID; refusing reset");
    }
    s.consecutive_failures ??= 0;
    if (!Number.isSafeInteger(s.consecutive_failures) || s.consecutive_failures < 0) throw new Error("EVA_FAILURE_COUNTER_INVALID; refusing reset");
    return s;
  }

  async fetch(request) {
    const path = new URL(request.url).pathname;
    const s = await this.load();
    if (path === "/status") return Response.json({
      status:"online", activation_mode:"completion_chained",
      daily_cycle_limit:MAX_CYCLES_PER_UTC_DAY, state:s
    }, {headers:{"Cache-Control":"no-store"}});
    if (path === "/start") {
      if (!s.running) {
        s.running=true;
        await this.ctx.storage.put("state",s);
        if (await this.ctx.storage.getAlarm() === null) await this.ctx.storage.setAlarm(Date.now());
      }
      return Response.json({ok:true,state:s});
    }
    if (path === "/pause") {
      s.running=false;
      await this.ctx.storage.put("state",s);
      await this.ctx.storage.deleteAlarm();
      return Response.json({ok:true,state:s});
    }
    return new Response("Not found",{status:404});
  }

  async alarm() {
    const s = await this.load();
    if (!s.running) return;

    const day = utcDay();
    if (s.budget_day !== day) {
      s.budget_day=day;
      s.cycles_today=0;
    }
    if (s.cycles_today >= MAX_CYCLES_PER_UTC_DAY) {
      s.running=false;
      s.stop_reason="daily_free_plan_cycle_budget_reached";
      s.stopped_at=new Date().toISOString();
      await this.ctx.storage.put("state",s);
      return;
    }

    // Reserve this attempt before doing work, so failures/retries consume budget too.
    s.cycles_today += 1;
    s.cycle_count += 1;
    const id=s.cycle_count;
    const started=new Date().toISOString();
    await this.ctx.storage.put("state",s);

    try {
      // Placeholder only: replace with one bounded, checkpointed EVA task step.
      s.last_cycle={
        id,started_at:started,finished_at:new Date().toISOString(),
        status:"heartbeat_only",trigger:"previous_cycle_completed"
      };
      s.last_result="No AI task executed; activation-chain proof only.";
      s.last_error=null;
      s.consecutive_failures=0;
      s.stop_reason=null;
      await this.ctx.storage.put("state",s);

      // Schedule the next activation only after this cycle's result is durable.
      if (s.running && s.cycles_today < MAX_CYCLES_PER_UTC_DAY) {
        await this.ctx.storage.setAlarm(Date.now());
      } else if (s.running) {
        s.running=false;
        s.stop_reason="daily_free_plan_cycle_budget_reached";
        s.stopped_at=new Date().toISOString();
        await this.ctx.storage.put("state",s);
      }
    } catch(e) {
      s.last_cycle={
        id,started_at:started,finished_at:new Date().toISOString(),
        status:"failed",trigger:"previous_cycle_completed"
      };
      s.last_error=String(e).slice(0,400);
      s.consecutive_failures += 1;
      if (s.consecutive_failures >= 3) {
        s.running=false;
        s.stop_reason="three_consecutive_cycle_failures";
        s.stopped_at=new Date().toISOString();
      }
      await this.ctx.storage.put("state",s);
      if (s.running && s.cycles_today < MAX_CYCLES_PER_UTC_DAY) {
        // A failed activation is recorded; retry immediately, but stop after 3 consecutive failures.
        await this.ctx.storage.setAlarm(Date.now());
      } else if (s.running) {
        s.running=false;
        s.stop_reason="daily_free_plan_cycle_budget_reached";
        s.stopped_at=new Date().toISOString();
        await this.ctx.storage.put("state",s);
      }
    }
  }
}
