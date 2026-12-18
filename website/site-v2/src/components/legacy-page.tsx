import { headers } from "next/headers";
import Script from "next/script";
import { getLegacyPage, legacyStyles } from "@/lib/legacy";

export async function LegacyPage({ pathname }: { pathname: string }) {
  const page = getLegacyPage(pathname);
  const nonce = (await headers()).get("x-nonce") ?? undefined;

  return (
    <>
      <style dangerouslySetInnerHTML={{ __html: legacyStyles() }} />
      <div className={`legacy-content ${page.classes}`}>
        <main
          id="main"
          tabIndex={-1}
          className={page.mainClass}
          dangerouslySetInnerHTML={{ __html: page.content }}
        />
      </div>
      {page.structuredData && (
        <script type="application/ld+json" nonce={nonce} dangerouslySetInnerHTML={{ __html: page.structuredData }} />
      )}
      {page.scripts.map((src) => <Script key={src} src={src} strategy="afterInteractive" nonce={nonce} />)}
    </>
  );
}
