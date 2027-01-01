import { describe, expect, it } from "vitest";
import { RECORD_FACETS, SECTION_META } from "./readiness";
import { SITE_BASE, WALK_BASE } from "./routes";
import { type Crumb, lensForRoute, trailDeclared, trailFor } from "./trail";

/** `Directory › A › B` — the shape assertions read against, so a diff shows the whole trail. */
const render = (crumbs: Crumb[]): string => crumbs.map((c) => c.label).join(" › ");

describe("trailFor", () => {
  it("gives the root no trail — there is nothing above the directory", () => {
    expect(trailFor("/")).toEqual([]);
    expect(trailFor("")).toEqual([]);
  });

  it("opens every other trail with a link back to the directory", () => {
    expect(trailFor("/wiki/")[0]).toEqual({ label: "Directory", href: "/" });
    expect(trailFor("/about/mission")[0]).toEqual({ label: "Directory", href: "/" });
  });

  it("ends on the current page, unlinked", () => {
    const crumbs = trailFor("/about/mission");
    expect(render(crumbs)).toBe("Directory › About › Mission");
    expect(crumbs.at(-1)).toEqual({ label: "Mission" });
  });

  it("names the site a deep page sits under", () => {
    // The issue's second criterion: a deep Lima page and a deep Fort Wayne page must be
    // distinguishable at a glance. The label is the registry's place, not the URL id.
    expect(render(trailFor(`${SITE_BASE}/timeline`))).toBe("Directory › Lima › Timeline");
    expect(render(trailFor("/network/fort-wayne/timeline"))).toBe("Directory › Fort Wayne › Timeline");
  });

  it("names a second campus's study and skips the `f/` namespace (#1837)", () => {
    const crumbs = trailFor("/network/wilmington/study/f/ardent-tac-corridor/", {
      leaf: "Ardent/TAC corridor",
    });
    expect(render(crumbs)).toBe("Directory › Wilmington › Ardent/TAC corridor");
  });

  it("resolves the deepest content route in the build", () => {
    const crumbs = trailFor(`${SITE_BASE}/record/records/permits/4132514-epa-yaml`, {
      leaf: "Air permit-to-install 04-13251",
      labels: { permits: "Permits & approvals" },
    });
    expect(render(crumbs)).toBe(
      "Directory › Lima › The record › Records › Permits & approvals › Air permit-to-install 04-13251",
    );
    expect(crumbs.map((c) => c.href)).toEqual([
      "/",
      SITE_BASE,
      `${SITE_BASE}/record/`,
      `${SITE_BASE}/record/records/`,
      `${SITE_BASE}/record/records/permits/`,
      undefined,
    ]);
  });

  it("elides /network between the directory and a site, but keeps it as its own page", () => {
    // `/network` IS a page (#1888), so it gets a crumb when a reader is standing on it. As an
    // ancestor it would read "Directory › All sites › Lima" — the same thing named twice.
    expect(render(trailFor("/network"))).toBe("Directory › All sites");
    expect(render(trailFor(SITE_BASE))).toBe("Directory › Lima");
  });

  it("keeps a static sibling of the site param on the network tier", () => {
    // `/network/connect` must not resolve as a site slug.
    expect(render(trailFor("/network/connect"))).toBe("Directory › Connect");
  });

  it("drops the namespace segments that address no page", () => {
    // `<site>/doc` and `<site>/stories` have no landing; the child carries the name that matters.
    expect(render(trailFor(`${SITE_BASE}/doc/a1b2c3d4`, { leaf: "PRR-01-bundle.ocr.pdf" }))).toBe(
      "Directory › Lima › PRR-01-bundle.ocr.pdf",
    );
    // The codename segment is a URL key, not a title — the story page names it via `labels`.
    expect(
      render(trailFor(`${WALK_BASE}/water`, { leaf: "Water", labels: { "project-bosc": "Project BOSC" } })),
    ).toBe("Directory › Lima › Project BOSC › Water");
  });

  it("splices in ancestors the URL deliberately does not carry", () => {
    // The document permalink is flat by design (#1887) — the collection and container it drops
    // are exactly what a reader needs to climb back to.
    const crumbs = trailFor(`${SITE_BASE}/doc/a1b2c3d4`, {
      leaf: "0001_Notice.pdf",
      insert: [
        { label: "Documents", href: `${SITE_BASE}/record/documents/` },
        { label: "legal", href: `${SITE_BASE}/record/documents/legal/` },
        { label: "prr-mandamus", href: `${SITE_BASE}/record/documents/legal/prr-mandamus/` },
      ],
    });
    expect(render(crumbs)).toBe("Directory › Lima › Documents › legal › prr-mandamus › 0001_Notice.pdf");
  });

  it("prefers a page-supplied label for a segment the model cannot name", () => {
    const crumbs = trailFor(`${SITE_BASE}/record/documents/legal/prr-mandamus/page-4`, {
      labels: { legal: "Legal & records-access", "prr-mandamus": "prr-mandamus" },
    });
    expect(render(crumbs)).toBe(
      "Directory › Lima › The record › Documents › Legal & records-access › prr-mandamus › Page 4",
    );
  });

  it("uses the page title only where the leaf's name is data", () => {
    // A declared leaf keeps its editorial label even though Base always passes the page title.
    expect(render(trailFor(`${SITE_BASE}/environment/rsei`, { leaf: "Toxics" }))).toBe(
      "Directory › Lima › Topics › Environment › RSEI / toxics",
    );
    expect(render(trailFor("/wiki/entities/qts-realty-trust", { leaf: "QTS Realty Trust" }))).toBe(
      "Directory › Wiki › Entities › QTS Realty Trust",
    );
  });

  it("folds a nested narrative slug into one crumb — its parent directory has no landing", () => {
    expect(render(trailFor("/research/legal/mandamus-analysis/", { leaf: "The mandamus analysis" }))).toBe(
      "Directory › Research › The mandamus analysis",
    );
  });

  it("keeps essay breadcrumbs under Essays", () => {
    expect(trailFor("/essays/defense-nexus/")[1]).toEqual({ label: "Essays", href: "/essays/" });
  });

  it("does not link an ancestor that addresses no page", () => {
    const showcase = trailFor("/showcase/charts");
    expect(render(showcase)).toBe("Directory › Component previews › Chart set");
    expect(showcase[1].href).toBeUndefined();
  });

  it("strips the deploy base before resolving, and returns hrefs without it", () => {
    // Hrefs come back pre-base (the `nav.ts` convention); the template applies `withBase`.
    const crumbs = trailFor(`/bosc${SITE_BASE}/timeline`, { base: "/bosc" });
    expect(render(crumbs)).toBe("Directory › Lima › Timeline");
    expect(crumbs[1].href).toBe(SITE_BASE);
  });

  it("degrades an undeclared segment to plain text rather than a link it cannot vouch for", () => {
    const crumbs = trailFor("/wiki/entities/qts/nonsense");
    expect(render(crumbs)).toBe("Directory › Wiki › Entities › Qts › Nonsense");
    expect(crumbs.at(-1)?.href).toBeUndefined();
  });
});

describe("lens-gathered leaves climb through their lens", () => {
  it("names the lens that declares the leaf, linked to that site's lens landing", () => {
    const crumbs = trailFor(`${SITE_BASE}/environment/hydrology`);
    expect(render(crumbs)).toBe("Directory › Lima › Topics › Environment › Hydrology");
    expect(crumbs[2].href).toBeUndefined(); // no per-site lens index
    expect(crumbs[3].href).toBe(`${SITE_BASE}/lens/environment`);
  });

  it("uses the owning lens, not the URL prefix", () => {
    // The map lives under /environment/ but the Land lens is what gathers it.
    expect(render(trailFor(`${SITE_BASE}/environment/map`))).toBe(
      "Directory › Lima › Topics › Land › Watershed map",
    );
    expect(render(trailFor(`${SITE_BASE}/economy/grid`))).toBe(
      "Directory › Lima › Topics › Power › The grid backdrop",
    );
    // A #fragment facet (Power's consumer-energy section) doesn't steal the page from Economy.
    expect(render(trailFor(`${SITE_BASE}/economy/economics-baseline`))).toBe(
      "Directory › Lima › Topics › Economy › Localized labor baseline",
    );
  });

  it("every environment/economy leaf resolves to some lens", () => {
    for (const leaf of [
      "air",
      "enclave",
      "flow",
      "groundwater",
      "hydrology",
      "imagery",
      "map",
      "rsei",
      "seasonal",
      "thermal",
    ]) {
      expect(lensForRoute(`/environment/${leaf}`), leaf).toBeDefined();
    }
    for (const leaf of ["economics-baseline", "grid"]) {
      expect(lensForRoute(`/economy/${leaf}`), leaf).toBeDefined();
    }
  });
});

describe("trailDeclared", () => {
  it("accepts a declared route pattern and rejects an undeclared one", () => {
    expect(trailDeclared("/network/*/record/records/*/*")).toBe(true);
    expect(trailDeclared("/essays/**")).toBe(true);
    expect(trailDeclared("/")).toBe(true);
    expect(trailDeclared("/network/*/record/newthing")).toBe(false);
  });
});

describe("the trail model agrees with the section model", () => {
  // Two tables name the same destinations. They're declared separately — `readiness.ts` gates
  // pages, `trail.ts` names URL segments — so this pins them together rather than trusting the
  // labels to be re-typed identically.
  it("labels each record facet's index the way the facet declares it", () => {
    for (const facet of Object.values(RECORD_FACETS)) {
      // `route` is site-relative (`/record/records/`); the facets that live off `/record/` are the
      // record's own leaves, which is what this trail level covers.
      const crumbs = trailFor(`${SITE_BASE}${facet.route}`);
      expect(crumbs.at(-1)?.label, `facet ${facet.route}`).toBe(facet.label);
    }
  });

  it("labels the section landings the way SECTION_META does", () => {
    const landings: [string, keyof typeof SECTION_META][] = [
      ["/record/", "record"],
      ["/timeline", "timeline"],
      ["/environment/", "environment"],
      ["/leads", "leads"],
      ["/contacts", "contacts"],
      ["/reports/", "reports"],
    ];
    for (const [route, section] of landings) {
      expect(trailFor(`${SITE_BASE}${route}`).at(-1)?.label, route).toBe(SECTION_META[section].label);
    }
  });
});
