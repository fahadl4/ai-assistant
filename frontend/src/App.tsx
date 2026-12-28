import type { ReactNode } from "react";
import { Navigate, Route, Routes } from "react-router";
import { useAuth } from "./auth";
import { WelcomeFrame } from "./Brand";
import { ChatPage } from "./pages/Chat";
import { LoginPage } from "./pages/Login";
import { SearchPage } from "./pages/Search";
import { SetupPage } from "./pages/Setup";
import { UploadPage } from "./pages/Upload";
import { UsersPage } from "./pages/Users";
import { PageFrame, Shell } from "./Shell";
import { PageTitle } from "./ui";

export function App() {
  return (
    <Routes>
      <Route element={<WelcomeFrame />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/setup" element={<SetupPage />} />
      </Route>
      <Route element={<Shell />}>
        <Route index element={<Navigate to="/chat" replace />} />
        <Route path="/chat/:id?" element={<ChatPage />} />
        <Route element={<PageFrame />}>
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
