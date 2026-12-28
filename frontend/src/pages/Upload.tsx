import { useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";
import { api, session } from "../api";
import { Button, PageTitle } from "../ui";

type Item = {
  id: string;
  file: File;
  state: "waiting" | "uploading" | "ingested" | "saved" | "failed";
  message?: string;
};

const LABELS: Record<Item["state"], string> = {
  waiting: "Ready to upload",
  uploading: "Uploading…",
  ingested: "Searchable",
  saved: "Saved, not searchable",
  failed: "Failed",
};

export function UploadPage() {
  const queryClient = useQueryClient();
  const picker = useRef<HTMLInputElement>(null);
  const [items, setItems] = useState<Item[]>([]);
  const [busy, setBusy] = useState(false);
  const [dragging, setDragging] = useState(false);

  const waiting = items.filter((item) => item.state === "waiting");

  function add(files: File[]) {
    setItems((current) => [
      ...current,
      ...files.map((file): Item => {
        const supported = file.name.toLowerCase().endsWith(".md");
        return {
          id: crypto.getRandomValues(new Uint32Array(2)).join("-"),
          file,
          state: supported ? "waiting" : "failed",
          message: supported ? undefined : "Only Markdown (.md) files can be searched for now.",
        };
      }),
    ]);
  }

  const update = (id: string, change: Partial<Item>) =>
    setItems((current) =>
      current.map((item) => (item.id === id ? { ...item, ...change } : item)),
    );

  // One request per file, so each reports its own status and one failure
  // doesn't affect the others.
  async function uploadAll() {
    const token = session.get();
    setBusy(true);
    for (const item of waiting) {
      if (session.get() !== token) break; // Signed out part-way through.
      update(item.id, { state: "uploading" });
      try {
        const result = await api.upload(item.file);
        if (result.status === "ingested") update(item.id, { state: "ingested" });
        else if (result.status === "failed")
          update(item.id, { state: "failed", message: result.error });
        else update(item.id, { state: "saved" });
      } catch (error) {
        update(item.id, { state: "failed", message: (error as Error).message });
      }
    }
    setBusy(false);
    void queryClient.invalidateQueries({ queryKey: ["search"] });
    void queryClient.invalidateQueries({ queryKey: ["ask"] });
  }

  return (
    <>
      <PageTitle title="Upload documents">
        Add Markdown files to search. For now, only the super admin can find uploaded documents.
      </PageTitle>

      <div
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          add([...event.dataTransfer.files]);
        }}
        className={`rounded-lg border-2 border-dashed px-4 py-10 text-center ${dragging ? "border-accent bg-tint" : "border-line bg-panel"}`}
      >
        <p className="mb-3">Drop .md files here</p>
        <Button secondary onClick={() => picker.current?.click()}>
          Choose files
        </Button>
        <input
          ref={picker}
          type="file"
          accept=".md"
          multiple
          hidden
          onChange={(event) => {
            add([...(event.target.files ?? [])]);
            event.target.value = "";
          }}
        />
      </div>

      {items.length > 0 && (
        <>
          <ul className="mt-6 divide-y divide-line rounded-lg border border-line bg-panel" aria-live="polite">
            {items.map((item) => (
              <li key={item.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3">
                <div className="min-w-0 flex-1">
                  <p className="font-medium break-all">{item.file.name}</p>
                  {item.message && <p className="text-sm text-bad">{item.message}</p>}
                </div>
                <span
                  className={`text-sm ${item.state === "failed" ? "text-bad" : item.state === "ingested" ? "text-accent" : "text-soft"}`}
                >
                  {LABELS[item.state]}
                </span>
                {item.state !== "uploading" && (
                  <button
                    aria-label={`Remove ${item.file.name} from this list`}
                    onClick={() =>
                      setItems((current) => current.filter((other) => other.id !== item.id))
                    }
                    disabled={busy}
                    className="text-sm text-soft hover:text-ink disabled:opacity-50"
                  >
                    Clear
                  </button>
                )}
              </li>
            ))}
          </ul>
          <Button className="mt-4" disabled={busy || waiting.length === 0} onClick={uploadAll}>
            {busy
              ? "Uploading…"
              : waiting.length === 0
                ? "Upload"
                : `Upload ${waiting.length} ${waiting.length === 1 ? "file" : "files"}`}
          </Button>
        </>
      )}
    </>
  );
}
