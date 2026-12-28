import { useMutation } from "@tanstack/react-query";
import { Link, Navigate, useLocation } from "react-router";
import { useAuth } from "../auth";
import { Button, ErrorNote, Field, Note, PageTitle } from "../ui";

export function LoginPage() {
  const { status, expired, signIn } = useAuth();
  const state = useLocation().state as { from?: string; notice?: string } | null;
  const login = useMutation({
    mutationFn: (form: FormData) =>
      signIn(String(form.get("email")).trim(), String(form.get("password"))),
  });

  if (status !== "signed-out") return <Navigate to={state?.from ?? "/"} replace />;

  return (
    <main className="mx-auto max-w-sm px-4 py-16">
      <PageTitle title="Sign in">Ask questions about your company's documents.</PageTitle>
      <form
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          login.mutate(new FormData(event.currentTarget));
        }}
      >
        {state?.notice && <Note>{state.notice}</Note>}
        {expired && !login.isError && <Note>Your session ended. Sign in again.</Note>}
        <Field label="Email" name="email" type="email" autoComplete="username" />
        <Field label="Password" name="password" type="password" autoComplete="current-password" />
        {login.isError && <ErrorNote>{login.error.message}</ErrorNote>}
        <Button type="submit" disabled={login.isPending} className="w-full">
          {login.isPending ? "Signing in…" : "Sign in"}
        </Button>
      </form>
      <p className="mt-6 text-sm text-soft">
        New installation?{" "}
        <Link to="/setup" className="text-accent underline">
          Create the first admin
        </Link>
      </p>
    </main>
  );
}
