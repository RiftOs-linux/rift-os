# Public team directory API

The Team pages read the official public directory from `https://rift.example/api/team/public`. The server-side endpoint is configured with `TEAM_API_URL` in `.env.example`; the application uses the official URL by default and permits an environment override for testing or future API changes. The endpoint value is never sent to the browser.

## Response contract

The endpoint returns HTTP 200 with `Content-Type: application/json` and a top-level `groups` array:

```ts
type PublicTeamResponse = {
  groups: Array<{
    key: string; // stable category key, such as "developers"
    members: Array<{
      name: string;
      avatar: string | null;
      roles: string[];
      role_names: string[];
    }>;
  }>;
};
```

Example using the published response format:

```json
{
  "groups": [
    {
      "key": "developers",
      "members": [
        {
          "name": "hesaboat",
          "avatar": "/api/team/avatar/554847371561926667.png",
          "roles": ["developers", "translators"],
          "role_names": ["Rift Developer", "Translator"]
        }
      ]
    }
  ]
}
```

Members may occur in more than one group. Each group's membership is displayed independently, so a person can appear under every relevant category. The site displays the API's `name` and `role_names`; it does not infer GitHub links or fabricate profiles. A null avatar uses initials derived from the member's name. Relative avatar paths resolve against the configured API origin; absolute avatar URLs must use that same HTTPS origin. Additional response fields and unrecognized group keys are ignored so compatible upstream additions do not break the page. Recognized display categories currently appear in the order `team`, `moderators`, `developers`, `translators`, `contributors`, `testers`.

## Fetching and states

`src/lib/team/provider.ts` owns environment access, fetching, validation and avatar URL resolution. `src/lib/team/schema.ts` validates the upstream response. Components receive typed, normalized data and do not know about HTTP or configuration. Requests run server-side with a five-second timeout, no forwarded visitor credentials, redirects rejected, a 256 KiB response limit and a 300-second revalidation period.

- A missing endpoint configuration uses the localized coming-soon state.
- Pending requests use the localized loading state through React Suspense.
- Network errors, non-success responses, invalid JSON/schema and unsafe avatar URLs use the unavailable state.
- A valid response with no members in a displayed category uses the empty state.

The directory is public information only. Future bot/service work must continue to omit private roles and personal data. It does not authenticate visitors or grant permissions. No Python backend or bot integration is part of this website integration.

The pages are `/equipe/` (French) and `/en/team/` (English), under Community / Communauté.
