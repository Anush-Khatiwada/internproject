/* eslint-disable @typescript-eslint/no-explicit-any, @typescript-eslint/no-unused-vars, prefer-const */
import { http } from "msw/http";
import { db, getDb, persist, resetDb } from "./db";
import {
  paginate,
  drfError,
  detailError,
  localize,
  requireAuth,
  unauthorized,
  language,
  delay,
} from "./utils";
import { advancedHandlers, verifyPendingProfessionals } from "./advanced";
let failureStatus: number | undefined;
export function failNext(status: number) {
  failureStatus = status;
}
function response(body: unknown, status = 200) {
  if (failureStatus) {
    const s = failureStatus;
    failureStatus = undefined;
    return detailError(s, "Mock failure");
  }
  return Response.json(body, { status });
}
const access = (id: string) =>
  `mock-access.${id}.${Date.now() + 5 * 60 * 1000}`;
const refresh = (id: string) =>
  `mock-refresh.${id}.${Date.now() + 14 * 24 * 60 * 60 * 1000}`;
const recommendations: Record<string, string[]> = {
  relationship: [
    "support-topics:relationship",
    "exercises",
    "professionals:directory",
  ],
  just_talk: [
    "talk-requests:create",
    "support-topics:just_talk",
    "professionals:directory",
  ],
  stress: ["support-topics:self_help", "exercises", "professionals:directory"],
  low_mood: ["support-topics:self_help", "journal", "professionals:directory"],
  crisis: ["crisis:resources", "professionals:directory"],
  not_sure: ["support-topics:all", "professionals:directory"],
};
const questions = [
  [
    "primary_need",
    "What would you like support with?",
    "तपाईं के विषयमा सहयोग चाहनुहुन्छ?",
    [
      ["relationship", "Relationships", "सम्बन्ध"],
      ["just_talk", "Talk to someone", "कसैसँग कुरा"],
      ["stress", "Stress", "तनाव"],
      ["low_mood", "Low mood", "मन खिन्न"],
      ["crisis", "Urgent help", "तत्काल सहयोग"],
      ["not_sure", "Not sure", "निश्चित छैन"],
    ],
  ],
  [
    "relationship_status",
    "What best describes your relationship status?",
    "तपाईंको सम्बन्धको अवस्था कुन हो?",
    [
      ["single", "Single", "अविवाहित"],
      ["in_relationship", "In a relationship", "सम्बन्धमा"],
      ["married", "Married", "विवाहित"],
      ["separated", "Separated", "अलग"],
      ["divorced", "Divorced", "सम्बन्धविच्छेद"],
      ["complicated", "Complicated", "जटिल"],
    ],
  ],
  [
    "preferred_professional_gender",
    "Do you have a preferred professional gender?",
    "तपाईंलाई कुनै लिङ्गका परामर्शदाता सहज लाग्छ?",
    [
      ["any", "No preference", "कुनै प्राथमिकता छैन"],
      ["male", "Male", "पुरुष"],
      ["female", "Female", "महिला"],
    ],
  ],
  [
    "budget",
    "What is your budget preference?",
    "तपाईंको बजेट प्राथमिकता के हो?",
    [
      ["free", "Free", "निःशुल्क"],
      ["low_cost", "Lower cost", "कम खर्च"],
      ["any", "Any", "कुनै पनि"],
    ],
  ],
].map(([id, en, ne, opts]) => ({
  id,
  type: "single_choice",
  question: { en, ne },
  options: (opts as string[][]).map(([value, label, neLabel]) => ({
    value,
    label: { en: label, ne: neLabel },
  })),
}));
const responseTopic = (x: any, lang: string) => ({
  ...x,
  title: localize(x.title, lang),
  body: localize(x.body, lang),
});
const responseExercise = (x: any, lang: string) => ({
  ...x,
  title: localize(x.title, lang),
  description: localize(x.description, lang),
  steps: x.steps.map((s: any) => localize(s, lang)),
});
export const handlers = [
  http.post("*/api/auth/register/", async ({ request }) => {
    await delay();
    const b = (await request.json()) as any;
    if (db.users.some((u: any) => u.email === b.email))
      return drfError({ email: "A user with this email already exists." });
    if (
      typeof b.password !== "string" ||
      b.password.length < 8 ||
      b.password.toLowerCase() === "password" ||
      /^\d+$/.test(b.password)
    )
      return drfError({
        password: "This password is too short or too common.",
      });
    const u = {
      id: crypto.randomUUID(),
      email: b.email,
      phone: b.phone ?? "",
      role: "user",
      preferred_language: b.preferred_language ?? "en",
      is_onboarded: false,
      date_joined: new Date().toISOString(),
      password: b.password,
    };
    db.users.push(u);
    persist();
    const { password, ...safe } = u;
    return response(safe, 201);
  }),
  http.post("*/api/auth/token/", async ({ request }) => {
    await delay();
    const b = (await request.json()) as any;
    const u = db.users.find(
      (x: any) => x.email === b.email && x.password === b.password,
    );
    return u
      ? response({ access: access(u.id), refresh: refresh(u.id) })
      : detailError(401, "No active account found with the given credentials");
  }),
  http.post("*/api/auth/token/refresh/", async ({ request }) => {
    const { refresh: token } = (await request.json()) as any;
    const m = /^mock-refresh\.([\w-]+)\.(\d+)$/.exec(token ?? "");
    const u =
      m && Number(m[2]) > Date.now()
        ? db.users.find((x: any) => x.id === m[1])
        : null;
    return u
      ? response({ access: access(u.id), refresh: refresh(u.id) })
      : Response.json(
          {
            detail: "Given token not valid for any token type",
            code: "token_not_valid",
          },
          { status: 401 },
        );
  }),
  http.all("*/api/auth/me/", async ({ request }) => {
    const user = requireAuth(request);
    if (!user) return unauthorized(request);
    if (request.method === "GET") {
      const { password: _password, ...safe } = user;
      return response(safe);
    }
    const b = (await request.json()) as any;
    if (request.method === "PUT" && !b.email)
      return drfError({ email: "This field is required." });
    if (b.email) user.email = b.email;
    if (b.phone !== undefined) user.phone = b.phone;
    if (b.preferred_language) user.preferred_language = b.preferred_language;
    persist();
    const { password: _password, ...safe } = user;
    return response(safe);
  }),
  http.get("*/api/onboarding/questions/", () => response({ questions })),
  http.all("*/api/onboarding/", async ({ request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    let item = (db.onboarding[u.id] ??= {
      primary_need: "",
      relationship_status: "",
      concerns: [],
      preferred_professional_gender: "",
      budget: "any",
    });
    if (request.method !== "GET") {
      Object.assign(item, await request.json());
      u.is_onboarded = true;
      persist();
    }
    return response({
      ...item,
      recommended_sections: recommendations[item.primary_need || "not_sure"],
    });
  }),
  http.get("*/api/support-topics/", ({ request }) => {
    const u = requireAuth(request);
    const lang = language(request, u ?? undefined);
    const p = new URL(request.url).searchParams;
    let rows = db.topics
      .filter((x: any) => !p.has("section") || x.section === p.get("section"))
      .map((x: any) => responseTopic(x, lang));
    return response(paginate(rows, Number(p.get("page") ?? 1)));
  }),
  http.get("*/api/support-topics/:id/", ({ params, request }) => {
    const x = db.topics.find((x: any) => x.id === Number(params.id));
    return x
      ? response(responseTopic(x, language(request)))
      : detailError(404, "Not found.");
  }),
  http.get("*/api/exercises/", ({ request }) => {
    const p = new URL(request.url).searchParams,
      lang = language(request);
    const rows = db.exercises
      .filter(
        (x: any) => !p.has("category") || x.category === p.get("category"),
      )
      .map((x: any) => responseExercise(x, lang));
    return response(paginate(rows, Number(p.get("page") ?? 1)));
  }),
  http.get("*/api/exercises/:id/", ({ params, request }) => {
    const x = db.exercises.find((x: any) => x.id === Number(params.id));
    return x
      ? response(responseExercise(x, language(request)))
      : detailError(404, "Not found.");
  }),
  http.get("*/api/talk-requests/", ({ request }) => {
    const u = requireAuth(request);
    return u
      ? response(
          paginate(
            db.talkRequests
              .filter((x: any) => x.user === u.id)
              .map(({ user, ...x }: any) => x),
          ),
        )
      : unauthorized(request);
  }),
  http.post("*/api/talk-requests/", async ({ request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    const b = (await request.json()) as any;
    const x = {
      id: crypto.randomUUID(),
      message: b.message ?? "",
      preferred_language: b.preferred_language ?? "en",
      status: "pending",
      created_at: new Date().toISOString(),
      user: u.id,
    };
    db.talkRequests.push(x);
    persist();
    const { user, ...safe } = x;
    return response(safe, 201);
  }),
  http.get("*/api/exercise-completions/", ({ request }) => {
    const u = requireAuth(request);
    return u
      ? response(
          paginate(
            db.completions
              .filter((x: any) => x.user === u.id)
              .map(({ user, ...x }: any) => x),
          ),
        )
      : unauthorized(request);
  }),
  http.post("*/api/exercise-completions/", async ({ request }) => {
    const u = requireAuth(request);
    if (!u) return unauthorized(request);
    const b = (await request.json()) as any;
    const x = {
      id: db.completions.length + 1,
      exercise: Number(b.exercise),
      notes: b.notes ?? "",
      created_at: new Date().toISOString(),
      user: u.id,
    };
    db.completions.push(x);
    persist();
    const { user, ...safe } = x;
    return response(safe, 201);
  }),
  http.get("*/api/crisis/resources/", () =>
    response(
      [...db.crisis].sort((a, b) => Number(b.is_24_7) - Number(a.is_24_7)),
    ),
  ),
];
handlers.push(...(advancedHandlers as any));
if (import.meta.env.DEV && typeof window !== "undefined") {
  (window as any).__mock = {
    resetDb,
    dump: () => structuredClone(getDb()),
    failNext,
    verifyPendingProfessionals,
  };
}
