import { beforeAll, expect, it, vi, afterEach } from "vitest";
import { onRequestGet as audit } from "@watermark/functions/api/admin/audit";
import { onRequestGet as users } from "@watermark/functions/api/admin/users";
import { onRequestPost as sites } from "@watermark/functions/api/admin/users/[sub]/admin-sites";
import { onRequestPost as groups } from "@watermark/functions/api/admin/users/[sub]/groups";
import { onRequestGet as profile, onRequestPatch as rename } from "@watermark/functions/api/account/profile";
import {
  onRequestGet as preferences,
  onRequestPatch as subscribe,
} from "@watermark/functions/api/account/notifications";
import { type CognitoTestKeyPair, fakeKV, generateCognitoKeyPair, mintIdToken } from "./_routeHarness";
import { localD1 } from "./_storeHarness";

let pair: CognitoTestKeyPair;
beforeAll(async () => {
  pair = await generateCognitoKeyPair();
});
afterEach(() => {
  vi.unstubAllGlobals();
});
function fixture() {
  const env = {
    AUTH_ENABLED: "true",
    APP_DB: localD1(),
    COGNITO_REGION: "us-east-2",
    COGNITO_USER_POOL_ID: "test",
    COGNITO_CLIENT_ID: "local",
    COGNITO_ADMIN_ACCESS_KEY_ID: "fixture",
    COGNITO_ADMIN_SECRET_ACCESS_KEY: "fixture",
    JWKS_CACHE: fakeKV({ jwks: JSON.stringify({ keys: [pair.jwk] }) }),
  };
  return async (role: string, method = "GET", body?: unknown) => {
    const id = await mintIdToken(pair, {
      sub: role,
      email: `${role}@example.invalid`,
      region: env.COGNITO_REGION,
      userPoolId: env.COGNITO_USER_POOL_ID,
      clientId: env.COGNITO_CLIENT_ID,
      groups: [role],
    });
    const request = new Request("https://example.invalid/?sub=reader", {
      method,
      headers: { authorization: `Bearer ${id}`, "content-type": "application/json" },
      body: JSON.stringify(body),
    });
    return { env, request, params: { sub: "reader" } };
  };
}

it.each(["standard", "early-access"])("denies %s access before any Cognito admin operation", async (role) => {
  const call = fixture();
  const outbound = vi.fn(() => {
    throw new Error("Unexpected Cognito call");
  });
  vi.stubGlobal("fetch", outbound);
  expect((await users(await call(role))).status).toBe(403);
  expect((await audit(await call(role))).status).toBe(403);
  expect((await sites(await call(role, "POST", { sites: [] }))).status).toBe(403);
  expect((await groups(await call(role, "POST", { groups: [] }))).status).toBe(403);
  expect(outbound).not.toHaveBeenCalled();
});

it("keeps account settings scoped to the authenticated subject on APP_DB", async () => {
  const call = fixture();
  expect((await rename(await call("reader", "PATCH", { display_name: "Reader" }))).status).toBe(200);
  expect(
    (
      await subscribe(
        await call("reader", "PATCH", { frequency: "daily", categories: ["tip"], email_verified: false }),
      )
    ).status,
  ).toBe(200);
  expect(await (await profile(await call("reader"))).json()).toMatchObject({ display_name: "Reader" });
  expect(await (await preferences(await call("reader"))).json()).toMatchObject({
    frequency: "daily",
    categories: ["tip"],
    email_verified: true,
  });
  expect(await (await profile(await call("admin"))).json()).toMatchObject({ display_name: null });
});

it("records the actor, target and group transition through the administrator routes", async () => {
  const call = fixture();
  vi.stubGlobal("fetch", async (_url: unknown, init: RequestInit) => {
    const target = new Headers(init.headers).get("x-amz-target")?.split(".").pop();
    if (target === "AdminListGroupsForUser") return Response.json({ Groups: [{ GroupName: "standard" }] });
    if (target === "AdminRemoveUserFromGroup" || target === "AdminAddUserToGroup") return Response.json({});
    throw new Error("Unexpected mock operation");
  });
  expect((await groups(await call("admin", "POST", { groups: ["site-admin"] }))).status).toBe(200);
  const result = await audit(await call("admin"));
  expect(result.status).toBe(200);
  expect(await result.json()).toEqual([
    {
      actor: "admin",
      target: "reader",
      action: "set-groups",
      before: ["standard"],
      after: ["site-admin"],
      at: expect.any(String),
    },
  ]);
});
