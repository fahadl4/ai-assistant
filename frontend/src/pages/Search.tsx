import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router";
import { api, type SearchResult } from "../api";
import { useAuth } from "../auth";
import { Button, ErrorNote, inputClass, PageTitle } from "../ui";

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
        <input
          key={query}
          name="q"
          type="search"
          aria-label="Search documents"
          placeholder="How many days of annual leave do I get?"
          defaultValue={query}
          maxLength={2000}
          autoFocus
          className={inputClass}
        />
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
  return (
    <li className="rounded-lg border border-line bg-panel p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4">
        <h2 className="font-semibold break-all">{result.filename}</h2>
        <p className="text-sm text-soft">{matchType(result)}</p>
      </div>
      <p className="mt-2 max-w-prose leading-relaxed break-words whitespace-pre-wrap">
        {result.content}
      </p>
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
