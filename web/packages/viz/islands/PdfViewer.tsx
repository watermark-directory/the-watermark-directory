/**
 * PDF.js fallback reader (epic #274 / D1). The primary PDF tier is a native
 * `<object type="application/pdf">`; this canvas reader is the on-demand fallback for
 * browsers that won't inline a PDF (notably mobile). Lazy-hydrated (`client:visible`
 * inside a closed `<details>`), so pdf.js only loads when a reader opens it.
 *
 * Security: the corpus is adversarial source material, so `isEvalSupported: false`
 * (defense against CVE-2024-4367-class PDF JS) and we never run PDF-embedded scripts.
 */
import * as pdfjs from "pdfjs-dist";
import workerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { DOC_PAGE_EVENT, type DocPageEventDetail } from "@watermark/core/docView";
import { useEffect, useRef, useState } from "react";

pdfjs.GlobalWorkerOptions.workerSrc = workerUrl;

type Status = "loading" | "ready" | "error";

/** Render scale — 1.3× the PDF's own units reads cleanly at the reader's column width. */
const SCALE = 1.3;

/**
 * `initialPage` is the 1-based page to open at — the page a record was read from.
 *
 * Pages render **on demand**, as they scroll into view. The reader used to render every page up
 * front, which was fine for a four-page deed and is not for the corpus's bundles: the PRR
 * production is hundreds of pages, and opening it at page 318 should cost the pages around 318,
 * not the 317 before it. Every page gets a correctly-sized placeholder first so the scroll
 * position of any page is known before it has been drawn.
 */
export default function PdfViewer({
  src,
  label,
  initialPage,
}: {
  src: string;
  label?: string;
  initialPage?: number;
}): JSX.Element {
  const pagesRef = useRef<HTMLDivElement>(null);
  const [status, setStatus] = useState<Status>("loading");

  useEffect(() => {
    let cancelled = false;
    let observer: IntersectionObserver | undefined;
    let onJump: ((event: Event) => void) | undefined;
    const task = pdfjs.getDocument({ url: src, isEvalSupported: false });
    (async () => {
      try {
        const doc = await task.promise;
        const container = pagesRef.current;
        if (!container || cancelled) return;
        container.replaceChildren();

        // Placeholders are sized from page 1. A document whose pages differ in size gets each
        // canvas corrected when that page is drawn; until then the estimate keeps the scroll
        // geometry close enough to land on the right page.
        const first = await doc.getPage(1);
        if (cancelled) return;
        const estimate = first.getViewport({ scale: SCALE });

        const drawn = new Set<number>();
        const draw = async (canvas: HTMLCanvasElement): Promise<void> => {
          const n = Number(canvas.dataset.page);
          if (drawn.has(n)) return;
          drawn.add(n);
          const page = await doc.getPage(n);
          if (cancelled) return;
          const viewport = page.getViewport({ scale: SCALE });
          canvas.width = viewport.width;
          canvas.height = viewport.height;
          const ctx = canvas.getContext("2d");
          if (ctx) await page.render({ canvasContext: ctx, viewport }).promise;
        };

        observer = new IntersectionObserver(
          (entries) => {
            for (const entry of entries) {
              if (entry.isIntersecting) void draw(entry.target as HTMLCanvasElement);
            }
          },
          // A screen of lookahead either side, so a page is drawn before it is scrolled to.
          { root: container, rootMargin: "100% 0px" },
        );

        const canvases: HTMLCanvasElement[] = [];
        for (let n = 1; n <= doc.numPages; n++) {
          const canvas = document.createElement("canvas");
          canvas.className = "pdfjs-page";
          canvas.dataset.page = String(n);
          canvas.width = estimate.width;
          canvas.height = estimate.height;
          canvas.setAttribute("role", "img");
          canvas.setAttribute("aria-label", `Page ${n} of ${doc.numPages}`);
          container.appendChild(canvas);
          observer.observe(canvas);
          canvases.push(canvas);
        }

        const jump = (page: number): void => {
          const canvas = canvases[Math.min(Math.max(Math.trunc(page), 1), canvases.length) - 1];
          if (!canvas) return;
          const top = canvas.getBoundingClientRect().top - container.getBoundingClientRect().top;
          container.scrollTop += top;
        };
        onJump = (event: Event): void => {
          const detail = (event as CustomEvent<DocPageEventDetail>).detail;
          if (detail?.src === src) jump(detail.page);
        };
        window.addEventListener(DOC_PAGE_EVENT, onJump);

        if (initialPage && initialPage > 1) jump(initialPage);
        if (!cancelled) setStatus("ready");
      } catch {
        if (!cancelled) setStatus("error");
      }
    })();
    return () => {
      cancelled = true;
      observer?.disconnect();
      if (onJump) window.removeEventListener(DOC_PAGE_EVENT, onJump);
      task.destroy();
    };
  }, [src, initialPage]);

  return (
    <div className="pdfjs-viewer">
      {status === "loading" && <p className="docview-note">Rendering {label ?? "the PDF"}…</p>}
      {status === "error" && (
        <p className="docview-note">
          Couldn’t render this PDF in-browser.{" "}
          <a href={src} download>
            Download it
          </a>{" "}
          instead.
        </p>
      )}
      <div ref={pagesRef} className="pdfjs-pages" />
    </div>
  );
}
