import { useEffect, useState, type FormEvent } from "react";
import { api } from "../auth";

type Client = { id: string; environmentId: string; name: string };
type User = {
  sub: string;
  id: string;
  username: string;
  email: string;
  firstName: string;
  lastName: string;
  groups: string[];
  roles: string[];
};
type CatalogItem = { id: string; name?: string };

export function UsersPage() {
  const [client, setClient] = useState<Client | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [groups, setGroups] = useState<CatalogItem[]>([]);
  const [roles, setRoles] = useState<CatalogItem[]>([]);
  const [error, setError] = useState("");
  const [temporaryPassword, setTemporaryPassword] = useState("");
  const [form, setForm] = useState({
    username: "",
    email: "",
    firstName: "",
    lastName: "",
    group: "GRP-product-a-discovery",
    role: "ROL-reader",
  });

  async function refresh() {
    const clients = await api<{ clients: Client[] }>("/v1/clients");
    const acme = clients.clients[0] || null;
    setClient(acme);
    if (!acme) return;
    const [listed, groupBody, roleBody] = await Promise.all([
      api<{ users: User[] }>(`/v1/clients/${acme.id}/users`),
      api<{ groups: CatalogItem[] }>("/v1/groups"),
      api<{ roles: CatalogItem[] }>("/v1/roles"),
    ]);
    setUsers(listed.users);
    setGroups(groupBody.groups);
    setRoles(roleBody.roles);
  }

  useEffect(() => {
    refresh().catch((caught: unknown) => setError(caught instanceof Error ? caught.message : "load failed"));
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!client) return;
    setError("");
    setTemporaryPassword("");
    try {
      const created = await api<User & { temporaryPassword: string }>(`/v1/clients/${client.id}/users`, {
        method: "POST",
        body: JSON.stringify({
          username: form.username,
          email: form.email,
          firstName: form.firstName,
          lastName: form.lastName,
          groups: [form.group],
          roles: [form.role],
        }),
      });
      setTemporaryPassword(created.temporaryPassword);
      setForm({ ...form, username: "", email: "", firstName: "", lastName: "" });
      await refresh();
    } catch (caught: unknown) {
      setError(caught instanceof Error ? caught.message : "create failed");
    }
  }

  return (
    <section>
      <header className="page-head">
        <p className="kicker">Client</p>
        <h1>Users</h1>
        <p className="lede">
          Add a user to the seeded <strong>{client?.name || "Acme"}</strong> client. The new user receives a temporary password and must change it at first login.
        </p>
      </header>
      {error ? <p className="bad">{error}</p> : null}
      {temporaryPassword ? (
        <p className="pane">
          Temporary password: <code>{temporaryPassword}</code>
        </p>
      ) : null}
      <div className="pane">
        <h2>{client?.name || "Acme"}</h2>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Username</th>
                <th>Email</th>
                <th>Name</th>
                <th>Groups</th>
                <th>Roles</th>
              </tr>
            </thead>
            <tbody>
              {users.map((user) => (
                <tr key={user.sub}>
                  <td>{user.username}</td>
                  <td>{user.email}</td>
                  <td>
                    {user.firstName} {user.lastName}
                  </td>
                  <td>{user.groups.join(", ")}</td>
                  <td>{user.roles.join(", ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <form className="pane form" onSubmit={onSubmit}>
        <h2>Add user</h2>
        <label>
          Username
          <input value={form.username} onChange={(event) => setForm({ ...form, username: event.target.value })} required />
        </label>
        <label>
          Email
          <input type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} required />
        </label>
        <label>
          Given name
          <input value={form.firstName} onChange={(event) => setForm({ ...form, firstName: event.target.value })} />
        </label>
        <label>
          Family name
          <input value={form.lastName} onChange={(event) => setForm({ ...form, lastName: event.target.value })} />
        </label>
        <label>
          Group
          <select value={form.group} onChange={(event) => setForm({ ...form, group: event.target.value })}>
            {groups.map((group) => (
              <option key={group.id} value={group.id}>
                {group.id}
              </option>
            ))}
          </select>
        </label>
        <label>
          Role
          <select value={form.role} onChange={(event) => setForm({ ...form, role: event.target.value })}>
            {roles.map((role) => (
              <option key={role.id} value={role.id}>
                {role.id}
              </option>
            ))}
          </select>
        </label>
        <button className="primary" type="submit">
          Add user
        </button>
      </form>
    </section>
  );
}
