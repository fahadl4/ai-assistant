import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react";
import { useId } from "react";

export const inputClass =
  "w-full rounded-md border border-line bg-panel px-3 py-2 text-base text-ink placeholder:text-soft";

export function Button({
  secondary,
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { secondary?: boolean }) {
  const look = secondary
    ? "border border-line bg-panel text-ink hover:border-accent"
    : "bg-accent text-on-accent hover:opacity-90";
  return (
    <button
      type="button"
      {...props}
      className={`rounded-md px-4 py-2 font-medium whitespace-nowrap disabled:opacity-50 ${look} ${className}`}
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
      <label htmlFor={id} className="mb-1 block text-sm font-medium">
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
        <p id={`${id}-hint`} className="mt-1 text-sm text-soft">
          {hint}
        </p>
      )}
    </div>
  );
}

export function ErrorNote({ children }: { children: ReactNode }) {
  return (
    <p role="alert" className="rounded-md bg-bad-tint px-3 py-2 text-sm text-bad">
      {children}
    </p>
  );
}

export function Note({ children }: { children: ReactNode }) {
  return (
    <p role="status" className="rounded-md bg-tint px-3 py-2 text-sm">
      {children}
    </p>
  );
}

export function PageTitle({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <header className="mb-6">
      <h1 className="text-2xl font-semibold tracking-tight text-balance">{title}</h1>
      {children && <p className="mt-1 max-w-prose text-soft">{children}</p>}
    </header>
  );
}
