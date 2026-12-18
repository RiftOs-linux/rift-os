import { LegacyPage } from "@/components/legacy-page";
import { legacyMetadata, legacyParams } from "@/lib/legacy";

type Props = { params: Promise<{ slug: string[] }> };

export function generateStaticParams() { return legacyParams("fr"); }

export async function generateMetadata({ params }: Props) {
  return legacyMetadata(`/${(await params).slug.join("/")}/`, "fr");
}

export default async function Page({ params }: Props) {
  return <LegacyPage pathname={`/${(await params).slug.join("/")}/`} />;
}
