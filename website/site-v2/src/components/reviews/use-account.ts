"use client";

import { useEffect, useState } from "react";

export type MyReview = { stars: number; text: string; state: string; updated: number };
export type Account = { signedIn: boolean; name: string | null; review: MyReview | null };

/** The Rift account signed in on this site (cookie set by the backend), or not. */
export function useAccount(): [Account | null, (a: Account) => void] {
  const [account, setAccount] = useState<Account | null>(null);
  useEffect(() => {
    let live = true;
    fetch("/api/site/me", { credentials: "same-origin", cache: "no-store" })
      .then((r) => r.json())
      .then((d) => { if (live) setAccount({ signedIn: !!d.signed_in, name: d.name, review: d.review }); })
      .catch(() => { if (live) setAccount({ signedIn: false, name: null, review: null }); });
    return () => { live = false; };
  }, []);
  return [account, setAccount];
}

export { SIGN_UP, signInHref } from "@/lib/account-links";

export async function signOut() {
  await fetch("/api/site/auth/signout", {
    method: "POST", credentials: "same-origin",
    headers: { "Content-Type": "application/json" }, body: "{}",
  }).catch(() => undefined);
  location.reload();
}
