// A curated subset of the public MCP tools, with examples for the visible fields.
interface PlaygroundTool {
  id: string;
  label: string;
  desc: string;
  fields: {
    name: string;
    label: string;
    placeholder?: string;
    required?: boolean;
    type?: "date" | "number";
  }[];
  example?: Record<string, string>;
}

export const tools: PlaygroundTool[] = [
  {
    id: "search_corpus",
    label: "Search records",
    desc: "Find matching records across sites or narrow your search to a single feed.",
    fields: [
      { name: "query", label: "Search terms", placeholder: "e.g. water discharge permit", required: true },
      { name: "collection", label: "Feed", placeholder: "e.g. timeline" },
      { name: "limit", label: "Result limit", type: "number", placeholder: "10" },
    ],
    example: { query: "water discharge permit", limit: "5" },
  },
  {
    id: "get_timeline",
    label: "Timeline",
    desc: "Find meetings, permits and filings in date order, starting with the earliest.",
    fields: [
      { name: "since", label: "From", type: "date" },
      { name: "until", label: "Through", type: "date" },
      { name: "category", label: "Category", placeholder: "e.g. permit" },
    ],
    example: { since: "2020-01-01" },
  },
  {
    id: "get_entities",
    label: "People & organizations",
    desc: "Look up people, companies and parcels named in a site’s records.",
    fields: [{ name: "type", label: "Entity type", placeholder: "e.g. corporate" }],
    example: { type: "corporate" },
  },
  {
    id: "get_hypotheses",
    label: "Hypotheses",
    desc: "Review the evidence for each explanation of why data centers locate at this site.",
    fields: [],
  },
  {
    id: "get_documents",
    label: "Documents",
    desc: "Browse source files grouped by collection.",
    fields: [{ name: "collection", label: "Collection", placeholder: "e.g. oepa, recorder" }],
    example: { collection: "oepa" },
  },
];
