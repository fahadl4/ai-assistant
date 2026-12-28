import { useEffect, useRef, useState } from "react";
import { Link, NavLink, useNavigate, useParams } from "react-router";
import { Answer } from "../Answer";
import { ApiError } from "../api";
import { useAuth } from "../auth";
import {
  buildThread,
  useConversation,
  useConversations,
  useDeleteConversation,
  useLatestSend,
  useSendMessage,
  useSources,
  useStartConversation,
} from "../chat";
import { Button, ErrorNote, inputClass, PageTitle } from "../ui";

export function ChatPage() {
  const { id: param } = useParams();
  const id = param === undefined ? null : Number(param);

  return (
    <div className="grid gap-8 md:grid-cols-[15rem_minmax(0,1fr)]">
      <div className={id === null ? "order-last md:order-none" : "hidden md:block"}>
        <ConversationList />
      </div>
      <div className="min-w-0">
        {id === null ? <NewChat /> : <Conversation key={id} id={id} />}
      </div>
    </div>
  );
}

function ConversationList() {
  const conversations = useConversations();
  return (
    <nav aria-label="Your chats" className="md:sticky md:top-8">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h2 className="text-lg font-semibold">Your chats</h2>
        <Link to="/chat" className="hidden py-1 text-accent hover:underline md:block">
          New chat
        </Link>
      </div>
      {conversations.isPending && <p className="text-soft">Loading…</p>}
      {conversations.isError && <ErrorNote>{conversations.error.message}</ErrorNote>}
      {conversations.data?.length === 0 && <p className="text-soft">No chats yet.</p>}
      <ul className="space-y-1 md:max-h-[70vh] md:overflow-y-auto">
        {conversations.data?.map((conversation) => (
          <li key={conversation.conversation_id}>
            <NavLink
              to={`/chat/${conversation.conversation_id}`}
              title={conversation.title ?? undefined}
              className={({ isActive }) =>
                `block truncate rounded-md px-3 py-2 ${isActive ? "bg-tint font-medium" : "hover:bg-panel"}`
              }
            >
              {conversation.title || "Untitled chat"}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );
}

function NewChat() {
  const navigate = useNavigate();
  const start = useStartConversation();
  return (
    <>
      <PageTitle title="Ask about company documents">
        Answers come from the documents you have access to. You can ask follow-up questions.
      </PageTitle>
      <Composer
        label="Your question"
        placeholder="How many days of annual leave do I get?"
        busy={start.isPending}
        onSend={(text) =>
          // This callback is skipped if the page has been left in the meantime.
          start.mutate(text, {
            onSuccess: (conversation) => navigate(`/chat/${conversation.conversation_id}`),
          })
        }
      />
      {start.isError && (
        <div className="mt-3">
          <ErrorNote>{start.error.message}</ErrorNote>
        </div>
      )}
    </>
  );
}

function Conversation({ id }: { id: number }) {
  const navigate = useNavigate();
  const conversation = useConversation(id);
  const latest = useLatestSend(id);
  const send = useSendMessage();
  const remove = useDeleteConversation();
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

  if (conversation.isPending) return <p className="text-soft">Loading chat…</p>;
  if (!conversation.data) {
    const missing =
      conversation.error instanceof ApiError && [404, 422].includes(conversation.error.status);
    return (
      <div className="space-y-4">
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
    <>
      <Link to="/chat" className="mb-4 inline-block py-1 text-accent hover:underline md:hidden">
        All chats
      </Link>
      <header className="mb-6 flex items-start justify-between gap-4">
        <h1 className="line-clamp-2 min-w-0 text-xl font-semibold break-words">
          {conversation.data.title || "Untitled chat"}
        </h1>
        <button
          disabled={sending || remove.isPending}
          onClick={() => {
            if (window.confirm("Delete this chat? You won't be able to open it again.")) {
              remove.mutate(id, { onSuccess: () => navigate("/chat") });
            }
          }}
          className="py-1 text-sm whitespace-nowrap text-bad hover:underline disabled:opacity-50"
        >
          Delete chat
        </button>
      </header>
      {remove.isError && <ErrorNote>{remove.error.message}</ErrorNote>}

      <ol className="space-y-6" aria-live="polite" aria-busy={sending}>
        {items.map((item, index) =>
          item.role === "user" ? (
            <li
              key={item.key}
              ref={index === lastQuestionIndex ? lastQuestion : undefined}
              className="ml-auto w-fit max-w-[85%] scroll-mt-4 rounded-lg bg-tint px-4 py-3 break-words whitespace-pre-wrap"
            >
              <span className="sr-only">You asked: </span>
              {item.content}
            </li>
          ) : (
            <li key={item.key} className="rounded-lg border border-line bg-panel p-4">
              <span className="sr-only">Answer: </span>
              {item.content.trim() ? (
                <Answer text={item.content} />
              ) : (
                <p className="text-soft">The answer came back empty. Try asking again.</p>
              )}
              {item.id !== null && <Sources messageId={item.id} />}
            </li>
          ),
        )}
        {unanswered && sending && <li className="text-soft">Writing an answer…</li>}
        {unanswered && !sending && (
          <li className="space-y-3">
            <ErrorNote>This question didn't get an answer.</ErrorNote>
            <Button secondary onClick={() => send(id, lastItem.content)}>
              Try again
            </Button>
          </li>
        )}
      </ol>

      <div className="sticky bottom-0 mt-6 bg-page py-4">
        <Composer
          label="Your message"
          placeholder="Ask a follow-up question"
          busy={sending}
          clearOnSend
          onSend={(text) => send(id, text)}
        />
        <p className="mt-2 text-sm text-soft">
          Answers are written by AI. Check the documents before relying on them.
        </p>
      </div>
    </>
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
    <p className="mt-3 text-sm break-words text-soft">Documents checked: {sources.join(", ")}</p>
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
      className="flex items-end gap-2"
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
        rows={2}
        autoFocus
        className={`${inputClass} max-h-48 resize-none [field-sizing:content]`}
      />
      <Button type="submit" disabled={busy || !text.trim()}>
        Send
      </Button>
    </form>
  );
}
