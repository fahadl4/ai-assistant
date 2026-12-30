import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FileUp, X } from "lucide-react";
import { useRef, useState } from "react";
import { api, session } from "../api";
import { Button, cardClass, ErrorNote, FileName, PageTitle } from "../ui";
import { PERMISSIONS } from "../workarounds";

type Item = {
  id: string;
  file: File;
  state: "waiting" | "uploading" | "ingested" | "failed";
  message?: string;
};

const LABELS: Record<Item["state"], string> = {
  waiting: "Ready to upload",
  uploading: "Uploading…",
  ingested: "Searchable",
  failed: "Failed",
};

const permissionLabel = (key: string) =>
  PERMISSIONS.find((permission) => permission.key === key)?.label ?? key;

export function UploadPage() {
  const queryClient = useQueryClient();
  const picker = useRef<HTMLInputElement>(null);
  const [items, setItems] = useState<Item[]>([]);
  const [busy, setBusy] = useState(false);
  const [dragging, setDragging] = useState(false);

  const [permissionIds, setPermissionIds] = useState<number[]>([]);
  const options = useQuery({ queryKey: ["permission-options"], queryFn: api.permissionOptions });
  // The other permissions are about managing the app, not reading documents.
  const viewOptions = options.data?.filter((p) => p.permission_key.startsWith("view_"));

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
    setItems((current) => current.map((item) => (item.id === id ? { ...item, ...change } : item)));

  // One request per file, so each reports its own status and one failure
  // doesn't affect the others.
  async function uploadAll() {
    const token = session.get();
    setBusy(true);
    for (const item of waiting) {
      if (session.get() !== token) break; // Signed out part-way through.
      update(item.id, { state: "uploading" });
      try {
        const result = await api.upload(item.file, permissionIds);
        if (result.status === "ingested") update(item.id, { state: "ingested" });
        else update(item.id, { state: "failed", message: result.error ?? result.message });
      } catch (error) {
        update(item.id, { state: "failed", message: (error as Error).message });
      }
    }
    setBusy(false);
    void queryClient.invalidateQueries({ queryKey: ["search"] });
  }

  return (
    <>
      <PageTitle title="Upload documents">
        Add Markdown files and choose who can find them.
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
        className={`rounded-xl border-2 border-dashed px-4 py-14 text-center transition-colors ${dragging ? "border-accent bg-tint" : "border-line bg-panel"}`}
      >
        <FileUp className="mx-auto mb-4 size-8 text-accent" strokeWidth={1.5} aria-hidden />
        <p className="mb-4 text-lg font-medium">Drop .md files here</p>
        <Button look="secondary" onClick={() => picker.current?.click()}>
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
          <ul className={`mt-6 divide-y divide-line ${cardClass}`} aria-live="polite">
            {items.map((item) => (
              <li key={item.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3">
                <div className="min-w-0 flex-1">
                  <p className="font-medium">
                    <FileName name={item.file.name} />
                  </p>
                  {item.message && <p className="mt-0.5 pl-5.5 text-sm text-bad">{item.message}</p>}
                </div>
                <span
                  className={`rounded-full px-3 py-1 text-sm ${item.state === "failed" ? "bg-bad-tint text-bad" : item.state === "ingested" ? "bg-tint text-accent" : "text-soft"}`}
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
                    className="rounded-lg p-1.5 text-soft hover:text-ink disabled:opacity-50"
                  >
                    <X className="size-4" aria-hidden />
                  </button>
                )}
              </li>
            ))}
          </ul>
          {waiting.length > 0 && (
            <fieldset disabled={busy} className={`mt-6 px-4 pb-1 ${cardClass}`}>
              <legend className="px-1 font-medium">Who can find these files?</legend>
              <p className="text-sm text-soft">
                People need all of the selected permissions. Your choice applies to every file
                waiting to upload.
              </p>
              {options.isPending && <p className="py-3 text-soft">Loading permissions…</p>}
              {options.isError && <ErrorNote>{options.error.message}</ErrorNote>}
              <div className="divide-y divide-line">
                {viewOptions?.map((option) => (
                  <label
                    key={option.permission_id}
                    className="flex items-center justify-between gap-4 py-3"
                  >
                    {permissionLabel(option.permission_key)}
                    <input
                      type="checkbox"
                      className="size-5 shrink-0 accent-accent"
                      checked={permissionIds.includes(option.permission_id)}
                      onChange={(event) =>
                        setPermissionIds((current) =>
                          event.target.checked
                            ? [...current, option.permission_id]
                            : current.filter((id) => id !== option.permission_id),
                        )
                      }
                    />
                  </label>
                ))}
              </div>
            </fieldset>
          )}
          <Button
            className="mt-4"
            disabled={busy || waiting.length === 0 || permissionIds.length === 0}
            onClick={uploadAll}
          >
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
