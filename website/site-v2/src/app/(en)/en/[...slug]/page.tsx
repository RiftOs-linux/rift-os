import { LegacyPage } from "@/components/legacy-page";
import { legacyMetadata, legacyParams } from "@/lib/legacy";

type Props = { params: Promise<{ slug: string[] }> };

export function generateStaticParams() { return legacyParams("en"); }

export async function generateMetadata({ params }: Props) {
  return legacyMetadata(`/en/${(await params).slug.join("/")}/`, "en");
}

export default async function Page({ params }: Props) {
  return <LegacyPage pathname={`/en/${(await params).slug.join("/")}/`} />;
}
