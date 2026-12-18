import { messages } from "@/content/messages";
import { externalLinks, locales, type Locale } from "@/lib/locales";
import { siteOrigin } from "@/lib/metadata";

export function StructuredData({ locale }: { locale: Locale }) {
  const data = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "Organization",
        "@id": `${siteOrigin}/#organization`,
        name: "Rift OS",
        url: siteOrigin,
        logo: `${siteOrigin}/assets/rift-mark.svg`,
        sameAs: [externalLinks.github, externalLinks.discord, externalLinks.youtube, externalLinks.tiktok],
      },
      {
        "@type": "WebSite",
        "@id": `${siteOrigin}/#website`,
        name: "Rift OS",
        url: siteOrigin,
        inLanguage: Object.keys(locales),
      },
      {
        "@type": "SoftwareApplication",
        name: "Rift OS",
        description: messages[locale].description,
        applicationCategory: "OperatingSystem",
        operatingSystem: "Linux",
        softwareVersion: "2.0",
        isAccessibleForFree: true,
        offers: { "@type": "Offer", price: "0", priceCurrency: "CAD" },
        url: `${siteOrigin}${locales[locale].home}`,
        screenshot: `${siteOrigin}/assets/shots/desktop-${locale}-1600.jpg`,
        publisher: { "@id": `${siteOrigin}/#organization` },
      },
    ],
  };

  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, "\\u003c") }}
    />
  );
}
