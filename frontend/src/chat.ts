import {
  useMutation,
  useMutationState,
  useQuery,
  useQueryClient,
  type QueryClient,
} from "@tanstack/react-query";
import { api, type ConversationDetail, type Message } from "./api";

const listKey = ["conversations"];
const detailKey = (id: number) => ["conversation", id];
const sourcesKey = (messageId: number) => ["sources", messageId];
const sendKey = ["send-message"];

type Send = {
  conversationId: number;
  content: string;
  // Last message known when sending, to recognise this question once it's saved.
  afterId: number;
};

export const useConversations = () =>
  useQuery({ queryKey: listKey, queryFn: api.conversations });

export const useConversation = (id: number | null) =>
  useQuery({
    queryKey: detailKey(id ?? 0),
    enabled: id !== null,
    queryFn: ({ signal }) => api.conversation(id!, signal),
  });

// The API returns sources with a new answer but doesn't store them, so they are
// only known until the page is reloaded.
export const useSources = (messageId: number) =>
  useQuery<string[]>({
    queryKey: sourcesKey(messageId),
    enabled: false,
    gcTime: Infinity,
    queryFn: () => [],
  }).data;

const lastId = (messages: Message[] = []) => messages.at(-1)?.message_id ?? 0;

export function useSendMessage() {
  const queryClient = useQueryClient();
  const send = useMutation({
    mutationKey: sendKey,
    mutationFn: ({ conversationId, content }: Send) => api.sendMessage(conversationId, content),
    onSuccess: async (reply, { conversationId }) => {
      queryClient.setQueryDefaults(["sources"], { gcTime: Infinity });
      queryClient.setQueryData(sourcesKey(reply.assistant_message.message_id), reply.sources);
      await queryClient.cancelQueries({ queryKey: detailKey(conversationId) });
      addMessages(queryClient, conversationId, [reply.user_message, reply.assistant_message]);
    },
    // A failed send may still have saved the question, so reload either way.
    onSettled: (_reply, _error, { conversationId }) => {
      void queryClient.invalidateQueries({ queryKey: detailKey(conversationId) });
      void queryClient.invalidateQueries({ queryKey: listKey });
    },
  });

  return (conversationId: number, content: string) => {
    const known = queryClient.getQueryData<ConversationDetail>(detailKey(conversationId));
    send.mutate({ conversationId, content, afterId: lastId(known?.messages) });
  };
}

function addMessages(queryClient: QueryClient, id: number, added: Message[]) {
  queryClient.setQueryData<ConversationDetail>(detailKey(id), (current) => {
    if (!current) return current;
    const byId = new Map([...current.messages, ...added].map((m) => [m.message_id, m]));
    return {
      ...current,
      messages: [...byId.values()].sort((a, b) => a.message_id - b.message_id),
    };
  });
}

export function useStartConversation() {
  const queryClient = useQueryClient();
  const send = useSendMessage();
  return useMutation({
    mutationFn: (question: string) => api.createConversation(question),
    onSuccess: (conversation, question) => {
      queryClient.setQueryData<ConversationDetail>(detailKey(conversation.conversation_id), {
        ...conversation,
        messages: [],
      });
      void queryClient.invalidateQueries({ queryKey: listKey });
      send(conversation.conversation_id, question);
    },
  });
}

export function useDeleteConversation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: api.deleteConversation,
    onSuccess: (_result, id) => {
      queryClient.removeQueries({ queryKey: detailKey(id) });
      return queryClient.invalidateQueries({ queryKey: listKey });
    },
  });
}

// Read from the mutation cache rather than component state, so a question still
// being answered is shown after visiting another page.
export function useLatestSend(conversationId: number | null) {
  return useMutationState({
    filters: { mutationKey: sendKey },
    select: ({ state }) => ({ ...(state.variables as Send), status: state.status }),
  }).findLast((send) => send.conversationId === conversationId);
}

export type ThreadItem = { key: string; id: number | null; role: Message["role"]; content: string };

export function buildThread(
  messages: Message[],
  send: ReturnType<typeof useLatestSend>,
): ThreadItem[] {
  const items: ThreadItem[] = messages.map((m) => ({
    key: String(m.message_id),
    id: m.message_id,
    role: m.role,
    content: m.content,
  }));

  if (send && send.status !== "success") {
    const saved = messages.some(
      (m) => m.role === "user" && m.message_id > send.afterId && m.content === send.content,
    );
    if (!saved) items.push({ key: "unsaved", id: null, role: "user", content: send.content });
  }

  // The API saves a question before answering it, so retrying a failed one saves
  // it again. Show such repeats once.
  return items.filter((item, i) => {
    const next = items[i + 1];
    return !(item.role === "user" && next?.role === "user" && next.content === item.content);
  });
}
