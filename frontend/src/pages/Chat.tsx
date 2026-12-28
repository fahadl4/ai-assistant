import { ArrowUp, FileText, Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { ApiError } from "../api";
import { useAuth } from "../auth";
import {
  buildThread,
  useConversation,
  useDeleteConversation,
  useLatestSend,
  useSendMessage,
  useSources,
  useStartConversation,
} from "../chat";
import { MarkdownText } from "../MarkdownText";
import { Button, ErrorNote, Modal } from "../ui";

const EXAMPLES = [
  "How much annual leave do I get?",
  "How do I claim travel expenses?",
  "What are the rules for working remotely?",
];

// Fills the screen, less the top bar on phones.
const frameClass =
  "mx-auto flex min-h-[calc(100dvh-3.5rem)] max-w-3xl flex-col px-4 md:min-h-dvh md:px-8";

export function ChatPage() {
  const { id } = useParams();
  return id === undefined ? <NewChat /> : <Conversation key={id} id={Number(id)} />;
}

function NewChat() {
  const navigate = useNavigate();
  const start = useStartConversation();

  const ask = (text: string) =>
    // This callback is skipped if the page has been left in the meantime.
    start.mutate(text, {
      onSuccess: (conversation) => navigate(`/chat/${conversation.conversation_id}`),
    });

  return (
    <div className={`${frameClass} justify-center py-10`}>
      <h1 className="text-3xl font-semibold tracking-tight text-balance md:text-4xl">
        What would you like to know?
      </h1>
      <p className="mt-3 mb-8 text-soft">
        Answers come from the company documents you have access to.
      </p>
      <Composer
        label="Your question"
        placeholder="Ask about a policy, benefit or procedure"
        busy={start.isPending}
        onSend={ask}
      />
      {start.isError && (
        <div className="mt-3">
          <ErrorNote>{start.error.message}</ErrorNote>
        </div>
      )}
      <ul aria-label="Example questions" className="mt-4 flex flex-wrap gap-2">
        {EXAMPLES.map((example) => (
          <li key={example}>
            <button
              disabled={start.isPending}
              onClick={() => ask(example)}
              className="rounded-full border border-line px-4 py-2 text-left text-sm text-soft transition-colors hover:border-accent hover:text-ink"
            >
              {example}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Conversation({ id }: { id: number }) {
  const navigate = useNavigate();
  const conversation = useConversation(id);
  const latest = useLatestSend(id);
  const send = useSendMessage();
  const remove = useDeleteConversation();
  const [confirming, setConfirming] = useState(false);
  const lastQuestion = useRef<HTMLLIElement>(null);

  const items = buildThread(conversation.data?.messages ?? [], latest);
  const lastItem = items.at(-1);
  const lastQuestionIndex = items.findLastIndex((item) => item.role === "user");
  const unanswered = lastItem?.role === "user";
  const sending = latest?.status === "pending";

  // Keep the latest question in view, so its answer is read from the start.
  useEffect(() => {
    lastQuestion.current?.scrollIntoView({ block: "start" });
  }, [items.length]);

  if (conversation.isPending) {
    return <p className={`${frameClass} py-10 text-soft`}>Loading chat…</p>;
  }
  if (!conversation.data) {
    const missing =
      conversation.error instanceof ApiError && [404, 422].includes(conversation.error.status);
    return (
      <div className={`${frameClass} gap-4 py-10`}>
        <ErrorNote>
          {missing ? "This chat doesn't exist or was deleted." : conversation.error?.message}
        </ErrorNote>
        <Link to="/chat" className="text-accent underline">
          Start a new chat
        </Link>
      </div>
    );
  }

  return (
    <div className={frameClass}>
      <header className="mb-4 flex h-16 shrink-0 items-center justify-between gap-4 border-b border-line bg-page md:sticky md:top-0">
        <h1 className="truncate font-semibold">{conversation.data.title || "Untitled chat"}</h1>
        <button
          disabled={sending || remove.isPending}
          onClick={() => setConfirming(true)}
          aria-label="Delete chat"
          title="Delete chat"
          className="rounded-lg p-2 text-soft hover:text-bad disabled:opacity-50"
        >
          <Trash2 className="size-4" aria-hidden />
        </button>
      </header>
      <Modal
        open={confirming}
        onClose={() => setConfirming(false)}
        label="Delete this chat?"
        className="m-auto w-[calc(100%-2rem)] max-w-sm rounded-xl bg-panel"
      >
        <div className="p-6">
          <h2 className="text-lg font-semibold">Delete this chat?</h2>
          <p className="mt-2 text-soft">You won't be able to open it again.</p>
          <div className="mt-6 flex justify-end gap-2">
            <Button look="secondary" onClick={() => setConfirming(false)}>
              Cancel
            </Button>
            <Button
              look="danger"
              onClick={() => {
                setConfirming(false);
                remove.mutate(id, { onSuccess: () => navigate("/chat") });
              }}
            >
              Delete
            </Button>
          </div>
        </div>
      </Modal>
      {remove.isError && <ErrorNote>{remove.error.message}</ErrorNote>}

      <ol className="flex-1 space-y-8 pt-4" aria-live="polite" aria-busy={sending}>
        {items.map((item, index) =>
          item.role === "user" ? (
            <li
              key={item.key}
              ref={index === lastQuestionIndex ? lastQuestion : undefined}
              className="ml-auto w-fit max-w-[85%] scroll-mt-20 rounded-2xl rounded-br-md bg-tint px-4 py-3 break-words whitespace-pre-wrap"
            >
              <span className="sr-only">You asked: </span>
              {item.content}
            </li>
          ) : (
            <li key={item.key}>
              <span className="sr-only">Answer: </span>
              {item.content.trim() ? (
                <MarkdownText text={item.content} />
              ) : (
                <p className="text-soft">The answer came back empty. Try asking again.</p>
              )}
              {item.id !== null && <Sources messageId={item.id} />}
            </li>
          ),
        )}
        {unanswered && sending && (
          <li className="flex items-center gap-3 text-soft">
            <span aria-hidden className="typing flex gap-1">
              <span className="size-2 rounded-full bg-accent" />
              <span className="size-2 rounded-full bg-accent" />
              <span className="size-2 rounded-full bg-accent" />
            </span>
            Writing an answer…
          </li>
        )}
        {unanswered && !sending && (
          <li className="space-y-3">
            <ErrorNote>This question didn't get an answer.</ErrorNote>
            <Button look="secondary" onClick={() => send(id, lastItem.content)}>
              Try again
            </Button>
          </li>
        )}
      </ol>

      <div className="sticky bottom-0 mt-8 bg-page pb-4">
        <Composer
          label="Your message"
          placeholder="Ask a follow-up question"
          busy={sending}
          clearOnSend
          onSend={(text) => send(id, text)}
        />
        <p className="mt-2 text-center text-sm text-soft">
          Answers are written by AI. Check the documents before relying on them.
        </p>
      </div>
    </div>
  );
}

function Sources({ messageId }: { messageId: number }) {
  const { isSuperAdmin } = useAuth();
  const sources = useSources(messageId);
  if (!sources) return null;
  if (sources.length === 0) {
    return (
      <p className="mt-3 text-sm text-soft">
        {isSuperAdmin
          ? "No searchable documents have been uploaded yet."
          : "No documents are shared with you yet. Ask an administrator for access."}
      </p>
    );
  }
  return (
    <div className="mt-4 text-sm text-soft">
      <p className="mb-2">Documents checked</p>
      <ul className="flex flex-wrap gap-2">
        {sources.map((source) => (
          <li
            key={source}
            className="flex min-w-0 items-center gap-1.5 rounded-md border border-line px-2 py-1"
          >
            <FileText className="size-3.5 shrink-0 text-accent" aria-hidden />
            <span className="break-all">{source}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Composer({
  label,
  placeholder,
  busy,
  clearOnSend,
  onSend,
}: {
  label: string;
  placeholder: string;
  busy: boolean;
  clearOnSend?: boolean;
  onSend: (text: string) => void;
}) {
  const [text, setText] = useState("");

  function submit() {
    const trimmed = text.trim();
    if (!trimmed || busy) return;
    onSend(trimmed);
    if (clearOnSend) setText("");
  }

  return (
    <form
      className="flex items-end gap-2 rounded-2xl border border-line bg-panel p-2 shadow-sm focus-within:border-accent"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <textarea
        aria-label={label}
        placeholder={placeholder}
        value={text}
        onChange={(event) => setText(event.target.value)}
        onKeyDown={(event) => {
          // Enter also confirms text in some input methods, which must not send.
          if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault();
            submit();
          }
        }}
        maxLength={2000}
        rows={1}
        autoFocus
        className="max-h-48 min-h-10 w-full resize-none bg-transparent px-3 py-2 outline-none [field-sizing:content] placeholder:text-soft"
      />
      <button
        type="submit"
        aria-label="Send"
        disabled={busy || !text.trim()}
        className="grid size-10 shrink-0 place-items-center rounded-xl bg-accent text-on-accent transition-opacity disabled:opacity-40"
      >
        <ArrowUp className="size-5" aria-hidden />
      </button>
    </form>
  );
}
