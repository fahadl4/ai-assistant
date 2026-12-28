import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useId, useRef, useState } from "react";
import { api, ApiError, type Permission } from "../api";
import { useAuth } from "../auth";
import { Button, ErrorNote, Field, inputClass, Note, PageTitle } from "../ui";
import {
  ADMIN_ROLE_ID,
  findUserIds,
  type KnownUser,
  loadKnownUsers,
  mergeUsers,
  PERMISSIONS,
  ROLES,
  roleTitle,
  saveKnownUsers,
} from "../workarounds";

const displayName = (user: KnownUser) => user.user_name ?? `User ${user.user_id}`;

export function UsersPage() {
  const { me, can } = useAuth();
  const ownerId = me!.user_id;
  const [users, setUsers] = useState(() => loadKnownUsers(ownerId));
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const selected = users.find((user) => user.user_id === selectedId);
  const canEdit = can("manage_permissions");

  function remember(added: KnownUser[]) {
    // Re-read first so another tab's additions aren't lost.
    const next = mergeUsers(loadKnownUsers(ownerId), added);
    saveKnownUsers(ownerId, next);
    setUsers(next);
  }

  const find = useMutation({
    mutationFn: () => findUserIds(ownerId),
    onSuccess: (ids) => remember(ids.map((user_id) => ({ user_id }))),
  });

  return (
    <>
      <PageTitle title="Users">
        {canEdit
          ? "Create accounts and choose what each person can do."
          : "Create accounts. Someone who can change permissions must then grant access."}
      </PageTitle>
      <div className="grid items-start gap-8 md:grid-cols-2">
        <div className="space-y-8">
          <section>
            <div className="mb-3 flex items-center justify-between gap-4">
              <h2 className="text-lg font-semibold">People</h2>
              {canEdit && (
                <Button secondary disabled={find.isPending} onClick={() => find.mutate()}>
                  {find.isPending ? "Looking…" : "Find existing users"}
                </Button>
              )}
            </div>
            {find.isError && <ErrorNote>{find.error.message}</ErrorNote>}
            {users.length === 0 ? (
              <p className="text-soft">
                {find.isSuccess ? "No other users found." : "No users on this device yet."}
              </p>
            ) : (
              <ul className="divide-y divide-line rounded-lg border border-line bg-panel">
                {users.map((user) => {
                  const details = (
                    <>
                      <span className="block font-medium break-words">{displayName(user)}</span>
                      <span className="block text-sm break-all text-soft">
                        {user.user_email
                          ? `${user.user_email}, ${roleTitle(user.role_id!)}`
                          : "Name not available"}
                      </span>
                    </>
                  );
                  return (
                    <li key={user.user_id}>
                      {canEdit ? (
                        <button
                          aria-pressed={user.user_id === selectedId}
                          onClick={() => setSelectedId(user.user_id)}
                          className={`w-full px-4 py-3 text-left ${user.user_id === selectedId ? "bg-tint" : "hover:bg-page"}`}
                        >
                          {details}
                        </button>
                      ) : (
                        <div className="px-4 py-3">{details}</div>
                      )}
                    </li>
                  );
                })}
              </ul>
            )}
            <p className="mt-2 text-sm text-soft">
              Names appear only for accounts created in this browser.
            </p>
          </section>
          {selected && canEdit && (
            <PermissionEditor key={selected.user_id} user={selected} />
          )}
        </div>
        {can("manage_users") && (
          <CreateUser
            onCreated={(user) => {
              remember([user]);
              setSelectedId(user.user_id);
            }}
          />
        )}
      </div>
    </>
  );
}

function CreateUser({ onCreated }: { onCreated: (user: KnownUser) => void }) {
  const { me, isSuperAdmin } = useAuth();
  const formRef = useRef<HTMLFormElement>(null);
  const roleId = useId();
  // The super admin always has the Admin role, which lets us check the hardcoded IDs.
  const rolesMismatch = isSuperAdmin && me!.role_id !== ADMIN_ROLE_ID;

  const create = useMutation({
    mutationFn: (form: FormData) =>
      api.createUser({
        user_name: String(form.get("name")).trim(),
        user_email: String(form.get("email")).trim(),
        password: String(form.get("password")),
        role_id: Number(form.get("role")),
      }),
    onSuccess: (user) => {
      formRef.current?.reset();
      onCreated(user);
    },
  });

  return (
    <section className="rounded-lg border border-line bg-panel p-4">
      <h2 className="mb-3 text-lg font-semibold">Create user</h2>
      <form
        ref={formRef}
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          create.mutate(new FormData(event.currentTarget));
        }}
      >
        {rolesMismatch && (
          <ErrorNote>
            Role IDs on this server differ from the ones built into this page. Update ROLES in
            workarounds.ts before creating users.
          </ErrorNote>
        )}
        <Field label="Name" name="name" maxLength={100} autoComplete="off" />
        <Field label="Email" name="email" type="email" maxLength={255} autoComplete="off" />
        <Field
          label="Temporary password"
          name="password"
          type="password"
          minLength={8}
          autoComplete="new-password"
          hint="At least 8 characters. Users can't change it themselves yet."
        />
        <div>
          <label htmlFor={roleId} className="mb-1 block text-sm font-medium">
            Role
          </label>
          <select id={roleId} name="role" defaultValue="2" className={inputClass}>
            {ROLES.map((role) => (
              <option key={role.role_id} value={role.role_id}>
                {role.title}
              </option>
            ))}
          </select>
          <p className="mt-1 text-sm text-soft">
            A role is only a label. Access comes from permissions.
          </p>
        </div>
        {create.isError && <ErrorNote>{create.error.message}</ErrorNote>}
        {create.isSuccess && <Note>Created {create.data.user_name}. New accounts start without permissions.</Note>}
        <Button type="submit" disabled={create.isPending || rolesMismatch}>
          {create.isPending ? "Creating…" : "Create user"}
        </Button>
      </form>
    </section>
  );
}

function PermissionEditor({ user }: { user: KnownUser }) {
  const queryClient = useQueryClient();
  const queryKey = ["permissions", user.user_id];
  const [changes, setChanges] = useState<Record<string, boolean>>({});

  const current = useQuery({ queryKey, queryFn: () => api.permissions(user.user_id) });
  const enabled = (key: string) =>
    current.data?.find((p) => p.permission_key === key)?.is_enabled ?? false;
  const changed = Object.entries(changes).filter(([key, value]) => value !== enabled(key));

  const save = useMutation({
    mutationFn: () =>
      api.setPermissions(
        user.user_id,
        changed.map(([permission_key, is_enabled]) => ({ permission_key, is_enabled })),
      ),
    onSuccess: (permissions: Permission[]) => {
      queryClient.setQueryData(queryKey, permissions);
      setChanges({});
    },
  });

  // Include any permission the server knows about that isn't in the built-in list.
  const rows = [
    ...PERMISSIONS,
    ...(current.data ?? [])
      .filter((p) => !PERMISSIONS.some((known) => known.key === p.permission_key))
      .map((p) => ({ key: p.permission_key, label: p.permission_key })),
  ];

  return (
    <section>
      <h2 className="mb-3 text-lg font-semibold">Permissions for {displayName(user)}</h2>
      {current.isPending && <p className="text-soft">Loading permissions…</p>}
      {current.isError && (
        <ErrorNote>
          {current.error instanceof ApiError && current.error.status === 404
            ? "This user no longer exists on the server."
            : current.error.message}
        </ErrorNote>
      )}
      {current.data && (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            save.mutate();
          }}
        >
          <fieldset disabled={save.isPending} className="space-y-1">
            <legend className="sr-only">Permissions</legend>
            {rows.map((row) => (
              <label key={row.key} className="flex items-center gap-3 py-1.5">
                <input
                  type="checkbox"
                  className="size-4 accent-accent"
                  checked={changes[row.key] ?? enabled(row.key)}
                  onChange={(event) => {
                    save.reset();
                    setChanges({ ...changes, [row.key]: event.target.checked });
                  }}
                />
                {row.label}
              </label>
            ))}
          </fieldset>
          <div className="mt-4 space-y-3">
            {save.isError && <ErrorNote>{save.error.message}</ErrorNote>}
            {save.isSuccess && <Note>Permissions saved.</Note>}
            <Button type="submit" disabled={changed.length === 0 || save.isPending}>
              {save.isPending ? "Saving…" : "Save permissions"}
            </Button>
          </div>
        </form>
      )}
    </section>
  );
}
