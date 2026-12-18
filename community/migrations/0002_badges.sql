-- Badges of the Rift account (og-tester, beta-tester, developer...), copied
-- from the sign-in ticket each time, shown next to the name.
ALTER TABLE members ADD COLUMN badges text[] NOT NULL DEFAULT '{}';
