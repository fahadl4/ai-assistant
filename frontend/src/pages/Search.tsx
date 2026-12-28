import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router";
import { api, type SearchResult } from "../api";
import { useAuth } from "../auth";
import { MarkdownText } from "../MarkdownText";
import { Button, cardClass, ErrorNote, FileName, inputClass, PageTitle } from "../ui";

export function SearchPage() {
  const { isSuperAdmin } = useAuth();
  const [params, setParams] = useSearchParams();
  const query = params.get("q")?.trim() ?? "";

  const search = useQuery({
    queryKey: ["search", query],
    enabled: query !== "",
    staleTime: 60_000,
    queryFn: ({ signal }) => api.search(query, signal),
  });

  return (
    <>
      <PageTitle title="Search documents">
        Finds passages in uploaded documents, by meaning and by keyword.
      </PageTitle>
      <form
        role="search"
        className="flex gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          const next = String(new FormData(event.currentTarget).get("q")).trim();
          if (!next) return;
          if (next === query) void search.refetch();
          else setParams({ q: next });
        }}
      >
        <div className="relative min-w-0 flex-1">
          <Search
            className="pointer-events-none absolute top-1/2 left-3.5 size-5 -translate-y-1/2 text-soft"
            aria-hidden
          />
          <input
            key={query}
            name="q"
            type="search"
            aria-label="Search documents"
            placeholder="Try a topic, such as parental leave"
            defaultValue={query}
            maxLength={2000}
            autoFocus
            className={`${inputClass} pl-11`}
          />
        </div>
        <Button type="submit" disabled={search.isFetching}>
          Search
        </Button>
      </form>

      <div className="mt-8" aria-live="polite">
        {search.isFetching && <p className="text-soft">Searching…</p>}
        {!search.isFetching && search.isError && <ErrorNote>{search.error.message}</ErrorNote>}
        {!search.isFetching && search.data && (
          <>
            {search.data.results.length === 0 ? (
              <div className="max-w-prose">
                <p className="font-medium">No passages found.</p>
                <p className="mt-1 text-soft">
                  {isSuperAdmin
                    ? "No searchable documents have been uploaded yet."
                    : "You only see documents shared with your permissions. Newly uploaded documents aren't shared with anyone yet, so only the super admin can find them."}
                </p>
              </div>
            ) : (
              <>
                <p className="mb-3 text-sm text-soft">
                  Closest passages first. Lower results may be only loosely related.
                </p>
                <ol className="space-y-4">
                  {search.data.results.map((result) => (
                    <ResultCard key={result.chunk_id} result={result} />
                  ))}
                </ol>
              </>
            )}
          </>
        )}
      </div>
    </>
  );
}

function matchType(result: SearchResult) {
  const meaning = result.cosine_similarity !== null;
  const keyword = result.keyword_score !== null;
  if (meaning && keyword) return "Matched by meaning and keyword";
  return meaning ? "Matched by meaning" : "Matched by keyword";
}

const score = (value: number | null) => (value === null ? "Not matched" : value.toFixed(4));

function ResultCard({ result }: { result: SearchResult }) {
  const isLong = result.word_count > 60;
  const [collapsed, setCollapsed] = useState(isLong);
  return (
    <li className={`${cardClass} p-5`}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-4">
        <h2 className="min-w-0 font-semibold">
          <FileName name={result.filename} />
        </h2>
        <p className="text-sm text-soft">{matchType(result)}</p>
      </div>
      <div className={`relative mt-3 ${collapsed ? "max-h-52 overflow-hidden" : ""}`}>
        <MarkdownText text={result.content} />
        {collapsed && (
          <div className="absolute inset-x-0 bottom-0 h-16 bg-linear-to-t from-panel to-transparent" />
        )}
      </div>
      {isLong && (
        <button
          onClick={() => setCollapsed(!collapsed)}
          aria-expanded={!collapsed}
          className="mt-2 py-1 text-sm font-medium text-accent hover:underline"
        >
          {collapsed ? "Show full passage" : "Show less"}
        </button>
      )}
      <details className="mt-3 text-sm text-soft">
        <summary className="w-fit cursor-pointer">Details</summary>
        <dl className="mt-2 grid w-fit grid-cols-[auto_auto] gap-x-6 gap-y-1 tabular-nums">
          <dt>Meaning similarity</dt>
          <dd>{score(result.cosine_similarity)}</dd>
          <dt>Keyword score</dt>
          <dd>{score(result.keyword_score)}</dd>
          <dt>Combined score</dt>
          <dd>{score(result.rrf_score)}</dd>
          <dt>Document ID</dt>
          <dd>{result.document_id}</dd>
          <dt>Passage</dt>
          <dd>
            {result.chunk_index + 1} ({result.word_count} words)
          </dd>
        </dl>
      </details>
    </li>
  );
}
