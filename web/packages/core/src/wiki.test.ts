import { describe, expect, it } from "vitest";
import { norm, renderBody, renderInline, type WikiTarget } from "./wiki";

// An explicit index so the markdown rendering is tested in isolation (no feed loading).
const index = new Map<string, WikiTarget>([
  [
    norm("Cynthia Leis"),
    {
      url: "/network/lima/record/people/cynthia-leis/",
      label: "Cynthia Leis",
      kind: "person",
    },
  ],
]);

describe("renderBody — light markdown", () => {
  it("replaces a tracker number without breaking code, a link or a URL around it", () => {
    expect(renderBody("[issue #1451](https://example.org/report)", index)).toBe(
      '<p><a href="https://example.org/report">The tracking issue</a></p>',
    );
    expect(renderBody("run `fix #1451` now", index)).toBe("<p>run <code>fix #1451</code> now</p>");
    expect(renderBody("- [plan](https://example.org/x#1451)", index)).toBe(
      '<ul><li><a href="https://example.org/x#1451">plan</a></li></ul>',
    );
  });

  it("turns a tracker number into linked words and leaves a lot number alone", () => {
    expect(renderBody("confirmed (`x`, #360). See #1451 on Lot #7658", index)).toBe(
      '<p>confirmed (<code>x</code>). See <a href="https://github.com/watermark-directory/the-watermark-directory/issues/1451">the tracking issue</a> on Lot #7658</p>',
    );
  });

  it("renders `##` blocks as headings (## → h2, capped at h4)", () => {
    expect(renderBody("## How she appears", index)).toBe("<h2>How she appears</h2>");
    expect(renderBody("### Sub", index)).toBe("<h3>Sub</h3>");
    expect(renderBody("###### Deep", index)).toBe("<h4>Deep</h4>");
  });

  it("renders `- ` bullet blocks as a <ul>, folding soft-wrapped lines into one <li>", () => {
    const body = "- first item\n  wrapped onward\n- second item";
    expect(renderBody(body, index)).toBe("<ul><li>first item wrapped onward</li><li>second item</li></ul>");
  });

  it("renders inline bold, italic, and code", () => {
    expect(renderBody("a **bold** and *italic* and `code` here", index)).toBe(
      "<p>a <strong>bold</strong> and <em>italic</em> and <code>code</code> here</p>",
    );
  });

  it("renders `[text](url)` markdown links", () => {
    expect(renderBody("see [the policy](https://example.org/x.pdf) now", index)).toBe(
      '<p>see <a href="https://example.org/x.pdf">the policy</a> now</p>',
    );
  });

  it("sends a link into the corpus tree to the committed file, at whatever depth it was written", () => {
    const source = "https://github.com/watermark-directory/the-watermark-directory/blob/main/data";
    expect(renderBody("[p](../extracted/aedg/x.yaml)", index)).toBe(
      `<p><a href="${source}/extracted/aedg/x.yaml">p</a></p>`,
    );
    expect(renderBody("[p](../../reference/fort-wayne/x.geojson)", index)).toBe(
      `<p><a href="${source}/reference/fort-wayne/x.geojson">p</a></p>`,
    );
  });

  it("renders a link to a vaulted source document as its text: its bytes are not in git", () => {
    expect(renderBody("the [plan set](../documents/plans/4091289.pdf)", index)).toBe("<p>the plan set</p>");
  });

  it("resolves `[[wiki links]]` via the index; flags unresolved ones", () => {
    expect(renderBody("ask [[Cynthia Leis]] today", index)).toBe(
      '<p>ask <a href="/network/lima/record/people/cynthia-leis/">Cynthia Leis</a> today</p>',
    );
    expect(renderBody("who is [[Nobody]]?", index)).toContain(
      '<span class="wikilink-missing" title="unresolved wiki link">Nobody</span>',
    );
  });

  it("collapses paragraph soft wraps to spaces and splits blocks on blank lines", () => {
    expect(renderBody("line one\nline two\n\nnext para", index)).toBe(
      "<p>line one line two</p>\n<p>next para</p>",
    );
  });

  it("escapes HTML in body text (no injection through prose)", () => {
    expect(renderBody("a <script>x</script> & b", index)).toBe(
      "<p>a &lt;script&gt;x&lt;/script&gt; &amp; b</p>",
    );
  });
});

describe("renderInline — one line, no block wrapper", () => {
  it("renders a README-sourced collection description instead of printing its markdown", () => {
    expect(renderInline("**Collection:** `aedg/` · immutable source evidence")).toBe(
      "<strong>Collection:</strong> <code>aedg/</code> · immutable source evidence",
    );
  });

  it("escapes HTML before any markdown is applied", () => {
    expect(renderInline("**a** <b>x</b> & `<i>`")).toBe(
      "<strong>a</strong> &lt;b&gt;x&lt;/b&gt; &amp; <code>&lt;i&gt;</code>",
    );
  });

  it("resolves wiki links only against an index it is given", () => {
    expect(renderInline("see [[Cynthia Leis]]", index)).toBe(
      'see <a href="/network/lima/record/people/cynthia-leis/">Cynthia Leis</a>',
    );
  });
});

describe("inline markdown — what it refuses and what it leaves alone", () => {
  it("keeps a code span literal: emphasis markers inside it are not markdown", () => {
    expect(renderInline("`**Collection**` and **bold**")).toBe(
      "<code>**Collection**</code> and <strong>bold</strong>",
    );
    expect(renderInline("`a*b*c` `[x](y)` `[[Cynthia Leis]]`", index)).toBe(
      "<code>a*b*c</code> <code>[x](y)</code> <code>[[Cynthia Leis]]</code>",
    );
  });

  it("still renders a code span used as link text", () => {
    expect(renderInline("[`x.yaml`](../x.yaml)")).toBe('<a href="../x.yaml"><code>x.yaml</code></a>');
  });

  it("keeps balanced parentheses inside a link destination", () => {
    expect(renderInline("[the report](https://example.org/report_(2020).pdf) is out")).toBe(
      '<a href="https://example.org/report_(2020).pdf">the report</a> is out',
    );
  });

  it("links relative, http(s) and mailto destinations", () => {
    expect(renderInline("[a](../x.yaml) [b](#frag) [c](http://e.org/) [d](mailto:a@e.org)")).toBe(
      '<a href="../x.yaml">a</a> <a href="#frag">b</a> <a href="http://e.org/">c</a> <a href="mailto:a@e.org">d</a>',
    );
  });

  it("renders the text alone when a destination carries any other scheme", () => {
    expect(renderInline("[click](javascript:alert`1`) now")).toBe("click now");
    expect(renderInline("[click](JavaScript:void(0))")).toBe("click");
    expect(renderInline("[x](data:text/html;base64,AAAA)")).toBe("x");
    expect(renderBody("see [it](vbscript:x)", index)).toBe("<p>see it</p>");
  });

  it("refuses a destination a browser would read as a scheme once it drops control characters", () => {
    expect(renderInline("[click](\u0001javascript:alert)")).toBe("click");
    expect(renderInline("[click](java\u0000script:alert)")).toBe("click");
  });

  it("refuses a destination that holds a code span rather than nest a tag in the attribute", () => {
    expect(renderInline("[x](a`b`c)")).toBe("x");
  });
});
