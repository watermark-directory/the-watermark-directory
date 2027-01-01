/**
 * The public balance sheet (epic #271 Phase 4 capstone, #273). Every narrative's band on
 * one register-encoded sheet, with the cost of opacity priced in aggregate: N withheld
 * records span the public's exposure, and producing them collapses the bands. Composes the
 * existing consumer models via the shared `UncertainOutcome` contract — no new data.
 *
 * Reads as a map of what *isn't* known, not a verdict. Reuses the uncertainty grammar.
 */
import type { BalanceUnit, BalanceSheetData } from "@watermark/core/balanceSheet";
import { fmtMw } from "@watermark/core/format";
import { fmtUsdM } from "@watermark/core/money";
import { siteHref } from "@watermark/core/base";
import { DistributionStrip, RegisterMark } from "./uncertaintyGrammar";

function formatter(unit: BalanceUnit): (n: number) => string {
  if (unit === "usd") return fmtUsdM;
  if (unit === "mw") return fmtMw;
  return (n) => `${n.toFixed(0)}%`;
}

// Use the exact same local outcomes as the report introduction and accessible table.
export default function BalanceSheet({
  sheet,
  site,
}: {
  sheet: BalanceSheetData;
  site: string;
}): JSX.Element {
  return (
    <div className="unc unc-balance">
      <h2>Estimated ranges</h2>
      <p className="unc-note">
        Each chart marks the central estimate and the range of possible outcomes. Open a report to check its
        assumptions.
      </p>
      <div className="unc-bs-rows">
        {sheet.rows.map((row) => {
          const o = row.outcome;
          const fmt = formatter(row.unit);
          const pad = (o.high - o.low) * 0.12 || 1;
          return (
            <div className="unc-bs-row" key={o.key}>
              <div className="unc-bs-rowhead">
                <RegisterMark register={o.register} />
                <a className="unc-bs-name" href={row.href}>
                  {row.narrative}
                </a>
                <span className="unc-bs-central">{fmt(o.central)}</span>
              </div>
              <div className="unc-bs-label">{o.label}</div>
              <DistributionStrip
                low={o.low}
                central={o.central}
                high={o.high}
                domain={[o.low - pad, o.high + pad]}
                register={o.register}
                format={fmt}
              />
              {o.resolvingRecord && (
                <div className="unc-bs-resolve">
                  <span className="unc-bs-resolve-tag">what would resolve it</span> {o.resolvingRecord}
                </div>
              )}
            </div>
          );
        })}
      </div>

      <h2>What disclosure could resolve</h2>
      <ul className="unc-bs-records">
        {sheet.resolvingRecords.map((rec) => (
          <li key={rec}>
            <RegisterMark register="open" /> {rec}
          </li>
        ))}
      </ul>
      <p className="unc-note">
        See the <a href={siteHref(site, "/record/legal/corpus-completeness-audit")}>record audit</a> for the
        missing documents and the history of requests for them.
      </p>
    </div>
  );
}
