import { useMutation } from "@tanstack/react-query";
import { Link, Navigate, useNavigate } from "react-router";
import { api, ApiError } from "../api";
import { useAuth } from "../auth";
import { Button, ErrorNote, Field, PageTitle } from "../ui";

export function SetupPage() {
  const { status, signIn } = useAuth();
  const navigate = useNavigate();

  const setup = useMutation({
    mutationFn: async (form: FormData) => {
      const text = (name: string) => String(form.get(name));
      const user_email = text("email").trim();
      const password = text("password");
      await api.setupAdmin({
        user_name: text("name").trim(),
        user_email,
        password,
        setup_secret: text("secret"),
      });
      // The account exists now, so a failed sign-in must not look like failed setup.
      await signIn(user_email, password).catch(() =>
        navigate("/login", { state: { notice: "Admin created. Sign in to continue." } }),
      );
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 409) {
        navigate("/login", {
          state: { notice: "Setup is already complete. Sign in with your account." },
        });
      }
    },
  });

  if (status !== "signed-out") return <Navigate to="/" replace />;

  return (
    <main className="mx-auto max-w-sm px-4 py-16">
      <PageTitle title="Create the first admin">
        This works once, before any other account exists.
      </PageTitle>
      <form
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          setup.mutate(new FormData(event.currentTarget));
        }}
      >
        <Field label="Name" name="name" maxLength={100} autoComplete="name" />
        <Field label="Email" name="email" type="email" maxLength={255} autoComplete="username" />
        <Field
          label="Password"
          name="password"
          type="password"
          minLength={8}
          autoComplete="new-password"
          hint="At least 8 characters."
        />
        <Field
          label="Setup secret"
          name="secret"
          type="password"
          autoComplete="off"
          hint="INITIAL_ADMIN_SETUP_SECRET from the server's .env file."
        />
        {setup.isError && <ErrorNote>{setup.error.message}</ErrorNote>}
        <Button type="submit" disabled={setup.isPending} className="w-full">
          {setup.isPending ? "Creating admin…" : "Create admin"}
        </Button>
      </form>
      <p className="mt-6 text-sm">
        <Link to="/login" className="text-accent underline">
          Back to sign in
        </Link>
      </p>
    </main>
  );
}
