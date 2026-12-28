import type { ReactNode } from "react";
import { Navigate, NavLink, Outlet, Route, Routes, useLocation } from "react-router";
import { useAuth } from "./auth";
import { ChatPage } from "./pages/Chat";
import { LoginPage } from "./pages/Login";
import { SearchPage } from "./pages/Search";
import { SetupPage } from "./pages/Setup";
import { UploadPage } from "./pages/Upload";
import { UsersPage } from "./pages/Users";
import { Button, ErrorNote, PageTitle } from "./ui";

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/setup" element={<SetupPage />} />
      <Route element={<Shell />}>
        <Route index element={<Navigate to="/chat" replace />} />
        <Route path="/chat/:id?" element={<ChatPage />} />
        <Route path="/search" element={<SearchPage />} />
        <Route
          path="/documents/upload"
          element={
            <Allow any={["manage_documents"]}>
              <UploadPage />
            </Allow>
          }
        />
        <Route
          path="/admin/users"
          element={
            <Allow any={["manage_users", "manage_permissions"]}>
              <UsersPage />
            </Allow>
          }
        />
        <Route path="*" element={<PageTitle title="Page not found" />} />
      </Route>
    </Routes>
  );
}

function Allow({ any, children }: { any: string[]; children: ReactNode }) {
  const { can } = useAuth();
  if (any.some(can)) return children;
  return (
    <PageTitle title="You don't have access to this page">
      Ask an administrator to change your permissions.
    </PageTitle>
  );
}

function Shell() {
  const { status, me, isSuperAdmin, can, signOut, retry } = useAuth();
  const location = useLocation();

  if (status === "signed-out") {
    return (
      <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />
    );
  }
  if (status === "loading") {
    return <p className="p-8 text-soft">Loading your account…</p>;
  }
  if (status === "error") {
    return (
      <div className="mx-auto max-w-md space-y-4 p-8">
        <ErrorNote>Couldn't load your account.</ErrorNote>
        <div className="flex gap-2">
          <Button onClick={retry}>Try again</Button>
          <Button secondary onClick={signOut}>
            Sign out
          </Button>
        </div>
      </div>
    );
  }

  const links = [
    { to: "/chat", label: "Chat", show: true },
    { to: "/search", label: "Search", show: true },
    { to: "/documents/upload", label: "Upload", show: can("manage_documents") },
    {
      to: "/admin/users",
      label: "Users",
      show: can("manage_users") || can("manage_permissions"),
    },
  ];

  return (
    <>
      <div className="border-b border-line bg-panel">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-6 gap-y-1 px-4 py-2">
          <nav aria-label="Main" className="flex gap-1">
            {links
              .filter((link) => link.show)
              .map((link) => (
                <NavLink
                  key={link.to}
                  to={link.to}
                  className={({ isActive }) =>
                    `rounded-md px-3 py-2 font-medium ${isActive ? "bg-tint" : "text-soft hover:text-ink"}`
                  }
                >
                  {link.label}
                </NavLink>
              ))}
          </nav>
          <div className="ml-auto flex min-w-0 items-center gap-3 text-sm">
            <span className="truncate" title={me?.user_email}>
              {me?.user_name}
              {isSuperAdmin && <span className="text-soft"> (super admin)</span>}
            </span>
            <button onClick={signOut} className="py-2 whitespace-nowrap text-accent hover:underline">
              Sign out
            </button>
          </div>
        </div>
      </div>
      <main className="mx-auto max-w-5xl px-4 py-8">
        <Outlet />
      </main>
    </>
  );
}
