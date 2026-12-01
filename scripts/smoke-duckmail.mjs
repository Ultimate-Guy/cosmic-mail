const API = "https://sczkzwfcpmngwglbydmu.supabase.co/functions/v1/null-mail-relay";
const APP_ORIGIN = process.env.MAIL_APP_ORIGIN || "https://cosmicv2.v75ultimate.workers.dev";
const controller = new AbortController();
const timer = setTimeout(() => controller.abort(), 15000);

function fail(message) {
  console.error("DuckMail smoke test failed: " + message);
  process.exitCode = 1;
}

async function main() {
  try {
    const domainsUrl = API + "/duck/domains";
    const domainResponse = await fetch(domainsUrl, {
      headers: { Accept: "application/json", Origin: APP_ORIGIN },
      signal: controller.signal
    });
    const allowOrigin = domainResponse.headers.get("access-control-allow-origin");
    if (!domainResponse.ok) {
      const body = (await domainResponse.text()).slice(0, 240);
      throw new Error("relay GET /duck/domains returned HTTP " + domainResponse.status + ": " + body);
    }
    if (!allowOrigin || (allowOrigin !== "*" && allowOrigin !== APP_ORIGIN)) {
      throw new Error("relay GET /duck/domains does not allow the Cosmic site origin (Access-Control-Allow-Origin=" + (allowOrigin || "missing") + ")");
    }

    const payload = await domainResponse.json();
    const list = Array.isArray(payload) ? payload : (payload && Array.isArray(payload["hydra:member"]) ? payload["hydra:member"] : []);
    const domain = list.find(item =>
      item &&
      String(item.domain || "").toLowerCase() === "duckmail.sbs" &&
      item.isVerified !== false &&
      item.isPrivate !== true &&
      (item.ownerId === undefined || item.ownerId === null)
    );
    if (!domain) throw new Error("the relay did not return the verified public @duckmail.sbs domain");

    const preflight = await fetch(API + "/duck/accounts", {
      method: "OPTIONS",
      headers: {
        Origin: APP_ORIGIN,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type"
      },
      signal: controller.signal
    });
    const preflightOrigin = preflight.headers.get("access-control-allow-origin");
    const allowMethods = (preflight.headers.get("access-control-allow-methods") || "").toUpperCase();
    const allowHeaders = (preflight.headers.get("access-control-allow-headers") || "").toLowerCase();
    if (!preflight.ok) throw new Error("account creation preflight returned HTTP " + preflight.status);
    if (!preflightOrigin || (preflightOrigin !== "*" && preflightOrigin !== APP_ORIGIN)) {
      throw new Error("account creation preflight does not allow the Cosmic site origin");
    }
    if (!allowMethods.includes("POST") || !allowHeaders.includes("content-type")) {
      throw new Error("account creation preflight does not permit POST with Content-Type: application/json");
    }
    console.log("DuckMail smoke test passed: relay is reachable, @duckmail.sbs is listed, and browser account-creation CORS preflight is allowed.");
  } catch (error) {
    fail(error && error.message ? error.message : String(error));
  } finally {
    clearTimeout(timer);
  }
}

main();
