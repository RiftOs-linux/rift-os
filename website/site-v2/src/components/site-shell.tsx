import type { ReactNode } from "react";
import type { Viewport } from "next";
import { headers } from "next/headers";
import Script from "next/script";
import { SiteHeader } from "./site-header";
import { SiteFooter } from "./site-footer";
import { ThemeProvider } from "./theme-provider";
import type { Locale } from "@/lib/locales";
import "@/app/globals.css";

export const siteViewport: Viewport = { themeColor: "#141318", colorScheme: "dark light" };

export async function SiteShell({ locale, children }: { locale: Locale; children: ReactNode }) {
  const nonce = (await headers()).get("x-nonce") ?? undefined;
  return (
    <html lang={locale} suppressHydrationWarning>
      <body>
        <ThemeProvider>
          {locale === "fr" && <Script src="/assets/lang.js" strategy="beforeInteractive" nonce={nonce} />}
          <SiteHeader locale={locale} />
          {children}
          <SiteFooter locale={locale} />
          <Script src="/assets/support.js" strategy="afterInteractive" nonce={nonce} />
        </ThemeProvider>
      </body>
    </html>
  );
}
