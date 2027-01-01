export type PublicConfig = {
  issuer: string;
  publicIssuerUrl: string;
  realm: string;
  clientId: string;
  seedClientId: string;
  environmentId: string;
};

type TokenSet = {
  accessToken: string;
  refreshToken?: string;
};

let memoryTokens: TokenSet | null = null;

function randomString(length: number): string {
  const bytes = new Uint8Array(length);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (value) => ("0" + value.toString(16)).slice(-2)).join("");
}

async function sha256(value: string): Promise<ArrayBuffer> {
  return crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
}

function base64Url(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer);
  let text = "";
  bytes.forEach((value) => {
    text += String.fromCharCode(value);
  });
  return btoa(text).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

export function readTokens(): TokenSet | null {
  return memoryTokens;
}

export function writeTokens(tokens: TokenSet | null): void {
  memoryTokens = tokens;
}

export async function loadConfig(): Promise<PublicConfig> {
  const response = await fetch("/v1/config");
  if (!response.ok) throw new Error("config unavailable");
  return response.json() as Promise<PublicConfig>;
}

export async function beginLogin(config: PublicConfig): Promise<void> {
  const verifier = randomString(32);
  const challenge = base64Url(await sha256(verifier));
  sessionStorage.setItem("foundation.pkce", verifier);
  const redirect = `${location.origin}/`;
  const url = new URL(`${config.publicIssuerUrl}/protocol/openid-connect/auth`);
  url.searchParams.set("client_id", config.clientId);
  url.searchParams.set("redirect_uri", redirect);
  url.searchParams.set("response_type", "code");
  url.searchParams.set("scope", "openid");
  url.searchParams.set("code_challenge", challenge);
  url.searchParams.set("code_challenge_method", "S256");
  location.assign(url.toString());
}

export async function finishLogin(config: PublicConfig): Promise<TokenSet | null> {
  const params = new URLSearchParams(location.search);
  const code = params.get("code");
  const verifier = sessionStorage.getItem("foundation.pkce");
  if (!code || !verifier) return readTokens();
  const body = new URLSearchParams({
    grant_type: "authorization_code",
    client_id: config.clientId,
    code,
    redirect_uri: `${location.origin}/`,
    code_verifier: verifier,
  });
  const response = await fetch(`${config.publicIssuerUrl}/protocol/openid-connect/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });
  if (!response.ok) throw new Error("sign-in failed");
  const payload = (await response.json()) as { access_token: string; refresh_token?: string };
  const tokens = { accessToken: payload.access_token, refreshToken: payload.refresh_token };
  writeTokens(tokens);
  sessionStorage.removeItem("foundation.pkce");
  history.replaceState({}, "", `${location.pathname}${location.hash || "#/users"}`);
  return tokens;
}

export function signOut(config: PublicConfig): void {
  writeTokens(null);
  const url = new URL(`${config.publicIssuerUrl}/protocol/openid-connect/logout`);
  url.searchParams.set("client_id", config.clientId);
  url.searchParams.set("post_logout_redirect_uri", `${location.origin}/`);
  location.assign(url.toString());
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const tokens = readTokens();
  const headers = new Headers(init.headers);
  if (tokens?.accessToken) headers.set("Authorization", `Bearer ${tokens.accessToken}`);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const response = await fetch(path, { ...init, headers });
  if (!response.ok) {
    const detail = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(typeof detail.detail === "string" ? detail.detail : response.statusText);
  }
  return response.json() as Promise<T>;
}
