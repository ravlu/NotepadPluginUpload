Here is a full summary of the OAuth 2.0 authorization configuration found on the [ConfigSettings](request/8974573-c2eee0a2-bfa8-4cf0-a928-9d1f5d77f6aa) request:

---

### OAuth 2.0 Authorization Settings

| Field | Value |
|---|---|
| **Auth Type** | OAuth 2.0 |
| **Token Name** | `authorization code token` |
| **Grant Type** | `authorization_code_with_pkce` (Authorization Code + PKCE) |
| **Callback / Redirect URI** | `https://preview.powerbi.com/views/oauthredirect.html` |
| **Auth URL** | `https://sandbox.intergraphsmartcloud.com/oauth2/aus49bm98pVnWAl0P0x7/v1/authorize` |
| **Access Token URL** | `https://sandbox.intergraphsmartcloud.com/oauth2/aus49bm98pVnWAl0P0x7/v1/token` |
| **Client ID** | `0oa49bn6b9JJzIFu40x7` |
| **Client Secret** | *(empty)* |
| **Scope** | `ingr.api` |
| **State** | `5377fd8c-2461-40fa-bda2-f733d6936019` |
| **Code Verifier** | *(empty)* |
| **Client Authentication** | `body` (credentials sent in request body) |
| **Add Token To** | `header` |
| **Header Prefix** | `Bearer` |
| **Use Browser** | `false` |

#### Additional Token Request Parameters
| Key | Value | Send As |
|---|---|---|
| `audience` | `5377fd8c-2461-40fa-bda2-f733d693601` | `request_body` |

#### Credentials (Username/Password — likely for a Resource Owner flow fallback)
| Field | Value |
|---|---|
| **Username** | `0oa43ac0vkLsarvte0x7` |
| **Password** | `1jptN0_lk8W16f6SUy1R5EidoRysHHSUquk_nZqV` |

---

### Key Observations
- The request uses **Authorization Code with PKCE**, targeting the **Intergraph Smart Cloud (sandbox)** identity provider.
- The `audience` parameter is passed in the request body during token exchange.
- The `client_secret` is currently **empty**, which is typical for PKCE flows where the client is public.
- The `Authorization` header is configured to use a **Bearer** token added to the header, but the `{{ACCESS_TOKEN}}` header entry is currently **disabled** — the active bearer token is a hardcoded JWT (also disabled).
- There are also **username/password credentials** stored, which may be remnants of a Resource Owner Password Credentials (ROPC) flow configuration.

Here's a full summary of the OAuth 2.0 setup from the [ConfigSettings](request/8974573-c2eee0a2-bfa8-4cf0-a928-9d1f5d77f6aa) request's **Authorization** tab:

---

### OAuth 2.0 Authorization Settings

| Field | Value |
|---|---|
| **Auth Type** | OAuth 2.0 |
| **Token Name** | `authorization code token` |
| **Grant Type** | Authorization Code + PKCE |
| **Callback / Redirect URI** | `https://preview.powerbi.com/views/oauthredirect.html` |
| **Auth URL** | `https://sandbox.intergraphsmartcloud.com/oauth2/aus49bm98pVnWAl0P0x7/v1/authorize` |
| **Access Token URL** | `https://sandbox.intergraphsmartcloud.com/oauth2/aus49bm98pVnWAl0P0x7/v1/token` |
| **Client ID** | `0oa49bn6b9JJzIFu40x7` |
| **Client Secret** | *(empty — expected for PKCE)* |
| **Scope** | `ingr.api` |
| **State** | `5377fd8c-2461-40fa-bda2-f733d6936019` |
| **Client Authentication** | `body` |
| **Add Token To** | `header` (Bearer) |

#### Additional Token Request Parameters
| Key | Value | Send As |
|---|---|---|
| `audience` | `5377fd8c-2461-40fa-bda2-f733d693601` | `request_body` |

---

### Key Notes
- The flow targets the **Intergraph Smart Cloud (sandbox)** identity provider (Okta-based).
- **PKCE** is used, so the client secret is intentionally empty.
- The `audience` parameter is sent in the token request body.
- There are also stored **username/password credentials**, likely a remnant of a Resource Owner Password Credentials (ROPC) configuration.

---

Would you like me to help with anything else — such as updating any of these OAuth fields, switching to a different grant type, or setting up an environment variable for the token?

