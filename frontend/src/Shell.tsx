import { LogOut, Menu, Plus, Search, Upload, Users } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, Navigate, NavLink, Outlet, useLocation } from "react-router";
import { useAuth } from "./auth";
import { Brand } from "./Brand";
import { useConversations } from "./chat";
import { Avatar, Button, ErrorNote, Modal } from "./ui";

export function Shell() {
  const { status, signOut, retry } = useAuth();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => setMenuOpen(false), [location]);

  if (status === "signed-out") {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  }
  if (status === "loading") {
    return <p className="grid min-h-dvh place-items-center text-soft">Loading your account…</p>;
  }
  if (status === "error") {
    return (
      <div className="mx-auto max-w-md space-y-4 p-8">
        <ErrorNote>Couldn't load your account.</ErrorNote>
        <div className="flex gap-2">
          <Button onClick={retry}>Try again</Button>
          <Button look="secondary" onClick={signOut}>
            Sign out
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="md:grid md:grid-cols-[17rem_minmax(0,1fr)]">
      <aside className="on-side sticky top-0 hidden h-dvh bg-side text-side-ink md:block">
        <Sidebar />
      </aside>

      <div className="on-side sticky top-0 z-10 flex h-14 items-center justify-between bg-side px-2 text-side-ink md:hidden">
        <button aria-label="Open menu" onClick={() => setMenuOpen(true)} className="p-2.5">
          <Menu className="size-5" aria-hidden />
        </button>
        <Brand />
        <Link to="/chat" aria-label="New chat" className="p-2.5">
          <Plus className="size-5" aria-hidden />
        </Link>
      </div>
      <Modal
        open={menuOpen}
        onClose={() => setMenuOpen(false)}
        label="Menu"
        className="on-side m-0 h-dvh max-h-none w-72 max-w-[85vw] bg-side text-side-ink md:hidden"
      >
        <Sidebar />
      </Modal>

      <main className="min-w-0">
        <Outlet />
      </main>
    </div>
  );
}

export function PageFrame() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-8 md:px-10 md:py-12">
      <Outlet />
    </div>
  );
}

const itemClass = ({ isActive }: { isActive: boolean }) =>
  `flex items-center gap-3 rounded-lg px-3 py-2 transition-colors ${isActive ? "bg-side-active text-side-ink" : "text-side-soft hover:text-side-ink"}`;

function Sidebar() {
  const { me, isSuperAdmin, can, signOut } = useAuth();
  const conversations = useConversations();

  const links = [
    { to: "/search", label: "Search", Icon: Search, show: true },
    { to: "/documents/upload", label: "Upload", Icon: Upload, show: can("manage_documents") },
    {
      to: "/admin/users",
      label: "Users",
      Icon: Users,
      show: can("manage_users") || can("manage_permissions"),
    },
  ];

  return (
    <div className="flex h-full flex-col">
      <div className="space-y-5 p-4">
        <div className="px-2 pt-1">
          <Brand />
        </div>
        <Link
          to="/chat"
          className="flex items-center justify-center gap-2 rounded-lg bg-lime px-3 py-2.5 font-semibold text-[#16301f] transition-opacity hover:opacity-90"
        >
          <Plus className="size-4" aria-hidden />
          New chat
        </Link>
        <nav aria-label="Main" className="space-y-1">
          {links
            .filter((link) => link.show)
            .map(({ to, label, Icon }) => (
              <NavLink key={to} to={to} className={itemClass}>
                <Icon className="size-4" aria-hidden />
                {label}
              </NavLink>
            ))}
        </nav>
      </div>

      <nav
        aria-label="Your chats"
        className="min-h-0 flex-1 overflow-y-auto border-t border-side-line p-4"
      >
        <h2 className="mb-2 px-3 text-sm text-side-soft">Your chats</h2>
        {conversations.isError && (
          <p className="px-3 text-sm">Couldn't load your chats. {conversations.error.message}</p>
        )}
        {conversations.data?.length === 0 && <p className="px-3 text-sm">No chats yet.</p>}
        <ul className="space-y-0.5">
          {conversations.data?.map((conversation) => (
            <li key={conversation.conversation_id}>
              <NavLink
                to={`/chat/${conversation.conversation_id}`}
                title={conversation.title ?? undefined}
                className={itemClass}
              >
                <span className="truncate">{conversation.title || "Untitled chat"}</span>
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>

      <div className="flex items-center gap-3 border-t border-side-line p-4">
        <Avatar name={me?.user_name ?? ""} className="bg-side-active text-side-ink" />
        <div className="min-w-0 flex-1 text-sm">
          <p className="truncate font-medium">{me?.user_name}</p>
          <p className="truncate text-side-soft" title={me?.user_email}>
            {isSuperAdmin ? "Super admin" : me?.user_email}
          </p>
        </div>
        <button
          onClick={signOut}
          aria-label="Sign out"
          title="Sign out"
          className="rounded-lg p-2 text-side-soft hover:text-side-ink"
        >
          <LogOut className="size-4" aria-hidden />
        </button>
      </div>
    </div>
  );
}
