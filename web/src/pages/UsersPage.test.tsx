import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { UsersPage } from "./UsersPage";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("UsersPage", () => {
  it("renders the Acme client label", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo) => {
        const path = String(input);
        if (path === "/v1/clients") {
          return new Response(JSON.stringify({ clients: [{ id: "acme", environmentId: "acme-primary", name: "Acme" }] }), { status: 200 });
        }
        if (path === "/v1/clients/acme/users") {
          return new Response(JSON.stringify({ users: [] }), { status: 200 });
        }
        if (path === "/v1/groups") {
          return new Response(JSON.stringify({ groups: [] }), { status: 200 });
        }
        if (path === "/v1/roles") {
          return new Response(JSON.stringify({ roles: [] }), { status: 200 });
        }
        return new Response("not found", { status: 404 });
      }),
    );

    render(<UsersPage />);
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Acme" })).toBeTruthy();
    });
    expect(screen.getByText(/seeded/i).textContent).toContain("Acme");
  });
});
