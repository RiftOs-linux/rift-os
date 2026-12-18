/** Links to the Rift account sign-in of this site; safe for server and client components. */
export const signInHref = (back: string) => "/api/site/auth/start?return=" + encodeURIComponent(back);
export const SIGN_UP = "https://account.rift.example/signup?next=/account";
