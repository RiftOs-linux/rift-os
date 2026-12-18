import { TeamPage, teamMetadata } from "@/components/team/team-page";

export const metadata = teamMetadata("en");
export default function Page() { return <TeamPage locale="en" />; }
