import { Plugin } from "@opencode/plugin";
import { createCosmosReporter } from "./cosmos-reporter.mjs";

export default Plugin.define({
  id: "cosmos-acc",
  setup(ctx) {
    const controller = new AbortController();
    const report = createCosmosReporter({
      directory: ctx.location.directory,
      // Read only session metadata; never fetch message bodies or prompts.
      getSession: (sessionID) => ctx.session.get({ sessionID }),
    });

    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          await report(event);
        }
      } catch (error) {
        if (!controller.signal.aborted) {
          console.warn("[COSMOS] Assinatura de eventos encerrada:", error?.message || "erro desconhecido");
        }
      }
    })();

    return () => controller.abort();
  },
});
