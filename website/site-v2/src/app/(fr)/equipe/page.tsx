import { TeamPage, teamMetadata } from "@/components/team/team-page";

export const metadata = teamMetadata("fr");
export default function Page() { return <TeamPage locale="fr" />; }
