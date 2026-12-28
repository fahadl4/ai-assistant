import { useQuery } from "@tanstack/react-query";
import Markdown from "react-markdown";
import { useSearchParams } from "react-router";
import remarkGfm from "remark-gfm";
import { api, type SearchResult } from "../api";
import { useAuth } from "../auth";
import { Button, ErrorNote, inputClass, PageTitle } from "../ui";

export function AskPage() {
  const { isSuperAdmin } = useAuth();
  const [params, setParams] = useSearchParams();
  const question = params.get("q")?.trim() ?? "";

  // Both run at once, so passages can be read while the answer is being written.
  const passages = useQuery({
    queryKey: ["search", question],
    enabled: question !== "",
    staleTime: 60_000,
    queryFn: ({ signal }) => api.search(question, signal),
  });
  const answer = useQuery({
    queryKey: ["ask", question],
    enabled: question !== "",
    // Each answer is a paid model call, so keep it when returning to the page.
    staleTime: 10 * 60_000,
    gcTime: 10 * 60_000,
    queryFn: ({ signal }) => api.ask(question, signal),
  });

  const nothingFound = !passages.isFetching && passages.data?.results.length === 0;

  return (
    <>
      <PageTitle title="Ask about company documents">
        Each question is answered on its own, so include the details that matter.
      </PageTitle>
      <form
        className="flex gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          const next = String(new FormData(event.currentTarget).get("q")).trim();
          if (!next) return;
          if (next !== question) {
            setParams({ q: next });
          } else if (!answer.isFetching && !passages.isFetching) {
            void passages.refetch();
            void answer.refetch();
          }
        }}
      >
        <input
          key={question}
          name="q"
          type="text"
          aria-label="Your question"
          placeholder="How many days of annual leave do I get?"
          defaultValue={question}
          maxLength={2000}
          autoComplete="off"
          autoFocus
          className={inputClass}
        />
        <Button type="submit">Ask</Button>
      </form>

      {question && nothingFound && (
        <div className="mt-8 max-w-prose" role="status">
          <p className="font-medium">No documents to answer from.</p>
          <p className="mt-1 text-soft">
            {isSuperAdmin
              ? "No searchable documents have been uploaded yet."
              : "You only see documents shared with your permissions. Newly uploaded documents aren't shared with anyone yet, so only the super admin can find them."}
          </p>
        </div>
      )}

      {question && !nothingFound && (
        <>
          <section className="mt-8" aria-live="polite" aria-busy={answer.isFetching}>
            <h2 className="mb-3 text-lg font-semibold">Answer</h2>
            {answer.isFetching ? (
              <p className="text-soft">Writing an answer…</p>
            ) : answer.data?.answer.trim() && !answer.isError ? (
              <div className="rounded-lg bg-tint p-4">
                <Answer text={answer.data.answer} />
                <p className="mt-4 text-sm text-soft">
                  Written by AI from the passages below. Check them before relying on it.
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                <ErrorNote>
                  Couldn't write an answer. Any passages found are still listed below.
                </ErrorNote>
                <Button secondary onClick={() => void answer.refetch()}>
                  Try again
                </Button>
              </div>
            )}
          </section>

          <section className="mt-8">
            <h2 className="text-lg font-semibold">Passages</h2>
            {passages.isFetching ? (
              <p className="mt-3 text-soft">Searching…</p>
            ) : passages.isError ? (
              <div className="mt-3">
                <ErrorNote>{passages.error.message}</ErrorNote>
              </div>
            ) : (
              <>
                <p className="mb-3 text-sm text-soft">
                  Closest passages first. Lower results may be only loosely related.
                </p>
                <ol className="space-y-4">
                  {passages.data?.results.map((result) => (
                    <ResultCard key={result.chunk_id} result={result} />
                  ))}
                </ol>
              </>
            )}
          </section>
        </>
      )}
    </>
  );
}

// Links and images are dropped: text inside a document can influence the model,
// and an image URL would be requested as soon as the answer appears.
function Answer({ text }: { text: string }) {
  return (
    <div className="answer max-w-prose">
      <Markdown
        remarkPlugins={[remarkGfm]}
        disallowedElements={["a", "img"]}
        unwrapDisallowed
      >
        {text}
      </Markdown>
    </div>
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
        <h3 className="font-semibold break-all">{result.filename}</h3>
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
