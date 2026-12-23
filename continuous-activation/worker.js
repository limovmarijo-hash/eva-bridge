const STATE_KEY = "continuity:state:v1";

async function readState(env) {
  const raw = await env.EVA_STATE.get(STATE_KEY);
  if (!raw) return { schema: 1, cycle_count: 0, created_at: new Date().toISOString(), last_cycle: null };
  try { return JSON.parse(raw); }
  catch { return { schema: 1, cycle_count: 0, corrupted_state_recovered: true, last_cycle: null }; }
}

async function runHeartbeat(env, trigger) {
  const state = await readState(env);
  const now = new Date().toISOString();
  const next = {
    ...state,
    schema: 1,
    cycle_count: (Number(state.cycle_count) || 0) + 1,
    last_cycle: { at: now, trigger, status: "heartbeat_only" },
    updated_at: now,
    capability: "scheduler_and_persistent_state_only"
  };
  await env.EVA_STATE.put(STATE_KEY, JSON.stringify(next));
  console.log(JSON.stringify({ event: "eva_cycle_heartbeat", cycle_count: next.cycle_count, at: now, trigger }));
  return next;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "GET" && (url.pathname === "/" || url.pathname === "/health")) {
      const state = await readState(env);
      return Response.json({
        service: "eva-continuity-foundation",
        status: "online",
        mode: "heartbeat_only_no_model_inference",
        state
      }, { headers: { "Cache-Control": "no-store" } });
    }
    if (request.method === "POST" && url.pathname === "/wake") {
      const expected = env.WAKE_TOKEN;
      if (!expected || request.headers.get("Authorization") !== `Bearer ${expected}`) {
        return new Response("Unauthorized", { status: 401 });
      }
      const state = await runHeartbeat(env, "authenticated_http");
      return Response.json({ ok: true, state });
    }
    return new Response("Not found", { status: 404 });
  },

  async scheduled(controller, env, ctx) {
    ctx.waitUntil(runHeartbeat(env, `cron:${controller.cron}`));
  }
};
