import { CircleAlert, CircleCheck, FileText } from "lucide-react";
import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react";
import { useEffect, useId, useRef } from "react";

export const inputClass =
  "w-full rounded-lg border border-line bg-panel px-3 py-2.5 text-base text-ink placeholder:text-soft";

export const cardClass = "rounded-xl border border-line bg-panel";

export function Button({
  look = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { look?: "primary" | "secondary" | "danger" }) {
  const looks = {
    primary: "bg-accent text-on-accent hover:opacity-90",
    secondary: "border border-line bg-panel text-ink hover:border-accent",
    danger: "bg-bad text-page hover:opacity-90",
  };
  return (
    <button
      type="button"
      {...props}
      className={`inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2.5 font-medium whitespace-nowrap transition-colors disabled:opacity-50 ${looks[look]} ${className}`}
    />
  );
}

export function Field({
  label,
  hint,
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string }) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">
        {label}
      </label>
      <input
        id={id}
        aria-describedby={hint ? `${id}-hint` : undefined}
        required
        {...props}
        className={inputClass}
      />
      {hint && (
        <p id={`${id}-hint`} className="mt-1.5 text-sm text-soft">
          {hint}
        </p>
      )}
    </div>
  );
}

export function ErrorNote({ children }: { children: ReactNode }) {
  return (
    <div role="alert" className="flex gap-2.5 rounded-lg bg-bad-tint px-3 py-2.5 text-sm text-bad">
      <CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
      <p className="min-w-0">{children}</p>
    </div>
  );
}

export function Note({ children }: { children: ReactNode }) {
  return (
    <div role="status" className="flex gap-2.5 rounded-lg bg-tint px-3 py-2.5 text-sm">
      <CircleCheck className="mt-0.5 size-4 shrink-0 text-accent" aria-hidden />
      <p className="min-w-0">{children}</p>
    </div>
  );
}

export function PageTitle({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <header className="mb-8">
      <h1 className="text-3xl font-semibold tracking-tight text-balance">{title}</h1>
      {children && <p className="mt-2 max-w-prose text-soft">{children}</p>}
    </header>
  );
}

export function FileName({ name }: { name: string }) {
  return (
    <span className="inline-flex min-w-0 items-center gap-1.5">
      <FileText className="size-4 shrink-0 text-accent" aria-hidden />
      <span className="min-w-0 break-all">{name}</span>
    </span>
  );
}

export function Avatar({ name, className = "" }: { name: string; className?: string }) {
  const words = name.trim().split(/\s+/);
  const initials = [words[0], words.length > 1 ? words.at(-1) : ""]
    .map((w) => w?.[0] ?? "")
    .join("");
  return (
    <span
      aria-hidden
      className={`grid size-9 shrink-0 place-items-center rounded-full text-sm font-semibold uppercase ${className || "bg-tint text-accent"}`}
    >
      {initials}
    </span>
  );
}

export function Modal({
  open,
  onClose,
  label,
  className,
  children,
}: {
  open: boolean;
  onClose: () => void;
  label: string;
  className: string;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (open && !ref.current?.open) ref.current?.showModal();
    if (!open) ref.current?.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      aria-label={label}
      onClose={onClose}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
      className={`text-ink backdrop:bg-black/50 ${className}`}
    >
      {open && children}
    </dialog>
  );
}
