import { SiteShell, siteViewport } from "@/components/site-shell";
export const viewport = siteViewport;
export default function EnglishLayout({ children }: { children: React.ReactNode }) {
  return <SiteShell locale="en">{children}</SiteShell>;
}
