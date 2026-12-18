import { teamMessages } from "@/content/team";
import type { Locale } from "@/lib/locales";
import type { TeamDirectoryResult } from "@/lib/team/schema";
import { TeamAvatarsProvider } from "./team-avatars-context";
import { TeamMemberRow } from "./team-member";

const categoryOrder = ["team", "moderators", "developers", "translators", "contributors", "testers"] as const;

export function TeamDirectoryState({ locale, status }: {
  locale: Locale;
  status: Exclude<TeamDirectoryResult["status"], "ready"> | "loading";
}) {
  const text = teamMessages[locale].states[status];
  return (
    <div className="team-state" role="status" aria-busy={status === "loading"}>
      <h2>{text.title}</h2>
      <p>{text.body}</p>
    </div>
  );
}

export function TeamDirectory({ result, locale }: { result: TeamDirectoryResult; locale: Locale }) {
  if (result.status !== "ready") return <TeamDirectoryState locale={locale} status={result.status} />;
  const collator = new Intl.Collator(locale, { sensitivity: "base", numeric: true });
  const groups = new Map(result.directory.groups.map((group) => [group.key, group.members]));
  if (!categoryOrder.some((key) => (groups.get(key)?.length ?? 0) > 0)) {
    return <TeamDirectoryState locale={locale} status="empty" />;
  }

  return (
    <TeamAvatarsProvider>
      <div className="team-directory">
        {categoryOrder.map((key) => {
          const group = [...(groups.get(key) ?? [])].sort((a, b) => collator.compare(a.name, b.name));
          if (!group.length) return null;
          return (
            <section className="team-role" data-role-key={key} key={key} aria-labelledby={`role-${key}`}>
              <h2 id={`role-${key}`}>{teamMessages[locale].categories[key]}</h2>
              <ul>
                {group.map((member) => (
                  <TeamMemberRow key={`${member.name}:${member.avatarUrl ?? ""}`} member={member} locale={locale} />
                ))}
              </ul>
            </section>
          );
        })}
      </div>
    </TeamAvatarsProvider>
  );
}
