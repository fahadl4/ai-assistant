/*
 * Everything here stands in for something the backend doesn't expose yet.
 * Each item names the endpoint that would replace it.
 */
import { api, ApiError, type User } from "./api";

// Replace with GET /roles. Order and IDs match app/db/seed_constants.py on a
// freshly seeded database.
export const ROLES = [
  { role_id: 1, title: "Admin" },
  { role_id: 2, title: "Employee" },
  { role_id: 3, title: "HR" },
  { role_id: 4, title: "Manager" },
];
export const ADMIN_ROLE_ID = 1;

export const roleTitle = (id: number) =>
  ROLES.find((role) => role.role_id === id)?.title ?? `Role ${id}`;

// Replace with GET /permissions. Keys match app/db/seed_constants.py.
export const PERMISSIONS = [
  { key: "view_general_docs", label: "View general documents" },
  { key: "view_hr_docs", label: "View HR documents" },
  { key: "view_salary_info", label: "View salary information" },
  { key: "view_credentials", label: "View system credentials" },
  { key: "manage_documents", label: "Upload documents" },
  { key: "manage_users", label: "Create users" },
  { key: "manage_permissions", label: "Change permissions" },
];

export type Access = { isSuperAdmin: boolean; keys: string[] };

// Replace with is_super_admin and permissions on GET /auth/me.
// Anyone may read their own permissions except the super admin, who gets a 403,
// so a 403 on your own ID identifies the super admin.
export async function loadAccess(me: User): Promise<Access> {
  try {
    const permissions = await api.permissions(me.user_id);
    return {
      isSuperAdmin: false,
      keys: permissions.filter((p) => p.is_enabled).map((p) => p.permission_key),
    };
  } catch (error) {
    if (error instanceof ApiError && error.status === 403) {
      return { isSuperAdmin: true, keys: [] };
    }
    throw error;
  }
}

// Replace with GET /users. Remembers people created or found in this browser.
export type KnownUser = Partial<User> & { user_id: number };

const storageKey = (ownerId: number) => `known-users:${ownerId}`;

export function loadKnownUsers(ownerId: number): KnownUser[] {
  try {
    const stored = JSON.parse(localStorage.getItem(storageKey(ownerId)) ?? "[]");
    return Array.isArray(stored) ? stored : [];
  } catch {
    return [];
  }
}

export function saveKnownUsers(ownerId: number, users: KnownUser[]) {
  localStorage.setItem(storageKey(ownerId), JSON.stringify(users));
}

export function mergeUsers(current: KnownUser[], added: KnownUser[]) {
  const byId = new Map(current.map((user) => [user.user_id, user]));
  for (const user of added) {
    byId.set(user.user_id, { ...byId.get(user.user_id), ...user });
  }
  return [...byId.values()].sort((a, b) => a.user_id - b.user_id);
}

// Walks user IDs upward and stops after a run of missing ones. The permissions
// endpoint is the only one that reveals whether an ID exists, and it has no names.
export async function findUserIds(skipId: number): Promise<number[]> {
  const BATCH = 5;
  const MAX_MISSES = 20;
  const MAX_ID = 1000;
  const found: number[] = [];
  let misses = 0;

  for (let start = 1; start <= MAX_ID && misses < MAX_MISSES; start += BATCH) {
    const ids = Array.from({ length: BATCH }, (_, i) => start + i);
    const states = await Promise.all(
      ids.map(async (id) => {
        if (id === skipId) return "skip";
        try {
          await api.permissions(id);
          return "found";
        } catch (error) {
          if (error instanceof ApiError && error.status === 404) return "missing";
          // The super admin exists but can't be managed.
          if (error instanceof ApiError && error.status === 403) return "skip";
          throw error;
        }
      }),
    );
    states.forEach((state, i) => {
      misses = state === "missing" ? misses + 1 : 0;
      if (state === "found") found.push(ids[i]);
    });
  }
  return found;
}
