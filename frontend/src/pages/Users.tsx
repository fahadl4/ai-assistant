import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { UserPlus } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";
import { api, ApiError, type Permission } from "../api";
import { useAuth } from "../auth";
import { Avatar, Button, cardClass, ErrorNote, Field, inputClass, Note, PageTitle } from "../ui";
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
  const canCreate = can("manage_users");
  const panel = useRef<HTMLDivElement>(null);
  const [created, setCreated] = useState<KnownUser | null>(null);

  // On phones the panel sits below the list, so bring it into view.
  useEffect(() => {
    if (selectedId !== null) panel.current?.scrollIntoView({ block: "nearest" });
  }, [selectedId]);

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
      <div className="grid items-start gap-8 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <section>
          <div className="mb-3 flex min-h-11 items-center justify-between gap-4">
            <h2 className="text-lg font-semibold">People</h2>
            {canEdit && canCreate && selected && (
              <Button look="secondary" onClick={() => setSelectedId(null)}>
                <UserPlus className="size-4" aria-hidden />
                Add user
              </Button>
            )}
          </div>
          {users.length === 0 ? (
            <p className="text-soft">
              {find.isSuccess ? "No other users found." : "No users on this device yet."}
            </p>
          ) : (
            <ul className={`divide-y divide-line overflow-hidden ${cardClass}`}>
              {users.map((user) => (
                <li key={user.user_id}>
                  <button
                    disabled={!canEdit}
                    aria-pressed={canEdit ? user.user_id === selectedId : undefined}
                    onClick={() => {
                      setCreated(null);
                      setSelectedId(user.user_id);
                    }}
                    className={`flex w-full items-center gap-3 px-4 py-3 text-left -outline-offset-2 ${user.user_id === selectedId ? "bg-tint" : canEdit ? "hover:bg-page" : ""}`}
                  >
                    <Avatar name={displayName(user)} className="bg-side text-side-ink" />
                    <span className="min-w-0">
                      <span className="block truncate font-medium">{displayName(user)}</span>
                      <span className="block truncate text-sm text-soft">
                        {user.user_email
                          ? `${roleTitle(user.role_id!)}, ${user.user_email}`
                          : "Name not available"}
                      </span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          <p className="mt-3 text-sm text-soft">
            Names appear only for accounts created in this browser.
          </p>
          {canEdit && (
            <button
              disabled={find.isPending}
              onClick={() => find.mutate()}
              className="mt-1 py-1 text-sm font-medium text-accent hover:underline disabled:opacity-50"
            >
              {find.isPending ? "Looking…" : "Find existing users"}
            </button>
          )}
          {find.isError && <ErrorNote>{find.error.message}</ErrorNote>}
        </section>

        <div ref={panel} className={`scroll-m-20 ${cardClass} p-5 md:p-6`}>
          {selected && canEdit ? (
            <PermissionEditor
              key={selected.user_id}
              user={selected}
              isNew={created?.user_id === selected.user_id}
            />
          ) : canCreate ? (
            <CreateUser
              onCreated={(user) => {
                remember([user]);
                setCreated(user);
                setSelectedId(user.user_id);
              }}
            />
          ) : (
            <p className="text-soft">Choose a person to see their permissions.</p>
          )}
        </div>
      </div>
    </>
  );
}

function CreateUser({ onCreated }: { onCreated: (user: KnownUser) => void }) {
  const { me, isSuperAdmin, can } = useAuth();
  const [permissionKeys, setPermissionKeys] = useState<string[]>([]);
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
        permission_keys: permissionKeys,
      }),
    onSuccess: (user) => {
      formRef.current?.reset();
      setPermissionKeys([]);
      onCreated(user);
    },
  });

  return (
    <section>
      <h2 className="mb-4 text-lg font-semibold">Add a user</h2>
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
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Name" name="name" maxLength={100} autoComplete="off" />
          <Field label="Email" name="email" type="email" maxLength={255} autoComplete="off" />
          <Field
            label="Temporary password"
            name="password"
            type="password"
            minLength={8}
            autoComplete="new-password"
            hint="At least 8 characters. They can't change it yet."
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
            <p className="mt-1 text-sm text-soft">Only a label. Access comes from permissions.</p>
          </div>
        </div>
        {can("manage_permissions") && (
          <div className="border-t border-line pt-4">
            <h3 className="mb-2 font-medium">Permissions (optional)</h3>
            {!isSuperAdmin && (
              <p className="mb-2 text-sm text-soft">
                You can only give permissions you have yourself.
              </p>
            )}
            <PermissionCheckboxes
              rows={PERMISSIONS}
              disabled={create.isPending}
              isLocked={(key) => !can(key)}
              isChecked={(key) => permissionKeys.includes(key)}
              onChange={(key, checked) =>
                setPermissionKeys((current) =>
                  checked ? [...current, key] : current.filter((other) => other !== key),
                )
              }
            />
          </div>
        )}
        {create.isError && <ErrorNote>{create.error.message}</ErrorNote>}
        {create.isSuccess && <Note>Created {create.data.user_name} without permissions.</Note>}
        <Button type="submit" disabled={create.isPending || rolesMismatch}>
          {create.isPending ? "Creating…" : "Create user"}
        </Button>
      </form>
    </section>
  );
}

type PermissionRow = { key: string; label: string };

// The group heading already says these are documents they can view.
const shortLabel = (label: string) =>
  label.replace(/^View (.)/, (_, first: string) => first.toUpperCase());

function PermissionCheckboxes({
  rows,
  disabled,
  isLocked,
  isChecked,
  onChange,
}: {
  rows: PermissionRow[];
  disabled: boolean;
  isLocked: (key: string) => boolean;
  isChecked: (key: string) => boolean;
  onChange: (key: string, checked: boolean) => void;
}) {
  const isView = (row: PermissionRow) => row.key.startsWith("view_");
  const groups = [
    { title: "Documents they can find", rows: rows.filter(isView) },
    { title: "Things they can manage", rows: rows.filter((row) => !isView(row)) },
  ];

  return (
    <div className="space-y-3">
      {groups.map((group) => (
        <fieldset key={group.title} disabled={disabled}>
          <legend className="mb-1 text-sm text-soft">{group.title}</legend>
          <div className="grid grid-cols-[repeat(auto-fit,minmax(11rem,1fr))] gap-x-4">
            {group.rows.map((row) => (
              <label
                key={row.key}
                className="flex items-center gap-2.5 py-1.5 text-sm has-disabled:text-soft"
              >
                <input
                  type="checkbox"
                  className="size-5 shrink-0 accent-accent"
                  disabled={isLocked(row.key)}
                  checked={isChecked(row.key)}
                  onChange={(event) => onChange(row.key, event.target.checked)}
                />
                {shortLabel(row.label)}
              </label>
            ))}
          </div>
        </fieldset>
      ))}
    </div>
  );
}

function PermissionEditor({ user, isNew }: { user: KnownUser; isNew: boolean }) {
  const queryClient = useQueryClient();
  const queryKey = ["permissions", user.user_id];
  const { can, isSuperAdmin } = useAuth();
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
      <h2 className="mb-4 text-lg font-semibold">What {displayName(user)} can do</h2>
      {isNew && !save.isSuccess && (
        <div className="mb-4">
          <Note>
            Created {displayName(user)}
            {current.data && !current.data.some((p) => p.is_enabled) && " without permissions"}.
          </Note>
        </div>
      )}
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
          {!isSuperAdmin && (
            <p className="mb-4 text-sm text-soft">
              You can only give permissions you have yourself. You can remove any permission.
            </p>
          )}
          <PermissionCheckboxes
            rows={rows}
            disabled={save.isPending}
            isLocked={(key) => !can(key) && !enabled(key)}
            isChecked={(key) => changes[key] ?? enabled(key)}
            onChange={(key, checked) => {
              save.reset();
              setChanges({ ...changes, [key]: checked });
            }}
          />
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
