import { hasFeed } from "@watermark/core/bundle";

// The entity directory and graph span the network. Other collections depend on the bundle.
export const wikiDirectory = [
  {
    id: "entities",
    title: "Entities",
    href: "/wiki/entities/",
    description: "Look up a party by name or place, then follow its roles, relationships and sources.",
  },
  {
    id: "graph",
    title: "Entity graph",
    href: "/wiki/graph/",
    description: "Explore connections between parties or download the graph for analysis.",
  },
  {
    id: "concepts",
    title: "Concepts",
    href: "/wiki/concepts/",
    description: "Find definitions and see where each term appears in the record.",
  },
  {
    id: "hypotheses",
    title: "Hypotheses",
    href: "/wiki/hypotheses/",
    description: "Compare possible explanations for the data center boom with the evidence from each site.",
  },
  {
    id: "open-questions",
    title: "Open questions",
    href: "/wiki/open-questions/",
    description: "Follow unresolved questions back to the evidence that raised them.",
  },
  {
    id: "corpus-index",
    title: "Corpus map",
    href: "/wiki/corpus/",
    description: "Browse the full index by type, connections and source date.",
  },
  {
    id: "candidates",
    title: "Cloud-consumer candidates",
    href: "/wiki/candidates/",
    description:
      "See which operations have workloads suited to cloud computing. A match alone cannot establish a customer relationship.",
  },
  {
    id: "lei",
    title: "Legal entity identifiers",
    href: "/wiki/lei/",
    description: "Check registered names, jurisdictions and parent companies in the GLEIF register.",
  },
  {
    id: "defense-contractors",
    title: "Defense contractors",
    href: "/wiki/defense-contractors/",
    description:
      "Review potential matches between major contractors, local parties and parcels. Matches need verification.",
  },
].filter(({ id }) => ["entities", "graph", "concepts"].includes(id) || hasFeed(id));
