# Document publication review

**Reuse a recorded clearance for unchanged material within its approved scope. Review changes in batches. Isolate the specific exception and let the rest proceed.**

This is Watermark’s editorial standard. It governs what we choose to republish. A custodian’s release is evidence of provenance. It does not resolve every question about redistribution, confidentiality or a more searchable format.

## Make the decision

| Finding | Action |
|---|---|
| Routine facts in public business | Keep the record intact. Examples include names, roles, meeting attendance, street addresses in minutes, contact blocks, signatures, seals, parcel references, maps, agency correspondence and lab tables. Their presence alone does not require masking or a separate page review. |
| Credible risk of identity theft, financial access, account takeover or similarly severe personal harm | Pause only the affected item. Examples include an SSN, full personal tax, passport or license identifier, usable bank or card details, live credentials, identifiable private medical information, or details identifying a protected person. Assess combinations in context. |
| Ambiguous match | Inspect the smallest relevant area privately. Compare the label, surrounding text and original image. A short account suffix, table cells joined by OCR or an isolated @ symbol is insufficient evidence on its own. Dismiss clear mismatches in the batch note. Escalate a credible unresolved risk. |
| Missing authority or an existing restriction | Keep the restriction. Check provenance, redistribution permission, seals, protective orders, confidentiality terms, existing withholds and redaction pairs independently. An editorial privacy decision cannot lift them. |

A public commenter’s address in minutes ordinarily stays. The same address tied to a documented safety restriction needs review. A routine signature stays. A signature beside a full account number calls for protecting the account details.

## Run one batch

1. **Identify the change.** The preparer lists the source or collection, version digests, intended surfaces and applicable clearance. Compare with the last approved batch. Include standalone transcripts, OCR, attachments, thumbnails and search text. A changed derivative gets its own check even when the PDF is unchanged.
2. **Reuse earlier decisions.** Skip duplicate review when the bytes, scope, rights and intended use are unchanged and there is no credible new risk. A baseline inventory digest or a working download alone does not establish clearance. Keep backlog screening separate from ordinary releases.
3. **Screen only the delta.** For new or changed records, inspect provenance once per consistent source and screen the changed files before promotion. Use the commands below. Check for high-risk categories the detector misses. Spot-check one representative record per new layout and any extraction gaps likely to conceal sensitive fields. For an unreadable form, inspect the affected fields visually or hold that item. No routine full-page review of every meeting packet.
4. **Split exceptions immediately.** The batch reviewer records one decision for routine material. No second reviewer is needed for ordinary details. Refer only unresolved risks to the publication owner with a specific question. Give each exception an owner and next action. If the material already falls inside a cleared collection, explicitly exclude it before that batch ships. If isolation fails, stop that release path until fixed.
5. **Verify the proposed output.** Compare the resolved download manifest and the actual feed, search and preview outputs against the intended changes. Check one ordinary example per format and every exception. Confirm omitted originals, stale snippets, metadata, cached copies and direct links cannot bypass restrictions. Check the public configuration because dev and preview can serve a wider corpus. Record approval before release. Search migration and deployment remain separate decisions.

## When redaction is necessary

- Preserve the original bytes. Remove only the sensitive value and any recoverable duplicates. Prefer an exact field mask to removing the line, page or file.
- Declare the derivative in `data/site/redactions.yaml`. Generate it with `uv run watermark documents redact`. Inspect every changed region, test text extraction, OCR and hidden content, compare unmodified pages, then record the verified copy digest. Run `uv run watermark documents redact --check`.
- Generate any public text from the approved visible copy. Point snippets and citations to that copy. If only the text is unsafe, omit it until corrected. Do not block a separately verified safe PDF. A safe excerpt does not authorize its source.
- For an already public high-risk finding, alert the publication owner privately and prioritize containment on each affected surface. Track history, mirrors and caches separately. Never include the matched value in logs, PRs, issues or public diffs.

## What the tools enforce

- `uv run watermark documents pii-screen --check` checks inventory coverage and digests. Baseline entries can pass without any content screening.
- With the file hydrated, `uv run watermark documents pii-screen --rel <collection/file>` writes a targeted review record. Repeat `--rel` for a batch. Screen v2 flags SSN patterns, selected labelled personal, medical and financial identifiers and private key headers. Dates of birth, personal contact signals and possible residential rosters remain informational. Check combinations, unlabelled identifiers, medical narratives, live credentials and safety restrictions separately.
- The advisory ledger in `data/site/pii-screen.yaml` grants no access. Honor prior decisions only for matching bytes. Resolve conflicting records before expanding access.
- `data/site/published-documents.yaml` defines cleared collections, globs, documents and explicit withholds. Exhibits can also qualify. A declared redaction source or a matching withhold takes precedence. Add a narrow withhold for a new exception inside a broad clearance. Review and document any boundary change explicitly. Keep prior overrides and derivatives until a specific decision replaces them.

## Resolve exceptions before pushing

Run both checks locally from the repository root. Use a recent base commit that contains the four publication manifests. Stage the intended changes first. CI compares the proposed merge with the PR base, or a push with its previous commit.

```bash
uv run watermark documents pii-screen --check
uv run watermark documents review-exceptions --base origin/main
```

The second check reuses unchanged ledger entries within existing scope. For a new or changed eligible entry, including one exposed by a broader rule, it requires a current screen. Baseline and older screens need a targeted rescreen. Unreadable or partially read material needs review of the affected pages. Explicitly withheld sources stay outside this check. A ledger withhold on a newly eligible record must also be reflected in the actual policy.

The check also screens changed tracked text sidecars, added or modified passage rows and existing passages newly brought into scope. These files may be exposed by Git itself. Run the check **before pushing**, even for documents excluded from the site. CI cannot undo a public commit. Review other derivatives and page-sliced exhibits separately.

CI reports category counts. Add `--details` **in a private terminal only** for paths and review IDs. For a confirmed false positive or a visually resolved reading gap, record the following under that document’s ledger row after inspecting the source.

```yaml
override:
  result: publish
  by: "<reviewer>"
  date: "YYYY-MM-DD"
  basis: "<non-sensitive reason>"
  review_id: "<digest printed by --details>"
```

This acknowledges the specific evidence. A change to the source hash, detector version, findings or reading gaps invalidates that acknowledgement. It cannot replace screening, override a policy restriction or dismiss a derived text finding. Correct or exclude unsafe generated text before pushing. For a false alarm in an immutable transcription, address the detector with a synthetic regression test before release. Never edit evidence to make CI pass.

## Record once

Use the existing policy’s supported string entries and accompanying reviewer comments. Record the batch digest or version manifest, reviewer, date, scope, decision, reason and verification result. Keep sensitive exception references in a private register. Use one row per exception, with a page or field, owner and next step. Never copy matched data.

```text
Batch / version manifest
Source and intended surfaces
Clearance reference and redistribution status
New or changed / reused / exceptions
Reviewer and date / decision and basis
Output checks / exception references / owner and next action
```

Measure turnaround from intake to decision, routine records released per batch, and unresolved exceptions by age. Review overdue exceptions separately. Track any confirmed missed sensitive values alongside speed.

See the [publication policy](../../data/site/published-documents.README.md), [document storage workflow](../object-store.md), [passage feed](../passages-feed.md) and [chain of custody](../../CLAUDE.md).
